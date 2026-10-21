import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ARQUIVO_PADRAO = PASTA / "config.json"


def carregar(caminho=ARQUIVO_PADRAO):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)
