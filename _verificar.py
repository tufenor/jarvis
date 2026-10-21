"""JARVIS - diagnostico: o que esta pronto e o que falta.

Nao muda nada. So olha e relata.
"""
import json
import os
import subprocess
import sys

BASE = r"C:\JARVIS"
PY = os.path.join(BASE, ".venv", "Scripts", "python.exe")
MPREMOTE = os.path.join(BASE, ".venv", "Scripts", "mpremote.exe")

OK = "[ OK ]"
FALTA = "[FALTA]"
AVISO = "[ ?  ]"

pendencias = []


def linha(marca, titulo, detalhe=""):
    print(f" {marca}  {titulo}")
    if detalhe:
        print(f"         {detalhe}")


def checar_pacote(nome, import_name=None, instalar_com=None):
    alvo = import_name or nome
    try:
        subprocess.run([PY, "-c", f"import {alvo}"], check=True,
                       capture_output=True, timeout=60)
        linha(OK, nome)
        return True
    except Exception:
        linha(FALTA, nome, f"instalar com: {instalar_com or 'opcao 3 do menu'}")
        pendencias.append(f"instalar {nome}")
        return False


def achar_porta():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    for p in list_ports.comports():
        if p.vid == 0x303A or "303A" in str(p.hwid).upper():
            return p.device
    portas = list(list_ports.comports())
    return portas[0].device if len(portas) == 1 else None


def arquivos_na_placa(porta):
    try:
        r = subprocess.run([MPREMOTE, "connect", porta, "fs", "ls"],
                           capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return None
        return r.stdout
    except Exception:
        return None


def main():
    print()
    print("=" * 58)
    print("   JARVIS - o que esta pronto e o que falta")
    print("=" * 58)

    # ---------------------------------------------------------- ambiente
    print("\n AMBIENTE PYTHON")
    if not os.path.exists(PY):
        linha(FALTA, "Ambiente .venv", "o ambiente Python do projeto nao existe")
        pendencias.append("recriar o ambiente .venv")
        print("\n Sem o ambiente nao da para checar o resto.")
        return
    linha(OK, "Ambiente .venv")

    tem_serial = checar_pacote("pyserial (porta USB)", "serial")
    checar_pacote("requests (Telegram)", "requests")
    checar_pacote("opencv (webcam)", "cv2")
    checar_pacote("psutil (guardiao do sono)", "psutil")
    tem_voz = checar_pacote("openwakeword (voz)", "openwakeword")

    # ------------------------------------------------------------ placa
    print("\n PLACA ESP32")
    porta = achar_porta() if tem_serial else None
    if not porta:
        linha(FALTA, "Placa conectada", "cabo USB desconectado, ou outro programa usando a porta")
        pendencias.append("conectar a placa pelo cabo USB")
    else:
        linha(OK, f"Placa na porta {porta}")
        conteudo = arquivos_na_placa(porta)
        if conteudo is None:
            linha(AVISO, "Conteudo da placa", "nao consegui ler (algum programa pode estar usando a porta)")
        else:
            if "main.py" in conteudo:
                linha(OK, "Firmware gravado (main.py)")
            else:
                linha(FALTA, "Firmware", "use a opcao 5 do menu")
                pendencias.append("gravar o firmware na placa")
            if "wifi.json" in conteudo:
                linha(OK, "Wi-Fi configurado na placa")
            else:
                linha(FALTA, "Wi-Fi da placa", "use a opcao 4 do menu")
                pendencias.append("configurar o Wi-Fi da placa")

    # --------------------------------------------------------- telegram
    print("\n VIGILANCIA / TELEGRAM")
    cfg_path = os.path.join(BASE, "seguranca", "config.json")
    if not os.path.exists(cfg_path):
        linha(FALTA, "config.json da vigilancia")
        pendencias.append("criar o config.json da vigilancia")
    else:
        try:
            with open(cfg_path, encoding="utf-8") as f:
                cfg = json.load(f)
            token = str(cfg.get("telegram_token", ""))
            chat = str(cfg.get("telegram_chat_id", ""))
            if "COLOQUE" in token or not token:
                linha(FALTA, "Token do Telegram", "veja seguranca\\LEIA-ME.txt, passo 2")
                pendencias.append("colar o token do Telegram no config.json")
            else:
                linha(OK, "Token do Telegram preenchido")
            if "COLOQUE" in chat or not chat:
                linha(FALTA, "Chat ID do Telegram", "rode seguranca\\descobrir_chat_id.bat")
                pendencias.append("descobrir e colar o chat_id do Telegram")
            else:
                linha(OK, "Chat ID preenchido")
        except Exception as exc:
            linha(AVISO, "config.json", f"nao consegui ler: {exc}")

    # ---------------------------------------------------------- voz/sono
    print("\n OUTROS MODULOS")
    if os.path.exists(os.path.join(BASE, "venv_voice")):
        linha(OK, "Ambiente de voz instalado")
    elif tem_voz:
        linha(OK, "Voz disponivel no ambiente principal")
    else:
        linha(FALTA, "Modulo de voz", "rode voice\\setup_voice.bat")
        pendencias.append("instalar o modulo de voz")

    if os.path.exists(os.path.join(BASE, "sono", "dormir_inteligente.py")):
        linha(OK, "Guardiao do sono instalado")
    else:
        linha(FALTA, "Guardiao do sono", "extraia o pacote JARVIS_atualizacao.zip")
        pendencias.append("extrair o pacote do guardiao do sono")

    # --------------------------------------------------------- resultado
    print("\n" + "=" * 58)
    if not pendencias:
        print("   TUDO PRONTO. Use a opcao 6 para ligar o JARVIS.")
    else:
        print(f"   FALTAM {len(pendencias)} COISA(S), na ordem:")
        print()
        for i, item in enumerate(pendencias, 1):
            print(f"     {i}. {item}")
    print("=" * 58)
    print()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n Erro no diagnostico: {exc}\n")
