"""Jornal de mensagens do visor do Tab 3.

As mensagens entram só como texto e ficam em ``dados/jornal`` (fora do git).
A classificação e o resumo rodam em um modelo local pelo Ollama, uma mensagem
por vez, devagar. Se o Ollama não responder, usa regras simples locais e marca
a origem como "regras". Nenhuma mensagem sai da máquina e nenhuma IA paga é
chamada por aqui.

Retenção:
- o texto bruto some no dia seguinte;
- do que foi urgente ou importante fica só uma linha de resumo por dia, por
  no máximo sete dias;
- o armazenamento tem teto: quando lota, sai primeiro o que é menos importante
  e mais antigo.
"""
from __future__ import annotations

import asyncio
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import httpx

IMPORTANCIAS = ("urgente", "importante", "normal", "ignorar")
PESO = {"urgente": 3, "importante": 2, "normal": 1, "ignorar": 0}
DESTAQUES = ("urgente", "importante")
LIMITE_BRUTAS = 200
LIMITE_DESTAQUES_DIA = 20
DIAS_DE_RESUMO = 7
MAX_TEXTO = 1000
MAX_CONTA = 40
MAX_RESUMO = 90
MAX_VISTOS = 5

LOOPBACK = {"127.0.0.1", "localhost", "::1"}

URGENTES = ("urgente", "emergência", "emergencia", "socorro", "agora mesmo", "vence hoje")
IMPORTANTES = ("pagamento", "pedido", "orçamento", "orcamento", "reunião", "reuniao",
               "prazo", "entrega", "fatura", "contrato", "confirma", "hoje", "amanhã", "amanha")
IRRELEVANTES = ("bom dia", "boa noite", "obrigado", "obrigada", "kkk", "👍", "ok")

PROMPT = (
    "Você classifica mensagens recebidas para um jornal pessoal. "
    "Responda somente JSON com as chaves \"importancia\" (urgente, importante, normal "
    "ou ignorar) e \"resumo\" (até 90 caracteres, em português). "
    "Mensagem:\n"
)

# Dados de exemplo para a tela quando nenhuma conta está conectada. Marcados
# como exemplo na resposta da API e na tela.
EXEMPLOS = [
    {"id": "ex-1", "conta": "EXEMPLO A", "hora": "--:--", "importancia": "urgente",
     "resumo": "Lembrete de vencimento para hoje", "origem": "exemplo"},
    {"id": "ex-2", "conta": "EXEMPLO B", "hora": "--:--", "importancia": "importante",
     "resumo": "Cliente pediu orçamento atualizado", "origem": "exemplo"},
    {"id": "ex-3", "conta": "EXEMPLO A", "hora": "--:--", "importancia": "normal",
     "resumo": "Pergunta sobre horário de atendimento", "origem": "exemplo"},
    {"id": "ex-4", "conta": "EXEMPLO B", "hora": "--:--", "importancia": "ignorar",
     "resumo": "Bom dia", "origem": "exemplo"},
]


def _curto(texto, limite=MAX_RESUMO):
    limpo = " ".join(str(texto).split())
    return limpo if len(limpo) <= limite else limpo[: limite - 1].rstrip() + "…"


def classificar_regras(texto):
    """Classificação local sem IA: palavras-chave simples."""
    t = texto.lower()
    if any(p in t for p in URGENTES):
        imp = "urgente"
    elif any(p in t for p in IMPORTANTES):
        imp = "importante"
    elif len(t) < 25 and any(p in t for p in IRRELEVANTES):
        imp = "ignorar"
    else:
        imp = "normal"
    return {"importancia": imp, "resumo": _curto(texto)}


def _local(url):
    return urlparse(url).hostname in LOOPBACK


class Jornal:
    def __init__(self, pasta, ollama_url="http://127.0.0.1:11434", modelo="qwen3.5:4b",
                 cliente=None, limite=LIMITE_BRUTAS, timeout_s=60):
        self.pasta = Path(pasta)
        self.url = ollama_url.rstrip("/")
        self.modelo = modelo
        self.limite = limite
        self.timeout_s = timeout_s
        self.cliente = cliente or httpx.AsyncClient(timeout=timeout_s)
        self._lock = threading.Lock()
        self._brutas = self.pasta / "brutas.json"
        self._resumos = self.pasta / "resumos.json"

    # ---- armazenamento ----------------------------------------------------

    def _ler(self, arquivo, padrao):
        try:
            return json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return padrao

    def _gravar(self, arquivo, dados):
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        tmp = arquivo.with_suffix(".tmp")
        tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        tmp.replace(arquivo)

    def _carregar(self):
        return self._ler(self._brutas, [])

    def _alterar(self, funcao):
        """Lê, altera e grava sob o mesmo trava, para não perder itens."""
        with self._lock:
            brutas = self._carregar()
            resumos = self._ler(self._resumos, {})
            resultado = funcao(brutas, resumos)
            self._gravar(self._brutas, brutas)
            self._gravar(self._resumos, resumos)
            return resultado

    # ---- entrada ----------------------------------------------------------

    def ingerir(self, conta, texto, agora=None):
        """Guarda uma mensagem recebida, pendente de classificação."""
        texto = str(texto or "").strip()[:MAX_TEXTO]
        if not texto:
            raise ValueError("mensagem vazia")
        agora = agora or datetime.now()
        item = {
            "id": uuid.uuid4().hex,
            "conta": str(conta or "conta")[:MAX_CONTA],
            "recebida": agora.isoformat(timespec="seconds"),
            "dia": agora.strftime("%Y-%m-%d"),
            "texto": texto,
            "importancia": None,
            "resumo": "",
            "origem": None,
        }

        def fn(brutas, resumos):
            brutas.append(item)
        self._alterar(fn)
        return item["id"]

    # ---- classificação ----------------------------------------------------

    async def _classificar_ia(self, texto):
        """Pede a classificação ao Ollama local. Devolve None se não der."""
        if not _local(self.url):
            return None
        try:
            r = await self.cliente.post(self.url + "/api/generate", json={
                "model": self.modelo,
                "prompt": PROMPT + texto,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0},
            }, timeout=self.timeout_s)
            r.raise_for_status()
            dados = json.loads(r.json().get("response", ""))
        except (httpx.HTTPError, ValueError, AttributeError):
            return None
        if not isinstance(dados, dict):
            return None
        imp = str(dados.get("importancia", "")).strip().lower()
        if imp not in IMPORTANCIAS:
            return None
        return {"importancia": imp, "resumo": _curto(dados.get("resumo") or texto)}

    async def processar_lote(self, limite=1):
        """Classifica até `limite` mensagens pendentes. Devolve quantas fez."""
        pendentes = [i for i in self._carregar() if i["importancia"] is None][:limite]
        feitos = 0
        for item in pendentes:
            classe = await self._classificar_ia(item["texto"])
            origem = "ollama"
            if classe is None:
                classe = classificar_regras(item["texto"])
                origem = "regras"

            def fn(brutas, resumos, item=item, classe=classe, origem=origem):
                for atual in brutas:
                    if atual["id"] == item["id"] and atual["importancia"] is None:
                        atual["importancia"] = classe["importancia"]
                        atual["resumo"] = classe["resumo"]
                        atual["origem"] = origem
            self._alterar(fn)
            feitos += 1
        return feitos

    # ---- retenção ---------------------------------------------------------

    @staticmethod
    def _anotar(resumos, item):
        dia = resumos.setdefault(item["dia"], {"contagem": {}, "destaques": []})
        imp = item["importancia"] or "normal"
        dia["contagem"][imp] = dia["contagem"].get(imp, 0) + 1
        if imp in DESTAQUES and len(dia["destaques"]) < LIMITE_DESTAQUES_DIA:
            dia["destaques"].append({
                "hora": item["recebida"][11:16],
                "conta": item["conta"],
                "resumo": item["resumo"],
            })

    def limpar(self, agora=None):
        """Apaga o bruto de dias anteriores e aplica o teto. Devolve quantos saíram."""
        hoje = (agora or datetime.now()).strftime("%Y-%m-%d")

        def fn(brutas, resumos):
            saidas = [i for i in brutas if i["dia"] < hoje]
            mantidas = [i for i in brutas if i["dia"] >= hoje]
            if len(mantidas) > self.limite:
                ordem = sorted(mantidas, key=lambda i: (
                    PESO.get(i["importancia"] or "normal", 1), i["recebida"]), reverse=True)
                saidas += ordem[self.limite:]
                mantidas = ordem[: self.limite]
            for item in saidas:
                self._anotar(resumos, item)
            for dia in sorted(resumos)[:-DIAS_DE_RESUMO]:
                del resumos[dia]
            brutas[:] = sorted(mantidas, key=lambda i: i["recebida"])
            return len(saidas)

        return self._alterar(fn)

    # ---- visão para a tela ------------------------------------------------

    def painel(self, agora=None):
        hoje = (agora or datetime.now()).strftime("%Y-%m-%d")
        reais = [i for i in self._carregar() if i["dia"] == hoje]
        fonte = reais if reais else EXEMPLOS
        visto = [{
            "id": i["id"], "conta": i["conta"],
            "hora": i["recebida"][11:16] if reais else i["hora"],
            "importancia": i["importancia"] or "pendente",
            "resumo": i["resumo"] or "aguardando classificação",
            "origem": i["origem"] or "fila",
        } for i in fonte]
        porta = [v for v in visto if v["importancia"] == "urgente"]
        porta += [v for v in visto if v["importancia"] == "importante"]
        return {
            "exemplo": not reais,
            "pendentes": sum(1 for i in reais if i["importancia"] is None),
            "destaques": porta[:MAX_VISTOS],
            "total": len(visto),
            "normal": sum(1 for v in visto if v["importancia"] == "normal"),
            "ignoradas": sum(1 for v in visto if v["importancia"] == "ignorar"),
        }
