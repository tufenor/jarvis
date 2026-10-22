"""Sobe o JARVIS.

    python -m jarvis               aplicativo completo: janela + microfone + voz
    python -m jarvis --servidor    só o servidor (painel no navegador/celular), sem voz
"""
import argparse
import os
import socket
import threading
import time

import uvicorn

from .config import carregar
from .servidor import criar_app


def ip_na_rede():
    # Só descobre qual interface sairia para a rede; nenhum pacote é enviado.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.0.1", 80))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def esperar_porta(porta, limite_s=20):
    fim = time.monotonic() + limite_s
    while time.monotonic() < fim:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", porta)) == 0:
                return True
        time.sleep(0.2)
    return False


def registrar_quedas():
    """Queda do aplicativo deixa rastro em jarvis.log, mesmo quando é falha nativa
    (driver de áudio, WebView2) que não passa pelo Python."""
    import faulthandler
    import logging
    import sys
    caminho = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "jarvis.log")
    arquivo = open(caminho, "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        # Aberto sem console (pythonw, inicialização do Windows): sem isso o
        # uvicorn quebra ao configurar o log ("NoneType has no isatty").
        sys.stdout = sys.stderr = arquivo
    faulthandler.enable(arquivo)
    logging.basicConfig(stream=arquivo, level=logging.WARNING,
                        format="%(asctime)s %(threadName)s %(levelname)s %(message)s")
    logging.warning("JARVIS iniciando")

    def excecao_em_thread(args):
        logging.error("thread %s caiu", args.thread.name if args.thread else "?",
                      exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
    threading.excepthook = excecao_em_thread
    sys.excepthook = lambda t, v, tb: logging.critical("queda", exc_info=(t, v, tb))


def definir_senha_do_painel():
    """Pergunta a senha sem ecoar e guarda só o hash."""
    import getpass
    from .acesso import ARQUIVO, definir_senha
    print("Senha para abrir o painel do JARVIS fora deste PC.")
    print("De dentro do PC (a janela do JARVIS) nunca é pedida senha.\n")
    while True:
        senha = getpass.getpass("Senha nova: ")
        if senha != getpass.getpass("Repita: "):
            print("  as duas não bateram, tente de novo\n")
            continue
        try:
            definir_senha(senha)
        except ValueError as exc:
            print(f"  {exc}\n")
            continue
        print(f"\nPronto. Guardado em {ARQUIVO} (fora do git).")
        print("Reinicie o JARVIS para a senha valer.")
        return


def definir_codigo_de_bloqueio():
    """Define localmente o código do overlay, guardando somente o hash.

    O valor nunca é argumento de linha de comando, log ou arquivo de código.
    Isso permite trocar um código que tenha sido exposto sem transformá-lo em
    senha do Windows e sem o JARVIS digitá-lo na tela de login.
    """
    import getpass
    from .acesso import ARQUIVO_BLOQUEIO, definir_senha
    print("Código local para liberar a tela do JARVIS (não é a senha do Windows).")
    while True:
        codigo = getpass.getpass("Código novo: ")
        if codigo != getpass.getpass("Repita: "):
            print("  os dois códigos não bateram, tente de novo\n")
            continue
        if not codigo.isdigit():
            print("  use somente dígitos\n")
            continue
        try:
            definir_senha(codigo, ARQUIVO_BLOQUEIO)
        except ValueError as exc:
            print(f"  {exc}\n")
            continue
        print(f"\nPronto. Guardado somente como hash em {ARQUIVO_BLOQUEIO}.")
        return


def _nomes_de_skills():
    """Nomes das skills instaladas, para entrarem no vocabulário do Whisper."""
    pasta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")
    try:
        return [n for n in os.listdir(pasta) if os.path.isdir(os.path.join(pasta, n))]
    except OSError:
        return []


def main():
    registrar_quedas()
    parser = argparse.ArgumentParser(prog="jarvis")
    parser.add_argument("--servidor", action="store_true", help="sem janela, sem microfone e sem voz")
    parser.add_argument("--senha", action="store_true",
                        help="define a senha de acesso ao painel de fora deste PC")
    parser.add_argument("--codigo-bloqueio", action="store_true",
                        help="define localmente o código do bloqueio pós-login")
    parser.add_argument("--sem-bloqueio", action="store_true",
                        help="inicia uma vez sem o overlay pós-login, para recuperação")
    args = parser.parse_args()

    if args.senha:
        definir_senha_do_painel()
        return
    if args.codigo_bloqueio:
        definir_codigo_de_bloqueio()
        return

    config = carregar()
    if args.sem_bloqueio:
        config.setdefault("bloqueio_pos_login", {})["ativar"] = False
    porta = config["porta"]
    print(f"JARVIS no ar:  http://localhost:{porta}   (celular: http://{ip_na_rede()}:{porta})")

    if args.servidor:
        uvicorn.run(criar_app(config), host=config["host"], port=porta, log_level="warning")
        return

    from .fala import Fala
    from .janela import Janela
    from .ouvinte import Ouvinte

    print("Carregando voz e microfone...")
    v = config["voz"]
    voz = Fala(v["modelo"], velocidade=v["velocidade"], efeito=v["efeito"],
               gravidade=v.get("gravidade", 1.0))
    m = config["microfone"]
    from .ouvinte import montar_dica
    ouvinte = Ouvinte(
        ao_texto=lambda *a: None, microfone=m["nome"], modelo=m["whisper"],
        beam=m.get("beam", 5),
        dica=montar_dica(config.get("programas", {}), _nomes_de_skills()),
        confianca_minima=m.get("confianca_minima", -1.0),
    )
    try:
        from .locutores import Locutores
        cv = config.get("vozes", {})
        ouvinte.locutores = Locutores(limiar=cv.get("limiar", 0.55))
        ouvinte.eco.razao = cv.get("razao_interrupcao", 1.6)
    except Exception as exc:
        # Sem o modelo de voz o JARVIS funciona, só não reconhece pessoas nem é interrompido.
        import logging
        logging.warning("reconhecimento de voz desligado: %s", exc)
    if config.get("ambiente", {}).get("ignorar_audio_do_pc", True):
        from .ambiente import AudioDoPC, FiltroDeOrigem
        audio_do_pc = AudioDoPC()
        audio_do_pc.iniciar()
        ouvinte.filtro_origem = FiltroDeOrigem(audio_do_pc)
    config_janela = dict(config.get("janela", {}))
    config_janela["bloqueio_pos_login"] = config.get("bloqueio_pos_login", {})
    janela = Janela(config_janela)

    app = criar_app(config, voz=voz, ouvinte=ouvinte, janela=janela)
    servidor = uvicorn.Server(uvicorn.Config(app, host=config["host"], port=porta, log_level="warning"))
    threading.Thread(target=servidor.run, name="servidor", daemon=True).start()
    if not esperar_porta(porta):
        raise SystemExit("O servidor não subiu na porta %d (outro JARVIS já aberto?)" % porta)

    # A janela do pywebview precisa da thread principal.
    import webview
    url = f"http://127.0.0.1:{porta}/"
    if janela.bloqueio_ativo:
        # A janela normal fica carregada, mas escondida; ao liberar por voz ou
        # pelo código local ela aparece sem reiniciar o servidor.
        janela.criar(url, ocultar=True)
        janela.criar_bloqueio(f"http://127.0.0.1:{porta}/bloqueio")
    else:
        janela.criar(url)
        # Mover antes de a janela existir na tela não tem efeito: espera o "shown".
        janela.janela.events.shown += lambda: janela.ir_para(janela.tela_repouso)
    webview.start()
    # Janela fechada = aplicativo encerrado (as threads de áudio são daemon).
    import logging
    logging.warning("janela fechada; encerrando")
    servidor.should_exit = True
    os._exit(0)


if __name__ == "__main__":
    main()
