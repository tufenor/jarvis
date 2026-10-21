"""Microfone sempre aberto: detecta fala, transcreve e reconhece "Jarvis".

Por que não openWakeWord: o modelo pronto só reconhece "hey jarvis" (em
inglês), e o pedido é chamar só "Jarvis". Aqui o Silero VAD separa trechos
de fala, o faster-whisper (na GPU) transcreve cada trecho em português, e o
JARVIS só reage se a frase contém o nome. Bônus: dá para falar tudo de uma
vez — "Jarvis, abre o YouTube" — sem esperar o bipe.

Tudo roda local. Áudio que não contém "Jarvis" é descartado na hora.
"""
import os
import queue
import re
import threading
import time
import unicodedata

import numpy as np

SR = 16000
BLOCO = 512                      # 32 ms: o tamanho que o Silero VAD espera
PRE_ROLL_S = 0.4                 # guarda o começo da palavra, que o VAD perde
SILENCIO_FIM_S = 0.7
FALA_MAX_S = 15
LIMIAR_INICIO = 0.55
LIMIAR_SILENCIO = 0.35

# Variações que o Whisper escreve ao ouvir "Jarvis" com sotaque brasileiro.
NOME = re.compile(r"\b(jarvis|jarves|jarvi|jarbas|jarviz|jarvys|djarvis|jarvas|jarbis|charvis|jervis)\b")


def preparar_cuda():
    """Põe as DLLs do CUDA (pacotes pip nvidia-*) no caminho do Windows.

    O ctranslate2 carrega cublas64_12.dll pelo nome; sem isso a GPU falha com
    "cublas64_12.dll is not found" mesmo com tudo instalado.
    """
    import os
    import sys
    from pathlib import Path
    base = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    for pasta in base.glob("*/bin"):
        os.environ["PATH"] = str(pasta) + os.pathsep + os.environ.get("PATH", "")
        os.add_dll_directory(str(pasta))


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def separar_chamado(texto):
    """Devolve (chamou, pedido). O pedido é o que vem depois do nome."""
    limpo = sem_acento(texto.lower())
    m = NOME.search(limpo)
    if not m:
        return False, ""
    resto = texto[m.end():] if len(texto) == len(limpo) else limpo[m.end():]
    return True, resto.strip(" ,.!?;:-")


class VAD:
    """Silero VAD em modo contínuo: guarda o estado da rede entre blocos."""

    def __init__(self):
        from faster_whisper.vad import get_vad_model
        self.sessao = get_vad_model().session
        self.h = np.zeros((1, 1, 128), dtype=np.float32)
        self.c = np.zeros((1, 1, 128), dtype=np.float32)
        self.contexto = np.zeros(64, dtype=np.float32)

    def __call__(self, bloco):
        entrada = np.concatenate([self.contexto, bloco]).reshape(1, -1).astype(np.float32)
        prob, self.h, self.c = self.sessao.run(None, {"input": entrada, "h": self.h, "c": self.c})
        self.contexto = bloco[-64:]
        return float(prob.reshape(-1)[0])


class Ouvinte:
    """Threads de captura e transcrição. Fala com o resto por callbacks.

    ao_texto(texto)  — cada transcrição (já filtrada pelo chamado, ver Agente)
    ao_nivel(v)      — volume 0..1 do microfone, ~30 vezes por segundo
    """

    def __init__(self, ao_texto, ao_nivel=None, microfone="Microphone (Realtek(R) Audio)",
                 modelo="small", dispositivo="cuda"):
        self.ao_texto = ao_texto
        self.ao_nivel = ao_nivel
        self.nome_microfone = microfone
        self.nome_modelo = modelo
        self.dispositivo = dispositivo
        self.blocos = queue.Queue(maxsize=400)
        self.trechos = queue.Queue(maxsize=8)
        self.mudo = threading.Event()   # ligado enquanto o JARVIS fala: não ouvir a si mesmo
        self.parar = threading.Event()
        self.erro = None
        # Diagnóstico (só em memória; nada do que é ouvido vai para disco).
        self.estado = {"microfone": "parado", "whisper": "parado", "trechos": 0,
                       "transcricoes": 0, "ultimo_texto": "", "ultimo_tempo_s": None}

    # ---- controle ----------------------------------------------------------

    def iniciar(self):
        threading.Thread(target=self._transcrever, name="whisper", daemon=True).start()
        threading.Thread(target=self._capturar, name="microfone", daemon=True).start()

    def silenciar(self, ligado):
        if ligado:
            self.mudo.set()
        else:
            # Folga para o eco da última sílaba sair da sala antes de voltar a ouvir.
            time.sleep(0.25)
            while not self.blocos.empty():
                self.blocos.get_nowait()
            self.mudo.clear()

    # ---- captura + VAD ----------------------------------------------------------

    def _achar_microfone(self, sd):
        # MME (hostapi 0) converte para 16 kHz sozinho; as outras APIs exigem a taxa nativa.
        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0 and d["hostapi"] == 0 and d["name"].startswith(self.nome_microfone[:20]):
                return i
        return None

    def _capturar(self):
        import sounddevice as sd
        try:
            vad = VAD()
            dispositivo = self._achar_microfone(sd)
            self.estado["microfone"] = f"aberto ({sd.query_devices(dispositivo)['name'] if dispositivo is not None else 'padrão'})"

            def receber(indata, frames, tempo, status):
                if not self.mudo.is_set():
                    try:
                        self.blocos.put_nowait(indata[:, 0].copy())
                    except queue.Full:
                        pass  # transcrição atrasada: melhor perder áudio que travar a captura

            with sd.InputStream(samplerate=SR, blocksize=BLOCO, channels=1, dtype="float32",
                                device=dispositivo, callback=receber):
                self._segmentar(vad)
        except Exception as exc:  # microfone sumiu, driver recusou etc.
            self.erro = f"{type(exc).__name__}: {exc}"
            self.estado["microfone"] = "erro: " + self.erro

    def _segmentar(self, vad):
        pre = []
        trecho = None
        silencio = 0
        n_pre = int(PRE_ROLL_S * SR / BLOCO)
        n_fim = int(SILENCIO_FIM_S * SR / BLOCO)
        n_max = int(FALA_MAX_S * SR / BLOCO)
        while not self.parar.is_set():
            try:
                bloco = self.blocos.get(timeout=0.5)
            except queue.Empty:
                continue
            if self.ao_nivel:
                self.ao_nivel(min(1.0, float(np.sqrt(np.mean(bloco ** 2))) * 12))
            p = vad(bloco)
            if trecho is None:
                pre.append(bloco)
                pre = pre[-n_pre:]
                if p >= LIMIAR_INICIO:
                    trecho, silencio = list(pre), 0
            else:
                trecho.append(bloco)
                silencio = silencio + 1 if p < LIMIAR_SILENCIO else 0
                if silencio >= n_fim or len(trecho) >= n_max:
                    if len(trecho) - silencio > 6:  # ignora estalos de menos de ~0,2 s
                        try:
                            self.trechos.put_nowait(np.concatenate(trecho))
                            self.estado["trechos"] += 1
                        except queue.Full:
                            pass
                    trecho, pre = None, []

    # ---- transcrição ------------------------------------------------------------

    def _transcrever(self):
        self.estado["whisper"] = "carregando"
        try:
            from faster_whisper import WhisperModel
            preparar_cuda()
            try:
                # GTX 1060 (Pascal) não tem float16 eficiente: int8 puro é o mais rápido nela.
                modelo = WhisperModel(self.nome_modelo, device=self.dispositivo, compute_type="int8")
                modelo.transcribe(np.zeros(SR, dtype=np.float32), language="pt")  # força carregar o CUDA agora
            except Exception:
                # Sem CUDA funcional, a CPU dá conta do "small", só que mais devagar.
                modelo = WhisperModel(self.nome_modelo, device="cpu", compute_type="int8")
        except Exception as exc:
            self.erro = f"Whisper: {type(exc).__name__}: {exc}"
            self.estado["whisper"] = "erro: " + self.erro
            return
        self.estado["whisper"] = f"pronto ({modelo.model.device})"
        while not self.parar.is_set():
            try:
                audio = self.trechos.get(timeout=0.5)
            except queue.Empty:
                continue
            inicio = time.monotonic()
            pasta_debug = os.environ.get("JARVIS_DEBUG_AUDIO")
            if pasta_debug:  # só para diagnóstico, nunca ligado no uso normal
                import wave
                with wave.open(os.path.join(pasta_debug, f"trecho_{self.estado['trechos']}.wav"), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                    w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
            # O microfone do notebook entrega a voz baixa (pico ~0,05); o Whisper
            # erra muito assim. Normalizar o trecho resolve sem mexer no driver.
            pico = float(np.abs(audio).max())
            if pico > 0.003:
                audio = audio * (0.8 / pico)
            segmentos, _ = modelo.transcribe(
                audio, language="pt", beam_size=1, vad_filter=False,
                condition_on_previous_text=False,
                # Dica de grafia: sem ela o Whisper escreve "Jarbas", "Charles"...
                initial_prompt="Jarvis, abre o YouTube. Jarvis, que horas são?",
            )
            texto = " ".join(s.text for s in segmentos).strip()
            self.estado.update(transcricoes=self.estado["transcricoes"] + 1, ultimo_texto=texto,
                               ultimo_tempo_s=round(time.monotonic() - inicio, 2))
            if texto:
                self.ao_texto(texto)
