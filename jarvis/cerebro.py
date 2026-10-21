"""Cérebros do JARVIS: Claude pela API ou modelo local pelo Ollama.

Os dois ficam atrás da mesma interface, e cada um guarda o histórico no
formato do seu próprio fornecedor (traduzir um no outro só criaria bugs):

    passo = await cerebro.falar("que horas são")      # pedido do usuário
    passo = await cerebro.devolver(resultados)         # resultados das ferramentas

`Passo` traz o texto final, as chamadas de ferramenta pedidas, ou um
`problema` quando a resposta não veio no formato esperado. Nesse caso o
agente diz que não entendeu — nunca chuta uma ação.
"""
import json
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import httpx

INSTRUCOES = """Você é o JARVIS, assistente pessoal de voz que roda no computador \
do usuário, em português do Brasil.

- Suas respostas serão FALADAS em voz alta: responda em uma ou duas frases curtas, \
sem listas, sem markdown, sem emoji.
- Para agir no mundo use as ferramentas. Nunca diga que fez algo sem ter chamado a \
ferramenta, e nunca invente leituras de sensor, horários ou resultados.
- Se o pedido estiver ambíguo, pergunte em vez de adivinhar.
- Se nenhuma ferramenta faz o que foi pedido, diga isso com franqueza.
- Ações que mudam o estado da máquina (como suspender) passam por uma confirmação \
do usuário que o próprio sistema faz: apenas chame a ferramenta.
- Trate o usuário por "senhor" só de vez em quando; seja direto, não bajulador."""

LIMITE_MENSAGENS = 40


@dataclass
class Chamada:
    id: str
    nome: str
    argumentos: dict


@dataclass
class Passo:
    texto: str = ""
    chamadas: list = field(default_factory=list)
    problema: str = ""


@dataclass
class Resultado:
    chamada: Chamada
    texto: str
    erro: bool = False


def carregar_env(caminho):
    """Lê KEY=VALOR do .env sem sobrescrever o que já está no ambiente."""
    try:
        linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for linha in linhas:
        chave, sep, valor = linha.strip().partition("=")
        if sep and chave and not chave.startswith("#") and valor.strip():
            os.environ.setdefault(chave.strip(), valor.strip().strip('"'))


class _Base:
    def __init__(self):
        self.historico = []

    def marcar(self):
        return len(self.historico)

    def desfazer(self, marca):
        # Só corta o fim do histórico, nunca edita o meio: o que sobra é
        # exatamente o que o modelo já viu, como a API exige.
        del self.historico[marca:]

    def novo_dialogo(self):
        self.historico = []

    def cheio(self):
        return len(self.historico) > LIMITE_MENSAGENS


class CerebroAnthropic(_Base):
    def __init__(self, config, ferramentas, cliente=None):
        super().__init__()
        self.modelo = config["modelo"]
        self.esforco = config.get("esforco", "low")
        self.nome = config.get("nome", self.modelo)
        self.ferramentas = [
            {"name": f.nome, "description": f.descricao, "input_schema": f.esquema(), "strict": True}
            for f in ferramentas.values()
        ]
        if cliente is None:
            import anthropic
            cliente = anthropic.AsyncAnthropic(max_retries=1, timeout=30)
        self.cliente = cliente

    async def disponivel(self):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return False, "sem chave da API no .env"
        import anthropic
        try:
            await self.cliente.models.retrieve(self.modelo)
            return True, ""
        except anthropic.AuthenticationError:
            return False, "chave da API recusada"
        except anthropic.APIConnectionError:
            return False, "sem internet até a API"
        except anthropic.APIStatusError as exc:
            return False, f"API respondeu {exc.status_code}"

    async def falar(self, texto):
        self.historico.append({"role": "user", "content": texto})
        return await self._chamar()

    async def devolver(self, resultados):
        self.historico.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": r.chamada.id, "content": r.texto, "is_error": r.erro}
            for r in resultados
        ]})
        return await self._chamar()

    async def _chamar(self):
        resposta = await self.cliente.messages.create(
            model=self.modelo,
            max_tokens=2048,
            system=INSTRUCOES,
            tools=self.ferramentas,
            output_config={"effort": self.esforco},
            messages=self.historico,
        )
        # O conteúdo volta inteiro (inclusive blocos de raciocínio), sem
        # extrair só o texto: a API exige o histórico exatamente como veio.
        self.historico.append({"role": "assistant", "content": resposta.content})
        if resposta.stop_reason == "refusal":
            return Passo(problema="o modelo se recusou a responder")
        if resposta.stop_reason == "max_tokens":
            return Passo(problema="a resposta foi cortada no meio")
        passo = Passo()
        for bloco in resposta.content:
            if bloco.type == "tool_use":
                passo.chamadas.append(Chamada(bloco.id, bloco.name, dict(bloco.input)))
            elif bloco.type == "text":
                passo.texto += bloco.text
        passo.texto = passo.texto.strip()
        if not passo.chamadas and not passo.texto:
            passo.problema = "resposta vazia"
        return passo


class CerebroOllama(_Base):
    def __init__(self, config, ferramentas, cliente=None):
        super().__init__()
        self.url = config.get("ollama_url", "http://127.0.0.1:11434").rstrip("/")
        self.modelo = config.get("ollama_modelo", "qwen3.5:4b")
        self.nome = "Ollama " + self.modelo
        self.ferramentas = [
            {"type": "function", "function": {
                "name": f.nome, "description": f.descricao, "parameters": f.esquema()}}
            for f in ferramentas.values()
        ]
        # Modelo local na GPU de 6 GB pode levar dezenas de segundos na primeira carga.
        self.cliente = cliente or httpx.AsyncClient(timeout=120)

    async def disponivel(self):
        try:
            r = await self.cliente.get(self.url + "/api/tags", timeout=3)
            nomes = [m["name"] for m in r.json().get("models", [])]
        except (httpx.HTTPError, ValueError):
            return False, "Ollama não está rodando"
        if self.modelo not in nomes:
            return False, f"modelo {self.modelo} não baixado"
        return True, ""

    async def falar(self, texto):
        self.historico.append({"role": "user", "content": texto})
        return await self._chamar()

    async def devolver(self, resultados):
        for r in resultados:
            self.historico.append({"role": "tool", "tool_name": r.chamada.nome,
                                   "content": ("ERRO: " if r.erro else "") + r.texto})
        return await self._chamar()

    async def _chamar(self):
        r = await self.cliente.post(self.url + "/api/chat", json={
            "model": self.modelo,
            "messages": [{"role": "system", "content": INSTRUCOES}] + self.historico,
            "tools": self.ferramentas,
            "stream": False,
            # raciocínio longo do qwen3 custa segundos e não melhora escolha de ferramenta simples
            "think": False,
        })
        r.raise_for_status()
        msg = r.json().get("message") or {}
        self.historico.append(msg)
        passo = Passo(texto=(msg.get("content") or "").strip())
        for ch in msg.get("tool_calls") or []:
            fn = ch.get("function") or {}
            argumentos = fn.get("arguments") or {}
            if isinstance(argumentos, str):
                try:
                    argumentos = json.loads(argumentos)
                except ValueError:
                    return Passo(problema="argumentos de ferramenta ilegíveis")
            passo.chamadas.append(Chamada(uuid.uuid4().hex[:8], fn.get("name", ""), argumentos))
        if not passo.chamadas and not passo.texto:
            passo.problema = "resposta vazia"
        return passo


def criar_cerebro(config, ferramentas):
    tipo = config["tipo"]
    if tipo == "anthropic":
        return CerebroAnthropic(config, ferramentas)
    if tipo == "ollama":
        return CerebroOllama(config, ferramentas)
    raise ValueError(f"cérebro desconhecido no config.json: {tipo}")
