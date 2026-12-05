"""Money AI visto pelo painel do JARVIS (proxy em /money/).

O Money AI roda só na própria máquina (127.0.0.1, porta 8899). O Tab 3 não
alcança essa porta, então o JARVIS encaminha /money/... para ela. O Money AI
continua fechado para a rede; quem entra é o JARVIS, que já exige senha de
fora de casa pelo middleware de acesso.

Destino configurável pela variável MONEYIA_APP_URL (padrão: 127.0.0.1:8899).
"""
import json
import os

import httpx
from fastapi import Request
from fastapi.responses import Response

DESTINO = os.environ.get("MONEYIA_APP_URL", "http://127.0.0.1:8899").rstrip("/")
METODOS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"]

# Não repassa o cookie do JARVIS para o Money AI, nem cabeçalhos de conexão.
_NAO_ENVIAR = {"host", "cookie", "content-length", "connection", "keep-alive",
               "transfer-encoding", "te", "upgrade"}
_NAO_DEVOLVER = {"content-encoding", "content-length", "transfer-encoding",
                 "connection", "keep-alive"}


def criar_rotas_money(app):
    @app.api_route("/money", methods=METODOS, include_in_schema=False)
    @app.api_route("/money/{caminho:path}", methods=METODOS, include_in_schema=False)
    async def money(request: Request, caminho: str = ""):
        url = f"{DESTINO}/{caminho}"
        if request.url.query:
            url += "?" + request.url.query
        cabecalhos = {k: v for k, v in request.headers.items()
                      if k.lower() not in _NAO_ENVIAR}
        corpo = await request.body()
        try:
            async with httpx.AsyncClient(timeout=20) as cliente:
                resposta = await cliente.request(
                    request.method, url, headers=cabecalhos, content=corpo)
        except httpx.HTTPError as erro:
            dados = {"erro": "Money AI indisponível", "motivo": str(erro) or erro.__class__.__name__}
            return Response(json.dumps(dados, ensure_ascii=False), status_code=502,
                            media_type="application/json")
        devolver = {k: v for k, v in resposta.headers.items()
                    if k.lower() not in _NAO_DEVOLVER}
        return Response(content=resposta.content, status_code=resposta.status_code,
                        headers=devolver)
