"""Servidor do centro de comando: interface estática + WebSocket + ações.

A interface só recebe dados pelo WebSocket (sem polling). Quem consulta a
placa em intervalo é o servidor, uma vez para todos os navegadores abertos.
"""
import asyncio
import contextlib
import json

import psutil
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .agente import Agente
from .cerebro import carregar_env, criar_cerebro
from .config import PASTA
from .estado import Painel, agora_iso
from .ferramentas import criar_ferramentas
from .placa import ACOES_LUZ, Placa, agente_energia_no_ar, descrever_erro
from .simulador import AgenteSimulado

INTERFACE = PASTA / "interface"


class Comando(BaseModel):
    texto: str


async def vigiar_placa(painel, placa, intervalo_s):
    while True:
        antes = painel.placa["online"]
        try:
            painel.placa.update(await placa.ler_status(), online=True, erro=None,
                                ultimo_contato=agora_iso())
        except Exception as exc:
            painel.placa.update(online=False, erro=descrever_erro(exc))
        if antes != painel.placa["online"]:
            if painel.placa["online"]:
                painel.registrar("placa", "Placa conectada")
            else:
                painel.registrar("placa", f"Placa perdida: {painel.placa['erro']}")
        await painel.publicar()
        await asyncio.sleep(intervalo_s)


async def vigiar_sistema(painel, url_agente, intervalo_s):
    while True:
        painel.sistema["cpu"] = psutil.cpu_percent(interval=None)
        painel.sistema["memoria"] = psutil.virtual_memory().percent
        painel.sistema["agente_energia"] = await agente_energia_no_ar(url_agente)
        await painel.publicar()
        await asyncio.sleep(intervalo_s)


def criar_agente(config, painel, placa, cerebro=None, abrir=None):
    if config["cerebro"]["tipo"] == "simulado" and cerebro is None:
        return AgenteSimulado(painel)
    extras = {"abrir": abrir} if abrir else {}
    ferramentas = criar_ferramentas(config, placa, **extras)
    cerebro = cerebro or criar_cerebro(config["cerebro"], ferramentas)
    painel.cerebro["nome"] = cerebro.nome
    return Agente(painel, cerebro, ferramentas)


def criar_app(config, placa=None, iniciar_vigias=True, cerebro=None, abrir=None):
    # A chave da API mora no .env (fora do git); precisa estar no ambiente
    # antes de o cliente da Anthropic ser criado.
    carregar_env(PASTA.parent / ".env")
    painel = Painel(nome_cerebro=config["cerebro"]["tipo"])
    placa = placa or Placa(config["placa"]["url"], config["placa"]["timeout_s"])
    agente = criar_agente(config, painel, placa, cerebro, abrir)

    @contextlib.asynccontextmanager
    async def ciclo_de_vida(app):
        tarefas = []
        painel.registrar("sistema", f"JARVIS iniciado — cérebro: {painel.cerebro['nome']}")
        if iniciar_vigias:
            if isinstance(agente, Agente):
                tarefas.append(asyncio.create_task(agente.verificar_cerebro()))
            tarefas.append(asyncio.create_task(
                vigiar_placa(painel, placa, config["placa"]["intervalo_s"])))
            tarefas.append(asyncio.create_task(
                vigiar_sistema(painel, config["agente_energia"]["url"],
                               config["agente_energia"]["intervalo_s"])))
        yield
        for t in tarefas:
            t.cancel()
        await agente.cancelar()
        await placa.fechar()

    app = FastAPI(title="JARVIS", lifespan=ciclo_de_vida)
    app.state.painel = painel
    app.state.agente = agente

    @app.get("/")
    async def inicio():
        return FileResponse(INTERFACE / "index.html")

    @app.websocket("/ws")
    async def canal(ws: WebSocket):
        await ws.accept()
        painel.clientes.add(ws)
        try:
            await ws.send_text(json.dumps(painel.retrato(), ensure_ascii=False))
            while True:
                # O canal é só de saída; ler mantém a conexão e detecta o fechamento.
                await ws.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            painel.clientes.discard(ws)

    @app.post("/api/comando")
    async def comando(c: Comando):
        texto = c.texto.strip()
        if not texto:
            raise HTTPException(400, "comando vazio")
        agente.processar(texto)
        return {"ok": True}

    @app.post("/api/escutar")
    async def escutar():
        agente.escutar()
        return {"ok": True}

    @app.post("/api/cancelar")
    async def cancelar():
        await agente.cancelar()
        return {"ok": True}

    @app.post("/api/demonstracao/{nome}")
    async def demonstracao(nome: str):
        if nome == "ciclo":
            agente.ciclo_demonstracao()
        elif nome == "erro":
            agente.simular_erro()
        else:
            raise HTTPException(404, "demonstração desconhecida")
        return {"ok": True}

    @app.post("/api/acao/{nome}")
    async def acao(nome: str):
        if nome not in ACOES_LUZ:
            raise HTTPException(404, "ação desconhecida")
        try:
            await placa.acao(nome)
        except Exception as exc:
            msg = f"Falhou {nome.replace('_', ' ')}: {descrever_erro(exc)}"
            painel.registrar("erro", msg)
            await painel.publicar()
            raise HTTPException(502, msg)
        painel.registrar("acao", nome.replace("_", " ").capitalize())
        await painel.publicar()
        return {"ok": True}

    app.mount("/interface", StaticFiles(directory=INTERFACE), name="interface")
    return app
