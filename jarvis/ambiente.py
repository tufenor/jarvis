"""Separar "o PC está tocando" de "alguém está falando com o JARVIS".

O JARVIS sabe exatamente o que sai pelos alto-falantes: basta capturar a saída
(loopback) e comparar com o que o microfone ouve. Filme, série, vídeo do
YouTube e música caem todos nessa conta — não importa o idioma nem quantas
vozes tem, porque a comparação é com o próprio áudio, não com o conteúdo.

A comparação é feita sobre o ENVELOPE (energia ao longo do tempo), não sobre a
forma de onda: o alto-falante colore o som, o quarto ecoa e o Bluetooth atrasa,
mas o ritmo de sobe-e-desce da fala sobrevive a tudo isso. O atraso é
descoberto por correlação cruzada, então serve para fone, caixa ou Echo Dot.
"""
import threading
import time

import numpy as np

SR = 16000
BLOCO_ENVELOPE = 512          # 32 ms, igual ao bloco do VAD
ATRASO_MAXIMO_S = 0.6         # Bluetooth chega a 300 ms; sobra folga
HISTORICO_S = 30.0


def envelope(audio, bloco=BLOCO_ENVELOPE):
    """Energia por bloco, em escala de decibéis (é assim que o ouvido compara)."""
    sobra = len(audio) % bloco
    if sobra:
        audio = audio[:-sobra]
    if len(audio) < bloco:
        return np.zeros(0, dtype=np.float32)
    quadros = audio.reshape(-1, bloco)
    rms = np.sqrt(np.mean(quadros.astype(np.float64) ** 2, axis=1))
    return (20 * np.log10(rms + 1e-7)).astype(np.float32)


def correlacao_maxima(a, b, atraso_max_blocos):
    """Maior correlação entre dois envelopes, procurando o melhor atraso."""
    if len(a) < 4 or len(b) < 4:
        return 0.0, 0
    a = a - a.mean()
    b = b - b.mean()
    if a.std() < 1e-6 or b.std() < 1e-6:
        return 0.0, 0
    melhor, melhor_atraso = -1.0, 0
    for atraso in range(-atraso_max_blocos, atraso_max_blocos + 1):
        if atraso >= 0:
            x, y = a[atraso:], b[: len(b) - atraso] if atraso else b
        else:
            x, y = a[: len(a) + atraso], b[-atraso:]
        n = min(len(x), len(y))
        if n < 4:
            continue
        x, y = x[:n], y[:n]
        denominador = np.linalg.norm(x) * np.linalg.norm(y)
        if denominador < 1e-9:
            continue
        valor = float(np.dot(x, y) / denominador)
        if valor > melhor:
            melhor, melhor_atraso = valor, atraso
    return max(0.0, melhor), melhor_atraso


def alinhar(a, b, atraso):
    """Corta os dois envelopes para o mesmo trecho de tempo, dado o atraso."""
    if atraso >= 0:
        a, b = a[atraso:], b
    else:
        a, b = a, b[-atraso:]
    n = min(len(a), len(b))
    return a[:n], b[:n]


class AudioDoPC:
    """Grava continuamente o que sai pelos alto-falantes, com hora de cada bloco."""

    def __init__(self, sr=SR, historico_s=HISTORICO_S):
        self.sr = sr
        self.historico_s = historico_s
        self.amostras = np.zeros(0, dtype=np.float32)
        self.fim = None          # instante (monotonic) da última amostra guardada
        self.trava = threading.Lock()
        self.parar = threading.Event()
        self.erro = None
        self.ligado = False

    def iniciar(self):
        threading.Thread(target=self._gravar, name="loopback", daemon=True).start()

    def _gravar(self):
        try:
            import soundcard
            alto_falante = soundcard.default_speaker().name
            entrada = soundcard.get_microphone(str(alto_falante), include_loopback=True)
            with entrada.recorder(samplerate=self.sr, channels=1, blocksize=1024) as gravador:
                self.ligado = True
                while not self.parar.is_set():
                    bloco = gravador.record(numframes=2048)[:, 0].astype(np.float32)
                    self._guardar(bloco)
        except Exception as exc:
            # Sem loopback o JARVIS continua funcionando, só sem este filtro.
            self.erro = f"{type(exc).__name__}: {exc}"
            self.ligado = False

    def _guardar(self, bloco):
        agora = time.monotonic()
        with self.trava:
            self.amostras = np.concatenate([self.amostras, bloco])
            limite = int(self.historico_s * self.sr)
            if len(self.amostras) > limite:
                self.amostras = self.amostras[-limite:]
            self.fim = agora

    def trecho(self, inicio_s, duracao_s):
        """O que saiu pelos alto-falantes num intervalo, pelo relógio monotônico."""
        with self.trava:
            if self.fim is None or len(self.amostras) == 0:
                return np.zeros(0, dtype=np.float32)
            comeco_do_buffer = self.fim - len(self.amostras) / self.sr
            i = int((inicio_s - comeco_do_buffer) * self.sr)
            n = int(duracao_s * self.sr)
            # Folga dos dois lados: o atraso até o microfone é descoberto depois.
            folga = int(ATRASO_MAXIMO_S * self.sr)
            i0 = max(0, i - folga)
            i1 = min(len(self.amostras), i + n + folga)
            return self.amostras[i0:i1].copy() if i1 > i0 else np.zeros(0, dtype=np.float32)


class FiltroDeOrigem:
    """Decide se um trecho ouvido pelo microfone veio do próprio PC.

    Não basta "os dois parecem", porque uma pessoa falando POR CIMA do filme
    também pareceria. A pergunta certa é: o áudio do PC explica TUDO o que o
    microfone ouviu? Alinha os dois pelo atraso, aprende o quanto do volume
    volta ao microfone e procura blocos em que o microfone ouviu bem mais que
    o esperado — esses blocos são outra fonte, ou seja, gente falando.
    """

    def __init__(self, audio_do_pc, correlacao_minima=0.72, margem_db=9.0,
                 fracao_explicada=0.85, energia_minima_db=-50, piso_db=-48):
        self.audio_do_pc = audio_do_pc
        self.correlacao_minima = correlacao_minima
        self.margem_db = margem_db
        self.fracao_explicada = fracao_explicada
        self.energia_minima_db = energia_minima_db
        self.piso_db = piso_db
        self.ultimo = {}

    def avaliar(self, audio_mic, inicio_s):
        """Devolve os números da comparação (útil para testar e diagnosticar)."""
        vazio = {"correlacao": 0.0, "explicado": 0.0, "pc_tocando": False, "atraso_blocos": 0}
        if not self.audio_do_pc or not self.audio_do_pc.ligado:
            return vazio
        saida = self.audio_do_pc.trecho(inicio_s, len(audio_mic) / SR)
        if len(saida) < BLOCO_ENVELOPE * 4:
            return vazio
        env_pc = envelope(saida)
        env_mic = envelope(audio_mic)
        if env_pc.size < 4 or env_mic.size < 4:
            return vazio
        if float(np.max(env_pc)) < self.energia_minima_db:
            return vazio  # PC em silêncio não explica nada

        atraso_max = int(ATRASO_MAXIMO_S * SR / BLOCO_ENVELOPE)
        correlacao, atraso = correlacao_maxima(env_mic, env_pc, atraso_max)
        a, b = alinhar(env_mic, env_pc, atraso)
        if len(a) < 4:
            return vazio

        # Quanto do volume do PC chega ao microfone (muda com volume e quarto).
        fortes = b > (np.max(b) - 25)
        ganho_db = float(np.median(a[fortes] - b[fortes])) if fortes.sum() >= 3 else float(np.median(a - b))
        sobra = a - (b + ganho_db)
        # Só interessam os blocos em que o microfone de fato ouviu alguma coisa.
        audiveis = a > self.piso_db
        if audiveis.sum() < 3:
            return {"correlacao": correlacao, "explicado": 1.0, "pc_tocando": True,
                    "atraso_blocos": atraso}
        de_fora = (sobra > self.margem_db) & audiveis
        explicado = 1.0 - float(de_fora.sum()) / float(audiveis.sum())
        return {"correlacao": correlacao, "explicado": explicado, "pc_tocando": True,
                "atraso_blocos": atraso}

    def veio_do_pc(self, audio_mic, inicio_s):
        self.ultimo = self.avaliar(audio_mic, inicio_s)
        return (self.ultimo["pc_tocando"]
                and self.ultimo["correlacao"] >= self.correlacao_minima
                and self.ultimo["explicado"] >= self.fracao_explicada)
