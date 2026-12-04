import asyncio
import io
import zipfile

import httpx
import pytest
from fastapi import HTTPException

from jarvis import skills_github as sg


def _zip(arquivos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for nome, conteudo in arquivos.items():
            zf.writestr(nome, conteudo)
    return buf.getvalue()


def _cliente(zip_bytes, visto=None):
    def tratar(req):
        if visto is not None:
            visto.append(str(req.url))
        if req.url.host == "api.github.com":
            return httpx.Response(200, json={"default_branch": "dev"})
        return httpx.Response(200, content=zip_bytes)
    return httpx.AsyncClient(transport=httpx.MockTransport(tratar), follow_redirects=True)


def test_so_aceita_github_https():
    for ruim in ("http://github.com/a/b", "https://evil.com/a/b", "https://github.com/a", "file:///etc", "", None,
                 "https://github.com/../b", "https://github.com/a/b/../../c"):
        with pytest.raises(HTTPException):
            sg.interpretar_link(ruim)
    assert sg.interpretar_link("https://github.com/a/b.git") == ("a", "b", None)
    assert sg.interpretar_link("https://github.com/a/b/tree/main") == ("a", "b", "main")


def test_baixa_para_quarentena_e_nao_executa(tmp_path):
    z = _zip({"repo-dev/skill.json": "{}", "repo-dev/skill.py": "raise SystemExit('rodou!')"})
    visto = []
    meta = asyncio.run(sg.baixar("https://github.com/dono/repo", _cliente(z, visto), tmp_path))
    assert meta["ramo"] == "dev" and meta["formato_jarvis"] is True
    assert (tmp_path / "dono__repo" / "skill.py").is_file()
    assert any("zip/refs/heads/dev" in v for v in visto)
    assert [m["nome"] for m in sg.listar(tmp_path)] == ["dono__repo"]
    sg.apagar("dono__repo", tmp_path)
    assert sg.listar(tmp_path) == []


def test_zip_com_caminho_fora_e_recusado(tmp_path):
    z = _zip({"repo-dev/ok.txt": "x", "repo-dev/../../fora.txt": "x"})
    with pytest.raises(HTTPException) as e:
        asyncio.run(sg.baixar("https://github.com/dono/repo", _cliente(z), tmp_path))
    assert e.value.status_code == 400
    assert not (tmp_path / "dono__repo").exists()
    assert not (tmp_path.parent / "fora.txt").exists()


def test_apagar_recusa_nome_malicioso(tmp_path):
    with pytest.raises(HTTPException):
        sg.apagar("../..", tmp_path)
