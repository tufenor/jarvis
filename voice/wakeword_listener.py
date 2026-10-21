"""Escuta continua pelo microfone do PC e detecta a wake word "Hey Jarvis".

Usa openWakeWord com o modelo pre-treinado hey_jarvis (sem nuvem, 100% local).
Primeira execucao baixa o modelo automaticamente (precisa de internet so essa vez).

Uso:
    venv_voice\\Scripts\\python.exe voice\\wakeword_listener.py
"""
import sys
import numpy as np
import sounddevice as sd
from openwakeword.model import Model
from openwakeword.utils import download_models

SAMPLE_RATE = 16000
CHUNK = 1280  # 80ms a 16kHz, tamanho esperado pelo openWakeWord
THRESHOLD = 0.5

def main():
    print("Verificando/baixando modelo 'hey_jarvis' (so na primeira vez)...")
    try:
        download_models(["hey_jarvis"])
    except Exception as exc:
        print("Aviso: nao foi possivel baixar/verificar o modelo automaticamente:", exc)
        print("Se for a primeira execucao e nao tiver internet, o script pode falhar a seguir.")

    print("Carregando modelo...")
    model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")

    print("\nDispositivos de audio disponiveis:")
    print(sd.query_devices())
    print("\nOuvindo... diga 'Hey Jarvis' perto do microfone. Ctrl+C para parar.\n")

    def callback(indata, frames, time_info, status):
        if status:
            print("Status audio:", status, file=sys.stderr)
        audio = indata[:, 0]
        audio_int16 = (audio * 32767).astype(np.int16)
        prediction = model.predict(audio_int16)
        for mdl_name, score in prediction.items():
            if score > THRESHOLD:
                print(f">>> WAKE WORD DETECTADA: {mdl_name}  (confianca={score:.2f})")

    try:
        with sd.InputStream(channels=1, samplerate=SAMPLE_RATE, blocksize=CHUNK,
                             dtype="float32", callback=callback):
            while True:
                sd.sleep(1000)
    except KeyboardInterrupt:
        print("\nEncerrado pelo usuario.")
    except Exception as exc:
        print("Erro ao abrir o microfone:", exc)
        print("Confira se algum microfone esta conectado e selecionado como padrao no Windows.")

if __name__ == "__main__":
    main()
