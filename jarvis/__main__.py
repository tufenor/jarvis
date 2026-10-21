"""Sobe o centro de comando: python -m jarvis"""
import socket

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


def main():
    config = carregar()
    porta = config["porta"]
    print(f"JARVIS no ar:  http://localhost:{porta}   (celular: http://{ip_na_rede()}:{porta})")
    uvicorn.run(criar_app(config), host=config["host"], port=porta, log_level="warning")


if __name__ == "__main__":
    main()
