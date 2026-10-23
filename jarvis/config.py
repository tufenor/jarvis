import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ARQUIVO_PADRAO = PASTA / "config.json"


def carregar(caminho=ARQUIVO_PADRAO):
    # O PowerShell pode gravar JSON com BOM UTF-8. Aceitá-lo evita que uma
    # alteração de configuração impeça o JARVIS de iniciar.
    with open(caminho, encoding="utf-8-sig") as f:
        return json.load(f)
