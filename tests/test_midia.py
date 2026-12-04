import asyncio

from jarvis import midia


def test_extrair_id_pasta():
    assert midia.extrair_id_pasta("https://drive.google.com/drive/folders/1AbCdEfGhIjKlMn?usp=sharing") == "1AbCdEfGhIjKlMn"
    assert midia.extrair_id_pasta("1AbCdEfGhIjKlMnOp") == "1AbCdEfGhIjKlMnOp"
    assert midia.extrair_id_pasta("x; rm -rf /") == ""


def test_organizacao_e_formato():
    assert midia.categoria_de("Meus Filmes") == "filmes"
    assert midia.categoria_de("Séries 2024") == "series"
    assert midia.categoria_de("Música") == "musica"
    assert midia.categoria_de("Fotos") == "outros"
    assert midia.descrever({"id": "a" * 12, "name": "x.mp4", "mimeType": "video/mp4"})["toca"] is True
    assert midia.descrever({"id": "a" * 12, "name": "x.mkv", "mimeType": "video/x-matroska"})["toca"] is False


def test_config_nao_devolve_chave(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    monkeypatch.setattr(midia, "ARQUIVO", tmp_path / "midia.json")
    app = FastAPI()
    midia.criar_rotas_midia(app)
    c = TestClient(app)
    r = c.post("/api/midia/config", json={"chave": "A" * 39, "pasta": "1AbCdEfGhIjKlMnOp"})
    assert r.json() == {"configurado": True, "tv": False}
    assert "A" * 39 not in c.get("/api/midia/estado").text
    assert c.post("/api/midia/config", json={"pasta": "../etc"}).status_code == 400
    assert c.get("/api/midia/stream/../x").status_code in (404, 405)


def test_cria_pastas_automaticamente(tmp_path, monkeypatch):
    import httpx
    monkeypatch.setattr(midia, "ARQUIVO", tmp_path / "midia.json")
    midia._salvar({"refresh_token": "r", "client_id": "c" * 12, "client_secret": "s" * 12})
    midia._sessao.update(token="t", expira=9e12)
    criadas = []

    def tratar(req):
        if req.method == "POST":
            import json as _j
            criadas.append(_j.loads(req.content)["name"])
            return httpx.Response(200, json={"id": "id" + str(len(criadas)) * 10})
        return httpx.Response(200, json={"files": []})

    original = httpx.AsyncClient
    monkeypatch.setattr(midia.httpx, "AsyncClient",
                        lambda **kw: original(transport=httpx.MockTransport(tratar), **kw))
    pastas = asyncio.run(midia.criar_estrutura())
    assert criadas == ["JARVIS", "Filmes", "Séries", "Música", "Fotos", "Vídeos"]
    assert set(pastas) == {"filmes", "series", "musica", "fotos", "videos"}
    assert midia.conectado(midia._ler())
