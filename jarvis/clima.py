"""Clima da tela inicial do JARVIS OS (Tab 3).

Fonte: Open-Meteo, que não pede chave. A cidade vem de dados/clima.json
(salva pela tela Voz do painel). Sem cidade salva, usa a localização
aproximada pelo IP público do PC. O resultado fica em cache por 15 minutos
para o tablet não gerar uma consulta externa a cada atualização.
"""
import json
import time
from pathlib import Path

import httpx
from fastapi import HTTPException

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "dados" / "clima.json"
CACHE_S = 15 * 60

CONDICOES = {
    0: "Céu limpo", 1: "Quase limpo", 2: "Parcialmente nublado", 3: "Nublado",
    45: "Neblina", 48: "Neblina", 51: "Garoa fraca", 53: "Garoa", 55: "Garoa forte",
    56: "Garoa gelada", 57: "Garoa gelada", 61: "Chuva fraca", 63: "Chuva", 65: "Chuva forte",
    66: "Chuva gelada", 67: "Chuva gelada", 71: "Neve fraca", 73: "Neve", 75: "Neve forte",
    77: "Granizo fino", 80: "Pancadas de chuva", 81: "Pancadas de chuva", 82: "Pancadas fortes",
    85: "Neve", 86: "Neve", 95: "Tempestade", 96: "Tempestade com granizo",
    99: "Tempestade com granizo",
}

_cache = {"quando": 0.0, "dados": None}


def _ler_local():
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _salvar_local(dados):
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


async def _local_por_ip(cliente):
    r = await cliente.get("http://ip-api.com/json/?fields=status,city,lat,lon&lang=pt-BR")
    j = r.json()
    if j.get("status") != "success":
        raise HTTPException(502, "não foi possível descobrir a cidade pelo IP")
    return {"cidade": j.get("city") or "Local atual", "lat": j["lat"], "lon": j["lon"], "fixa": False}


async def _geocodificar(cliente, nome):
    r = await cliente.get("https://geocoding-api.open-meteo.com/v1/search",
                          params={"name": nome, "count": 1, "language": "pt", "format": "json"})
    resultados = r.json().get("results") or []
    if not resultados:
        raise HTTPException(404, f"cidade não encontrada: {nome}")
    c = resultados[0]
    rotulo = ", ".join(x for x in (c.get("name"), c.get("admin1"), c.get("country_code")) if x)
    return {"cidade": rotulo, "lat": c["latitude"], "lon": c["longitude"], "fixa": True}


async def obter_clima():
    agora = time.time()
    if _cache["dados"] and agora - _cache["quando"] < CACHE_S:
        return _cache["dados"]
    try:
        async with httpx.AsyncClient(timeout=10) as cliente:
            local = _ler_local()
            if not local.get("lat"):
                local = await _local_por_ip(cliente)
            r = await cliente.get("https://api.open-meteo.com/v1/forecast", params={
                "latitude": local["lat"], "longitude": local["lon"], "timezone": "auto",
                "current": "temperature_2m,relative_humidity_2m,weather_code,is_day,wind_speed_10m",
                "daily": "temperature_2m_max,temperature_2m_min", "forecast_days": 1,
            })
            j = r.json()
    except httpx.HTTPError as erro:
        if _cache["dados"]:
            return _cache["dados"]
        raise HTTPException(502, f"sem conexão com o serviço de clima ({erro.__class__.__name__})")
    atual, dia = j.get("current") or {}, j.get("daily") or {}
    codigo = atual.get("weather_code")
    dados = {
        "cidade": local["cidade"],
        "cidade_fixa": local["cidade"] if local.get("fixa") else "",
        "temperatura": atual.get("temperature_2m"),
        "umidade": atual.get("relative_humidity_2m"),
        "vento": atual.get("wind_speed_10m"),
        "codigo": codigo,
        "condicao": CONDICOES.get(codigo, ""),
        "dia": bool(atual.get("is_day", 1)),
        "minima": (dia.get("temperature_2m_min") or [None])[0],
        "maxima": (dia.get("temperature_2m_max") or [None])[0],
    }
    _cache.update(quando=agora, dados=dados)
    return dados


async def definir_cidade(nome):
    nome = (nome or "").strip()
    if not nome:
        _salvar_local({})
    else:
        try:
            async with httpx.AsyncClient(timeout=10) as cliente:
                _salvar_local(await _geocodificar(cliente, nome))
        except httpx.HTTPError as erro:
            raise HTTPException(502, f"sem conexão com o serviço de clima ({erro.__class__.__name__})")
    _cache.update(quando=0.0, dados=None)
    return await obter_clima()


def criar_rotas_clima(app):
    @app.get("/api/clima")
    async def clima():
        return await obter_clima()

    @app.post("/api/clima/cidade")
    async def clima_cidade(dados: dict):
        return await definir_cidade(dados.get("cidade"))
