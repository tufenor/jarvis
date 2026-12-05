"""Mídia em nuvem (Google Drive) para a aba Mídia do JARVIS OS (Tab 3).

O tablet é fraco: nada é baixado nem guardado nele. Os filmes, séries e
músicas ficam numa pasta do Google Drive do Gabriel; o PC lista a pasta e
repassa o vídeo para o tablet (com suporte a Range, para avançar/voltar).

Ligação direta (recomendada): login do Google pelo "código no celular"
(fluxo de dispositivo, sem navegador no tablet). Permissões: drive.file (criar
as pastas) e drive.readonly (ler o que outros apps, como o Frequency Post,
colocarem nelas; sem isso, arquivos de outros apps ficam invisíveis). Ao conectar, cria no Drive
a pasta JARVIS com Filmes, Séries, Música, Fotos e Vídeos; o que o Gabriel
colocar nelas (pelo app do Drive) aparece na aba correspondente.
Modo simples (alternativa): chave de API + pasta compartilhada com link.

Configuração em dados/midia.json (nunca vai para o Git nem é devolvida pela API).

Limite honesto: o Android 4.2 só toca de forma confiável vídeo H.264 (MP4,
perfil baseline) e áudio MP3/AAC. Outros formatos aparecem marcados como
"precisa converter" (fase 2: conversão no PC com ffmpeg).
"""
import json
import re
import time
from pathlib import Path

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "dados" / "midia.json"
API = "https://www.googleapis.com/drive/v3/files"
ID_OK = re.compile(r"^[A-Za-z0-9_-]{10,80}$")
TOKEN_URL = "https://oauth2.googleapis.com/token"
DEVICE_URL = "https://oauth2.googleapis.com/device/code"
ESCOPO = "https://www.googleapis.com/auth/drive.file https://www.googleapis.com/auth/drive.readonly"
SECOES = [("filmes", "Filmes"), ("series", "Séries"), ("musica", "Música"), ("fotos", "Fotos"), ("videos", "Vídeos")]
_sessao = {"token": "", "expira": 0.0, "device": None}
PASTA_MIME = "application/vnd.google-apps.folder"
TOCA_NO_TABLET = {"video/mp4", "video/3gpp", "audio/mpeg", "audio/mp4", "audio/aac", "audio/x-m4a", "audio/mp3"}


def _ler():
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _salvar(dados):
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def extrair_id_pasta(texto):
    """Aceita o id puro ou um link do Drive (…/folders/<id>?…)."""
    texto = (texto or "").strip()
    achado = re.search(r"/folders/([A-Za-z0-9_-]+)", texto) or re.search(r"[?&]id=([A-Za-z0-9_-]+)", texto)
    candidato = achado.group(1) if achado else texto
    return candidato if ID_OK.match(candidato) else ""


def tipo_do_arquivo(mime):
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("image/"):
        return "imagem"
    return "outro"


def descrever(item):
    mime = item.get("mimeType", "")
    pasta = mime == PASTA_MIME
    return {
        "id": item["id"],
        "nome": item.get("name", ""),
        "pasta": pasta,
        "tipo": "pasta" if pasta else tipo_do_arquivo(mime),
        "tamanho": int(item.get("size") or 0),
        "toca": mime in TOCA_NO_TABLET,
    }


def categoria_de(nome):
    n = nome.lower()
    if "film" in n or "movie" in n:
        return "filmes"
    if "série" in n or "serie" in n or "series" in n or "tv" in n:
        return "series"
    if "música" in n or "musica" in n or "music" in n or "som" in n:
        return "musica"
    return "outros"


def conectado(c):
    return bool(c.get("refresh_token") and c.get("pastas")) or bool(c.get("chave") and c.get("pasta"))


async def _auth(c, cliente):
    """Devolve (headers, params) de autenticação: token OAuth ou chave de API."""
    if c.get("refresh_token"):
        if time.time() > _sessao["expira"] - 60:
            r = await cliente.post(TOKEN_URL, data={
                "client_id": c.get("client_id", ""), "client_secret": c.get("client_secret", ""),
                "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})
            if r.status_code != 200:
                raise HTTPException(502, "o login do Google expirou; conecte de novo na aba Nuvem")
            j = r.json()
            _sessao["token"], _sessao["expira"] = j["access_token"], time.time() + int(j.get("expires_in", 3000))
        return {"Authorization": "Bearer " + _sessao["token"]}, {}
    return {}, {"key": c.get("chave", "")}


async def _achar_ou_criar(cliente, c, nome, pai):
    cab, par = await _auth(c, cliente)
    q = f"name = '{nome}' and mimeType = '{PASTA_MIME}' and trashed = false and '{pai}' in parents"
    r = await cliente.get(API, headers=cab, params={**par, "q": q, "fields": "files(id)", "pageSize": 1})
    achados = r.json().get("files", []) if r.status_code == 200 else []
    if achados:
        return achados[0]["id"]
    r = await cliente.post(API, headers=cab, params=par, json={"name": nome, "mimeType": PASTA_MIME, "parents": [pai]})
    if r.status_code not in (200, 201):
        raise HTTPException(502, "não consegui criar a pasta no Drive")
    return r.json()["id"]


async def criar_estrutura():
    """Cria JARVIS/ e as pastas de cada seção (idempotente) e guarda os ids."""
    c = _ler()
    async with httpx.AsyncClient(timeout=20) as cliente:
        raiz = await _achar_ou_criar(cliente, c, "JARVIS", "root")
        pastas = {}
        for chave, nome in SECOES:
            pastas[chave] = await _achar_ou_criar(cliente, c, nome, raiz)
    c["raiz"], c["pastas"] = raiz, pastas
    _salvar(c)
    return pastas


async def listar_pasta(pasta, c):
    itens, token = [], None
    async with httpx.AsyncClient(timeout=15) as cliente:
        cab, par = await _auth(c, cliente)
        while True:
            params = {
                **par,
                "q": f"'{pasta}' in parents and trashed = false",
                "fields": "nextPageToken,files(id,name,mimeType,size)",
                "pageSize": 200, "orderBy": "folder,name",
            }
            if token:
                params["pageToken"] = token
            try:
                r = await cliente.get(API, headers=cab, params=params)
            except httpx.HTTPError as erro:
                raise HTTPException(502, f"sem conexão com o Google Drive ({erro.__class__.__name__})")
            if r.status_code != 200:
                raise HTTPException(502, "o Google Drive recusou a chave ou a pasta (confira o compartilhamento)")
            j = r.json()
            itens += [descrever(i) for i in j.get("files", [])]
            token = j.get("nextPageToken")
            if not token or len(itens) >= 1000:
                return itens


def criar_rotas_midia(app):
    @app.get("/api/midia/estado")
    async def estado():
        c = _ler()
        return {"configurado": conectado(c), "direto": bool(c.get("refresh_token")),
                "tem_cliente": bool(c.get("client_id") and c.get("client_secret")), "tv": bool(c.get("tv"))}

    @app.post("/api/midia/config")
    async def configurar(dados: dict):
        atual = _ler()
        if "chave" in dados and str(dados["chave"]).strip():
            chave = str(dados["chave"]).strip()
            if not re.match(r"^[A-Za-z0-9_-]{20,80}$", chave):
                raise HTTPException(400, "chave inválida")
            atual["chave"] = chave
        if "pasta" in dados:
            pasta = extrair_id_pasta(dados["pasta"])
            if not pasta:
                raise HTTPException(400, "link ou id da pasta inválido")
            atual["pasta"] = pasta
        if "tv" in dados:
            tv = str(dados["tv"]).strip()
            if tv and not tv.startswith("https://"):
                raise HTTPException(400, "o link da lista de TV precisa começar com https://")
            atual["tv"] = tv
        _salvar(atual)
        return {"configurado": conectado(atual), "tv": bool(atual.get("tv"))}

    @app.post("/api/midia/oauth/iniciar")
    async def oauth_iniciar(dados: dict):
        c = _ler()
        cid = str(dados.get("client_id") or c.get("client_id") or "").strip()
        sec = str(dados.get("client_secret") or c.get("client_secret") or "").strip()
        if not (re.match(r"^[\w.-]{10,200}$", cid) and re.match(r"^[\w.-]{10,100}$", sec)):
            raise HTTPException(400, "ID e segredo do cliente Google inválidos")
        c["client_id"], c["client_secret"] = cid, sec
        _salvar(c)
        async with httpx.AsyncClient(timeout=15) as cliente:
            try:
                r = await cliente.post(DEVICE_URL, data={"client_id": cid, "scope": ESCOPO})
            except httpx.HTTPError as erro:
                raise HTTPException(502, f"sem conexão com o Google ({erro.__class__.__name__})")
        if r.status_code != 200:
            raise HTTPException(502, "o Google recusou o ID do cliente (tipo 'TVs e dispositivos de entrada limitada')")
        j = r.json()
        _sessao["device"] = {"codigo": j["device_code"], "ate": time.time() + int(j.get("expires_in", 1800))}
        return {"codigo": j["user_code"], "url": j["verification_url"], "intervalo": int(j.get("interval", 5))}

    @app.post("/api/midia/oauth/verificar")
    async def oauth_verificar():
        d, c = _sessao["device"], _ler()
        if not d or time.time() > d["ate"]:
            raise HTTPException(409, "comece a conexão de novo")
        async with httpx.AsyncClient(timeout=15) as cliente:
            r = await cliente.post(TOKEN_URL, data={
                "client_id": c.get("client_id", ""), "client_secret": c.get("client_secret", ""),
                "device_code": d["codigo"], "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
        j = r.json()
        if r.status_code != 200:
            if j.get("error") in ("authorization_pending", "slow_down"):
                return {"pronto": False}
            raise HTTPException(502, "o Google não liberou o acesso")
        c["refresh_token"] = j["refresh_token"]
        _salvar(c)
        _sessao.update(token=j["access_token"], expira=time.time() + int(j.get("expires_in", 3000)), device=None)
        pastas = await criar_estrutura()
        return {"pronto": True, "pastas": sorted(pastas)}

    @app.post("/api/midia/oauth/desconectar")
    async def oauth_desconectar():
        c = _ler()
        for k in ("refresh_token", "raiz", "pastas"):
            c.pop(k, None)
        _salvar(c)
        _sessao.update(token="", expira=0.0)
        return {"configurado": conectado(c)}

    @app.get("/api/midia/lista")
    async def lista(cat: str = "", pasta: str = ""):
        c = _ler()
        if not conectado(c):
            raise HTTPException(409, "Google Drive ainda não configurado")
        if pasta:
            alvo = extrair_id_pasta(pasta)
        elif c.get("pastas"):
            alvo = c["pastas"].get(cat)
        else:
            alvo = c.get("pasta")
        if not alvo:
            raise HTTPException(400, "pasta inválida")
        itens = await listar_pasta(alvo, c)
        raiz = not pasta
        for i in itens:
            i["categoria"] = categoria_de(i["nome"]) if i["pasta"] else ""
        return {"pasta": alvo, "raiz": raiz, "direto": bool(c.get("pastas")), "itens": itens}

    @app.get("/api/midia/stream/{arquivo}")
    async def stream(arquivo: str, request: Request):
        c = _ler()
        if not (conectado(c) and ID_OK.match(arquivo)):
            raise HTTPException(404, "arquivo não encontrado")
        cabecalhos = {}
        if request.headers.get("range"):
            cabecalhos["Range"] = request.headers["range"]
        cliente = httpx.AsyncClient(timeout=httpx.Timeout(15, read=60))
        try:
            auth, par = await _auth(c, cliente)
            cabecalhos.update(auth)
            req = cliente.build_request("GET", f"{API}/{arquivo}", params={**par, "alt": "media"}, headers=cabecalhos)
            resp = await cliente.send(req, stream=True)
        except httpx.HTTPError as erro:
            await cliente.aclose()
            raise HTTPException(502, f"sem conexão com o Google Drive ({erro.__class__.__name__})")
        except HTTPException:
            await cliente.aclose()
            raise
        if resp.status_code not in (200, 206):
            await resp.aclose()
            await cliente.aclose()
            raise HTTPException(502, "o Google Drive não liberou este arquivo")

        async def corpo():
            try:
                async for pedaco in resp.aiter_bytes(64 * 1024):
                    yield pedaco
            finally:
                await resp.aclose()
                await cliente.aclose()

        saida = {"Accept-Ranges": "bytes"}
        for k in ("content-range", "content-length"):
            if k in resp.headers:
                saida[k] = resp.headers[k]
        return StreamingResponse(corpo(), status_code=resp.status_code,
                                 media_type=resp.headers.get("content-type", "application/octet-stream"), headers=saida)

    @app.get("/api/midia/tv")
    async def canais():
        c = _ler()
        if not c.get("tv"):
            raise HTTPException(409, "lista de TV ainda não configurada")
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as cliente:
                texto = (await cliente.get(c["tv"])).text
        except httpx.HTTPError as erro:
            raise HTTPException(502, f"sem conexão com a lista de TV ({erro.__class__.__name__})")
        canais_, nome = [], ""
        for linha in texto.splitlines():
            linha = linha.strip()
            if linha.startswith("#EXTINF"):
                nome = linha.split(",", 1)[-1].strip()
            elif linha.startswith("http") and nome:
                canais_.append({"nome": nome[:60], "url": linha})
                nome = ""
            if len(canais_) >= 300:
                break
        return {"canais": canais_}
