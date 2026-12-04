"""Baixar skills de um link do GitHub para a quarentena do JARVIS.

Baixar não é instalar. As skills do JARVIS são código Python que roda no PC com
as permissões do usuário (ver skills.py), então nada que vem de um link é
importado ou executado aqui: os arquivos ficam em dados/skills_baixadas/ e só
viram skill de verdade quando o dono revisa e move a pasta para skills/ no PC.

Só aceita github.com por HTTPS; o zip é extraído com proteção contra caminhos
fora da pasta, links simbólicos e tamanho exagerado.
"""
import io
import json
import re
import shutil
import time
import zipfile
from pathlib import Path

import httpx
from fastapi import HTTPException

RAIZ = Path(__file__).resolve().parents[1]
QUARENTENA = RAIZ / "dados" / "skills_baixadas"
LIMITE_ZIP = 10 * 1024 * 1024
LIMITE_TOTAL = 30 * 1024 * 1024
LIMITE_ARQUIVOS = 2000
PADRAO = re.compile(r"^https://github\.com/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?(?:/tree/([A-Za-z0-9._/-]+))?/?$")
NOME_OK = re.compile(r"^[A-Za-z0-9._-]+__[A-Za-z0-9._-]+$")


def interpretar_link(link):
    m = PADRAO.match((link or "").strip())
    if not m or m.group(1) in (".", "..") or m.group(2) in (".", ".."):
        raise HTTPException(400, "use um link do GitHub assim: https://github.com/dono/repositorio")
    return m.group(1), m.group(2), m.group(3)


def extrair_zip(dados, destino):
    """Extrai com segurança; devolve (arquivos, bytes)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile:
        raise HTTPException(502, "o GitHub não devolveu um zip válido")
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > LIMITE_ARQUIVOS:
        raise HTTPException(413, "repositório com arquivos demais")
    if sum(i.file_size for i in infos) > LIMITE_TOTAL:
        raise HTTPException(413, "repositório grande demais")
    base = destino.resolve()
    total = 0
    for info in infos:
        partes = Path(info.filename).parts[1:]  # o 1º nível é "repo-branch/"
        if not partes:
            continue
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            continue  # link simbólico: ignora
        alvo = base.joinpath(*partes).resolve()
        if base != alvo and base not in alvo.parents:
            raise HTTPException(400, "zip com caminho inseguro")
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(zf.read(info))
        total += info.file_size
    return len(infos), total


async def baixar(link, cliente=None, pasta=QUARENTENA):
    dono, repo, ramo = interpretar_link(link)
    nome = f"{dono}__{repo}"
    proprio = cliente is None
    cliente = cliente or httpx.AsyncClient(timeout=30, follow_redirects=True)
    try:
        if not ramo:
            r = await cliente.get(f"https://api.github.com/repos/{dono}/{repo}",
                                  headers={"Accept": "application/vnd.github+json"})
            if r.status_code == 404:
                raise HTTPException(404, "repositório não encontrado (ou é privado)")
            r.raise_for_status()
            ramo = r.json().get("default_branch") or "main"
        r = await cliente.get(f"https://codeload.github.com/{dono}/{repo}/zip/refs/heads/{ramo}")
        if r.status_code == 404:
            raise HTTPException(404, "ramo não encontrado")
        r.raise_for_status()
        if len(r.content) > LIMITE_ZIP:
            raise HTTPException(413, "download grande demais (limite 10 MB)")
    except httpx.HTTPError as erro:
        raise HTTPException(502, f"sem conexão com o GitHub ({erro.__class__.__name__})")
    finally:
        if proprio:
            await cliente.aclose()

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / f".{nome}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    try:
        arquivos, tamanho = extrair_zip(r.content, tmp)
        meta = {"nome": nome, "link": f"https://github.com/{dono}/{repo}", "ramo": ramo,
                "baixada_em": time.strftime("%Y-%m-%dT%H:%M:%S"), "arquivos": arquivos, "bytes": tamanho,
                "formato_jarvis": (tmp / "skill.json").is_file() and (tmp / "skill.py").is_file()}
        (tmp / ".jarvis-quarentena.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        final = pasta / nome
        shutil.rmtree(final, ignore_errors=True)
        tmp.rename(final)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return meta


def listar(pasta=QUARENTENA):
    saida = []
    if Path(pasta).is_dir():
        for sub in sorted(Path(pasta).iterdir()):
            try:
                saida.append(json.loads((sub / ".jarvis-quarentena.json").read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
    return saida


def apagar(nome, pasta=QUARENTENA):
    if not NOME_OK.match(nome or ""):
        raise HTTPException(400, "nome inválido")
    alvo = Path(pasta) / nome
    if not alvo.is_dir():
        raise HTTPException(404, "skill não encontrada")
    shutil.rmtree(alvo)
    return {"ok": True}


def criar_rotas_skills_github(app):
    @app.get("/api/skills/baixadas")
    async def skills_baixadas():
        return listar()

    @app.post("/api/skills/baixar")
    async def skills_baixar(dados: dict):
        return await baixar(dados.get("link"))

    @app.delete("/api/skills/baixadas/{nome}")
    async def skills_apagar(nome: str):
        return apagar(nome)
