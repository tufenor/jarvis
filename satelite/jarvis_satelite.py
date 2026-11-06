#!/usr/bin/env python3
"""Satélite do JARVIS no Galaxy A53 (roda no Termux).

Objetivo: dar ao JARVIS olhos e ouvidos do celular sem precisar de app Android
compilado. O Termux expõe sensores pela ferramenta `termux-api`; este script
é só cola: consulta sensores, manda pro JARVIS, e faz o celular falar quando
o JARVIS pede.

Instale no celular (ver docs/A53.md):
  pkg install python termux-api
  termux-setup-storage
  # permite GPS/microfone/SMS pelo app "Termux:API"

Configure `~/.jarvis_satelite/config.json`:
  {
    "base_url": "https://SEU-TAILSCALE/",
    "token": "cole o conteúdo de dados/satelite_token.txt do PC",
    "nome": "a53",
    "presenca_s": 300,
    "fila_s": 25,
    "sms": false,
    "notificacoes": false
  }

Depois rode: `python jarvis_satelite.py`.

Depende SÓ da stdlib do Python 3.10+. Não puxa nada do pip.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


CONFIG_PADRAO = Path.home() / ".jarvis_satelite" / "config.json"
TIMEOUT_CURTO_S = 10
TIMEOUT_LONGPOLL_S = 35


# ---------- utilidades ---------------------------------------------------

def logar(*partes):
    print("[satelite]", *partes, flush=True)


def rodar_termux(comando: list[str], entrada: bytes | None = None, timeout: int = 10):
    """Chama `termux-<algo>` e devolve stdout decodificado ou None."""
    if not shutil.which(comando[0]):
        return None
    try:
        saida = subprocess.run(comando, input=entrada, capture_output=True,
                               timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        logar("tempo esgotado:", " ".join(comando))
        return None
    if saida.returncode != 0:
        return None
    return saida.stdout.decode("utf-8", errors="replace").strip()


def bateria():
    texto = rodar_termux(["termux-battery-status"])
    if not texto:
        return None, None
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError:
        return None, None
    nivel = dados.get("percentage")
    carregando = dados.get("status") in ("CHARGING", "FULL")
    return nivel, carregando


def localizacao(provedor: str = "network"):
    """GPS do celular. "network" é rápido e barato; "gps" só quando necessário."""
    texto = rodar_termux(["termux-location", "-p", provedor, "-r", "last"], timeout=15)
    if not texto:
        return None
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return None


def falar_no_celular(texto: str):
    if not texto:
        return
    rodar_termux(["termux-tts-speak", "-l", "pt-BR", texto], timeout=30)


def avisar_no_celular(titulo: str, corpo: str):
    if not titulo:
        return
    rodar_termux(["termux-notification", "--title", titulo, "--content", corpo or ""], timeout=5)


# ---------- HTTP ---------------------------------------------------------

class Cliente:
    def __init__(self, base_url: str, token: str, verificar_ssl: bool = True):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.contexto = None if verificar_ssl else ssl._create_unverified_context()

    def _url(self, caminho: str) -> str:
        return f"{self.base_url}{caminho}"

    def _pedir(self, metodo: str, caminho: str, corpo: dict | None = None,
               timeout: int = TIMEOUT_CURTO_S):
        dados = None
        cabecalhos = {"X-Satelite-Token": self.token, "Accept": "application/json"}
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        pedido = urllib.request.Request(self._url(caminho), data=dados,
                                        method=metodo, headers=cabecalhos)
        with urllib.request.urlopen(pedido, timeout=timeout, context=self.contexto) as r:
            texto = r.read().decode("utf-8", errors="replace")
            if not texto:
                return {}
            try:
                return json.loads(texto)
            except json.JSONDecodeError:
                return {"bruto": texto}

    def presenca(self, carga: dict):
        return self._pedir("POST", "/api/satelite/presenca", carga)

    def sms(self, remetente: str, texto: str):
        return self._pedir("POST", "/api/satelite/sms",
                           {"remetente": remetente, "texto": texto})

    def notificacao(self, app: str, titulo: str, texto: str):
        return self._pedir("POST", "/api/satelite/notificacao",
                           {"app": app, "titulo": titulo, "texto": texto})

    def fila(self):
        return self._pedir("GET", "/api/satelite/fila", timeout=TIMEOUT_LONGPOLL_S)

    def ping(self):
        return self._pedir("GET", "/api/satelite/ping")


# ---------- laços --------------------------------------------------------

def laco_presenca(cliente: Cliente, nome: str, intervalo_s: int, parar: threading.Event):
    while not parar.is_set():
        try:
            nivel, carregando = bateria()
            loc = localizacao("network")
            carga: dict = {"presente": True, "origem": nome, "evento": "satelite",
                           "bateria": nivel, "carregando": carregando}
            if isinstance(loc, dict) and loc.get("latitude") is not None:
                carga.update(latitude=loc["latitude"], longitude=loc["longitude"],
                             precisao_m=loc.get("accuracy"))
            cliente.presenca(carga)
        except urllib.error.URLError as exc:
            logar("presença falhou:", exc)
        except Exception as exc:
            logar("presença: erro inesperado:", exc)
        parar.wait(intervalo_s)


def laco_fila(cliente: Cliente, parar: threading.Event):
    atraso = 1.0
    while not parar.is_set():
        try:
            resposta = cliente.fila()
            atraso = 1.0
            for ordem in resposta.get("ordens", []):
                tipo = ordem.get("tipo")
                if tipo == "falar":
                    falar_no_celular(ordem.get("texto", ""))
                elif tipo == "avisar":
                    avisar_no_celular(ordem.get("titulo", ""), ordem.get("texto", ""))
                else:
                    logar("ordem desconhecida:", tipo)
        except urllib.error.URLError as exc:
            logar("fila falhou:", exc, "— tentando em", int(atraso), "s")
            parar.wait(atraso)
            atraso = min(60.0, atraso * 2)
        except Exception as exc:
            logar("fila: erro inesperado:", exc)
            parar.wait(5)


def laco_sms(cliente: Cliente, parar: threading.Event, intervalo_s: int = 120):
    """Encaminha SMS não vistos. Diff local em memória — não grava."""
    vistos: set[str] = set()
    primeira = True
    while not parar.is_set():
        texto = rodar_termux(["termux-sms-list", "-l", "20", "-t", "inbox"], timeout=15)
        if texto:
            try:
                mensagens = json.loads(texto)
            except json.JSONDecodeError:
                mensagens = []
            for m in mensagens if isinstance(mensagens, list) else []:
                chave = f"{m.get('received')}|{m.get('number')}|{m.get('body','')[:40]}"
                if chave in vistos:
                    continue
                vistos.add(chave)
                if primeira:
                    continue  # primeira volta só preenche o baseline
                try:
                    cliente.sms(m.get("number", "?"), m.get("body", ""))
                except urllib.error.URLError as exc:
                    logar("sms falhou:", exc)
            primeira = False
        parar.wait(intervalo_s)


def laco_notificacoes(cliente: Cliente, parar: threading.Event, intervalo_s: int = 60):
    vistos: set[str] = set()
    primeira = True
    while not parar.is_set():
        texto = rodar_termux(["termux-notification-list"], timeout=10)
        if texto:
            try:
                itens = json.loads(texto)
            except json.JSONDecodeError:
                itens = []
            for n in itens if isinstance(itens, list) else []:
                chave = f"{n.get('id')}|{n.get('packageName')}|{n.get('title','')}"
                if chave in vistos:
                    continue
                vistos.add(chave)
                if primeira:
                    continue
                try:
                    cliente.notificacao(n.get("packageName", "app"),
                                        n.get("title", ""), n.get("content", ""))
                except urllib.error.URLError as exc:
                    logar("notificação falhou:", exc)
            primeira = False
        parar.wait(intervalo_s)


# ---------- entrada ------------------------------------------------------

def carregar_config(caminho: Path) -> dict:
    if not caminho.is_file():
        raise SystemExit(f"Falta a configuração em {caminho}. Veja docs/A53.md.")
    config = json.loads(caminho.read_text(encoding="utf-8"))
    if not config.get("base_url") or not config.get("token"):
        raise SystemExit("base_url e token são obrigatórios na config.")
    config.setdefault("nome", "a53")
    config.setdefault("presenca_s", 300)
    config.setdefault("sms", False)
    config.setdefault("notificacoes", False)
    config.setdefault("verificar_ssl", True)
    return config


def principal():
    analisador = argparse.ArgumentParser(description="Satélite do JARVIS no Termux")
    analisador.add_argument("--config", default=str(CONFIG_PADRAO))
    analisador.add_argument("--teste", action="store_true", help="só confirma o ping e sai")
    opts = analisador.parse_args()

    config = carregar_config(Path(opts.config))
    cliente = Cliente(config["base_url"], config["token"],
                      verificar_ssl=config["verificar_ssl"])

    try:
        pong = cliente.ping()
    except urllib.error.URLError as exc:
        raise SystemExit(f"Não consegui falar com o JARVIS: {exc}")
    logar("ping OK:", pong)
    if opts.teste:
        return

    parar = threading.Event()

    def encerrar(_sinal=None, _quadro=None):
        logar("encerrando…")
        parar.set()

    try:
        import signal
        signal.signal(signal.SIGINT, encerrar)
        signal.signal(signal.SIGTERM, encerrar)
    except (ValueError, AttributeError):
        pass

    laços = [
        threading.Thread(target=laco_presenca,
                         args=(cliente, config["nome"], config["presenca_s"], parar),
                         daemon=True, name="presenca"),
        threading.Thread(target=laco_fila, args=(cliente, parar),
                         daemon=True, name="fila"),
    ]
    if config.get("sms"):
        laços.append(threading.Thread(target=laco_sms, args=(cliente, parar),
                                      daemon=True, name="sms"))
    if config.get("notificacoes"):
        laços.append(threading.Thread(target=laco_notificacoes, args=(cliente, parar),
                                      daemon=True, name="notificacoes"))

    for t in laços:
        t.start()
    logar("laços ativos:", [t.name for t in laços])

    try:
        while not parar.is_set():
            parar.wait(60)
    except KeyboardInterrupt:
        encerrar()


if __name__ == "__main__":
    principal()
