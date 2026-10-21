"""Ouvidos e boca do JARVIS.

Escutar: openWakeWord espera "Hey Jarvis"; depois disso o audio e gravado
ate o silencio e transcrito pelo faster-whisper, tudo local.

Falar: sintetizador do proprio Windows, que ja vem instalado e tem voz em
portugues. Evita mais uma dependencia pesada so para falar.
"""
import collections
import subprocess
import sys
import time

import numpy as np
import sounddevice as sd

TAXA = 16000
BLOCO = 1280            # 80 ms, tamanho que o openWakeWord espera
LIMIAR_PALAVRA = 0.5
SILENCIO_PARA_PARAR = 1.2   # segundos de silencio que encerram a fala
MAX_FALA = 12               # nunca gravar mais que isso


def falar(texto):
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$v = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$pt = $v.GetInstalledVoices() | Where-Object "
        "{ $_.VoiceInfo.Culture.Name -like 'pt*' } | Select-Object -First 1;"
        "if ($pt) { $v.SelectVoice($pt.VoiceInfo.Name) };"
        "$v.Volume = 100;"
        "$v.Speak('%s');" % texto.replace("'", "''")
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       timeout=60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as exc:
        print("  (nao consegui falar: %s)" % exc)


class Ouvido:
    def __init__(self, indice_microfone=None):
        from openwakeword.model import Model
        try:
            from openwakeword.utils import download_models
            download_models(["hey_jarvis"])
        except Exception:
            pass  # ja baixado, ou sem internet; o Model avisa se faltar
        self.modelo = Model(wakeword_models=["hey_jarvis"],
                            inference_framework="onnx")
        self.indice = indice_microfone
        self.transcritor = None

    def _carregar_transcritor(self):
        if self.transcritor is None:
            from faster_whisper import WhisperModel
            # "small" equilibra qualidade e velocidade em CPU.
            self.transcritor = WhisperModel("small", device="cpu",
                                            compute_type="int8")
        return self.transcritor

    def esperar_palavra_magica(self):
        """Bloqueia ate ouvir 'Hey Jarvis'."""
        self.modelo.reset()
        with sd.InputStream(channels=1, samplerate=TAXA, blocksize=BLOCO,
                            dtype="float32", device=self.indice) as stream:
            while True:
                audio, _ = stream.read(BLOCO)
                amostras = (audio[:, 0] * 32767).astype(np.int16)
                for _nome, nota in self.modelo.predict(amostras).items():
                    if nota > LIMIAR_PALAVRA:
                        return True

    def gravar_fala(self):
        """Grava ate o silencio e devolve o audio."""
        quadros = []
        janela = collections.deque(maxlen=int(SILENCIO_PARA_PARAR * TAXA / BLOCO))
        comeco = time.time()
        with sd.InputStream(channels=1, samplerate=TAXA, blocksize=BLOCO,
                            dtype="float32", device=self.indice) as stream:
            while time.time() - comeco < MAX_FALA:
                audio, _ = stream.read(BLOCO)
                pedaco = audio[:, 0]
                quadros.append(pedaco)
                janela.append(float(np.sqrt(np.mean(pedaco ** 2))))
                # So corta depois de ter falado algo e a janela inteira ficar quieta.
                if len(janela) == janela.maxlen and max(janela) < 0.012 \
                        and time.time() - comeco > 1.0:
                    break
        return np.concatenate(quadros) if quadros else np.zeros(1, dtype="float32")

    def entender(self, audio):
        modelo = self._carregar_transcritor()
        segmentos, _info = modelo.transcribe(audio, language="pt", beam_size=1)
        return " ".join(s.text for s in segmentos).strip()


def listar_microfones():
    print("Microfones disponiveis:")
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            print("  [%d] %s" % (i, d["name"]))
