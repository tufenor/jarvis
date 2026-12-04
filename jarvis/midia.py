"""Mídia em nuvem (Google Drive) para a aba Mídia do JARVIS OS (Tab 3).

O tablet é fraco: nada é baixado nem guardado nele. Os filmes, séries e
músicas ficam numa pasta do Google Drive do Gabriel; o PC lista a pasta e
repassa o vídeo para o tablet (com suporte a Range, para avançar/voltar).

Configuração (dados/midia.json, nunca vai para o Git nem é devolvida pela API):
  {"chave": "<chave de API do Google>", "pasta": "<id da pasta do Drive>",
   "tv": "<link de uma lista .m3u opcional>"}
A pasta precisa estar compartilhada como "qualquer pessoa com o link".
Organização automática: cada subpasta de primeiro nível vira uma categoria
(Filmes, Séries, Música...). Arquivos soltos são separados por tipo.

Limite honesto: o Android 4.2 só toca de forma confiável vídeo H.264 (MP4,
perfil baseline) e áudio MP3/AAC. Outros formatos aparecem marcados como
"precisa converter" (fase 2: conversão no PC com ffmpeg).
"""
import json
import re
from pathlib import Path

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "dados" / "midia.json"
API = "https://www.googleapis.com/drive/v3/files"
ID_OK = re.compile(r"^[A-Za-z0-9_-]{10,80}$")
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


async def listar_pasta(pasta, chave):
    itens, token = [], None
    async with httpx.AsyncClient(timeout=15) as cliente:
        while True:
            params = {
                "q": f"'{pasta}' in parents and trashed = false",
                "fields": "nextPageToken,files(id,name,mimeType,size)",
                "pageSize": 200, "orderBy": "folder,name", "key": chave,
            }
            if token:
                params["pageToken"] = token
            try:
                r = await cliente.get(API, params=params)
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
        return {"configurado": bool(c.get("chave") and c.get("pasta")), "tv": bool(c.get("tv"))}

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
        return {"configurado": bool(atual.get("chave") and atual.get("pasta")), "tv": bool(atual.get("tv"))}

    @app.get("/api/midia/lista")
    async def lista(pasta: str = ""):
        c = _ler()
        if not (c.get("chave") and c.get("pasta")):
            raise HTTPException(409, "Google Drive ainda não configurado")
        alvo = c["pasta"] if not pasta else extrair_id_pasta(pasta)
        if not alvo:
            raise HTTPException(400, "pasta inválida")
        itens = await listar_pasta(alvo, c["chave"])
        for i in itens:
            i["categoria"] = categoria_de(i["nome"]) if i["pasta"] else ""
        return {"pasta": alvo, "raiz": alvo == c["pasta"], "itens": itens}

    @app.get("/api/midia/stream/{arquivo}")
    async def stream(arquivo: str, request: Request):
        c = _ler()
        if not (c.get("chave") and ID_OK.match(arquivo)):
            raise HTTPException(404, "arquivo não encontrado")
        cabecalhos = {}
        if request.headers.get("range"):
            cabecalhos["Range"] = request.headers["range"]
        cliente = httpx.AsyncClient(timeout=httpx.Timeout(15, read=60))
        req = cliente.build_request("GET", f"{API}/{arquivo}", params={"alt": "media", "key": c["chave"]}, headers=cabecalhos)
        try:
            resp = await cliente.send(req, stream=True)
        except httpx.HTTPError as erro:
            await cliente.aclose()
            raise HTTPException(502, f"sem conexão com o Google Drive ({erro.__class__.__name__})")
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
