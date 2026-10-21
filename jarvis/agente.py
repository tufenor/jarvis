"""O agente: recebe um pedido, consulta o cérebro, executa ferramentas, responde.

Três garantias que importam mais que esperteza:

1. Nada fora da lista de ferramentas roda, e argumento inválido não roda.
2. Ação perigosa só roda depois de um "sim" explícito do usuário.
3. Resposta fora do formato vira "não entendi", nunca um chute.
"""
import asyncio
import time
import unicodedata

from .cerebro import Resultado
from .ferramentas import ErroFerramenta, validar
from .simulador import AgenteSimulado

MAX_RODADAS = 5            # cérebro ↔ ferramentas por pedido; evita laço infinito
VALIDADE_CONFIRMACAO_S = 60
CONVERSA_ESQUECE_APOS_S = 300

PALAVRAS_SIM = {"sim", "confirmo", "confirma", "confirmado", "pode", "claro", "isso", "manda", "positivo", "ok"}

NAO_ENTENDI = "Não entendi o pedido com segurança. Pode repetir de outro jeito?"


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def eh_confirmacao(texto):
    palavras = sem_acento(texto.lower()).replace(",", " ").replace(".", " ").replace("!", " ").split()
    if not palavras or "nao" in palavras:
        return False
    return palavras[0] in PALAVRAS_SIM


class Agente(AgenteSimulado):
    def __init__(self, painel, cerebro, ferramentas):
        super().__init__(painel)
        self.cerebro = cerebro
        self.ferramentas = ferramentas
        self.pendente = None
        self.ultimo_pedido = 0.0

    async def verificar_cerebro(self):
        ok, motivo = await self.cerebro.disponivel()
        self.painel.cerebro.update(nome=self.cerebro.nome, online=ok, motivo=motivo)
        if not ok:
            self.painel.registrar("erro", f"Cérebro indisponível: {motivo}")
        await self.painel.publicar()
        return ok

    async def cancelar(self):
        if self.pendente:
            self.cerebro.desfazer(self.pendente["marca"])
            self.pendente = None
        await super().cancelar()

    async def _escutar(self):
        self.painel.registrar("sistema", "Microfone entra na etapa 3; por enquanto, digite.")
        await self._mudar("repouso", "microfone ainda não ligado — use a barra de comando")

    # ---- pedido ----------------------------------------------------------

    async def _processar(self, texto):
        self.painel.agente["ultima_fala"] = texto
        self.painel.registrar("fala", texto)

        if self.pendente and time.monotonic() - self.pendente["quando"] > VALIDADE_CONFIRMACAO_S:
            self.cerebro.desfazer(self.pendente["marca"])
            self.pendente = None
            self.painel.registrar("sistema", "Confirmação expirou; nada foi feito")

        if self.pendente:
            await self._resolver_confirmacao(texto)
            return

        # Cérebro fora (sem chave, sem internet, Ollama parado): dizer o motivo
        # é mais útil que um erro genérico depois de esperar o timeout.
        if not self.painel.cerebro.get("online", True):
            await self._mudar("pensando", f"verificando {self.cerebro.nome}")
            if not await self.verificar_cerebro():
                await self._responder(f"Estou sem cérebro agora: {self.painel.cerebro['motivo']}.")
                return

        if time.monotonic() - self.ultimo_pedido > CONVERSA_ESQUECE_APOS_S or self.cerebro.cheio():
            self.cerebro.novo_dialogo()
        self.ultimo_pedido = time.monotonic()

        marca = self.cerebro.marcar()
        try:
            await self._mudar("pensando", f"consultando {self.cerebro.nome}")
            passo = await self._consultar(self.cerebro.falar(texto))
            await self._rodadas(passo, marca)
        except asyncio.CancelledError:
            # Interrompido no meio: o histórico não pode ficar com pergunta sem resposta.
            self.cerebro.desfazer(marca)
            raise
        except Exception as exc:
            self.cerebro.desfazer(marca)
            await self._falha(exc)

    async def _consultar(self, corrotina):
        inicio = time.monotonic()
        passo = await corrotina
        self.painel.registrar("cerebro", f"{self.cerebro.nome} respondeu em {time.monotonic() - inicio:.1f} s")
        return passo

    async def _rodadas(self, passo, marca):
        for _ in range(MAX_RODADAS):
            if passo is None:
                return
            if passo.problema:
                self.cerebro.desfazer(marca)
                self.painel.registrar("erro", f"Resposta fora do formato: {passo.problema}")
                await self._responder(NAO_ENTENDI)
                return
            if not passo.chamadas:
                await self._responder(passo.texto)
                return

            invalida = self._primeira_chamada_invalida(passo.chamadas)
            if invalida:
                self.cerebro.desfazer(marca)
                self.painel.registrar("erro", f"Chamada recusada: {invalida}")
                await self._responder(NAO_ENTENDI)
                return

            perigosas = [c for c in passo.chamadas if self.ferramentas[c.nome].perigosa]
            if perigosas:
                self.pendente = {"chamadas": passo.chamadas, "marca": marca, "quando": time.monotonic()}
                pergunta = self.ferramentas[perigosas[0].nome].pergunta_confirmacao
                self.painel.registrar("sistema", f"Aguardando confirmação: {perigosas[0].nome}")
                await self._responder(pergunta + " Diga sim ou não.", detalhe_final="aguardando confirmação")
                return

            resultados = await self._executar(passo.chamadas)
            await self._mudar("pensando", f"consultando {self.cerebro.nome}")
            passo = await self._consultar(self.cerebro.devolver(resultados))

        self.cerebro.desfazer(marca)
        self.painel.registrar("erro", "Muitas rodadas de ferramentas; parei por segurança")
        await self._responder("Me perdi nesse pedido. Pode repetir mais simples?")

    def _primeira_chamada_invalida(self, chamadas):
        for c in chamadas:
            if c.nome not in self.ferramentas:
                return f"ferramenta inexistente '{c.nome}'"
            erro = validar(self.ferramentas[c.nome], c.argumentos)
            if erro:
                return f"{c.nome}: {erro}"
        return None

    async def _executar(self, chamadas):
        resultados = []
        for c in chamadas:
            await self._mudar("executando", f"ferramenta: {c.nome}")
            try:
                texto = await self.ferramentas[c.nome].funcao(**c.argumentos)
                resultados.append(Resultado(c, texto))
                self.painel.registrar("acao", f"{c.nome} → {texto}")
            except ErroFerramenta as exc:
                resultados.append(Resultado(c, f"falhou: {exc}", erro=True))
                self.painel.registrar("erro", f"{c.nome} falhou: {exc}")
        return resultados

    async def _resolver_confirmacao(self, texto):
        pendente, self.pendente = self.pendente, None
        if eh_confirmacao(texto):
            self.painel.registrar("sistema", "Confirmado pelo usuário")
            resultados = await self._executar(pendente["chamadas"])
        else:
            self.painel.registrar("sistema", "Não confirmado; nada foi feito")
            resultados = [Resultado(c, "o usuário NÃO confirmou; nada foi feito") for c in pendente["chamadas"]]
        try:
            await self._mudar("pensando", f"consultando {self.cerebro.nome}")
            passo = await self._consultar(self.cerebro.devolver(resultados))
            await self._rodadas(passo, pendente["marca"])
        except asyncio.CancelledError:
            self.cerebro.desfazer(pendente["marca"])
            raise
        except Exception as exc:
            self.cerebro.desfazer(pendente["marca"])
            await self._falha(exc)

    async def _responder(self, texto, detalhe_final="aguardando comando"):
        self.painel.agente["ultima_resposta"] = texto
        self.painel.registrar("resposta", texto)
        await self._mudar("respondendo", "respondendo (voz entra na etapa 3)")
        # Sem voz ainda: o núcleo fica no estado "respondendo" o tempo que a
        # frase levaria para ser falada, para o ritmo já ser o de verdade.
        await self._niveis(min(1.2 + len(texto) / 18, 8), lambda t: 0.35)
        await self._mudar("repouso", detalhe_final)


    async def _falha(self, exc):
        """Erro de rede/API vira estado de erro visível, nunca silêncio."""
        self.pendente = None
        bruto = getattr(exc, "message", None) or str(exc)
        detalhe = "o cérebro não respondeu — veja ATIVIDADE"
        # Os casos comuns ganham frase que diz o que fazer; o resto vai cru para o log.
        if "credit balance" in bruto:
            detalhe = "conta da API sem crédito — console.anthropic.com → Billing"
        elif "authentication" in bruto.lower() or "api_key" in bruto:
            detalhe = "chave da API ausente ou inválida no .env"
        self.painel.registrar("erro", f"Cérebro falhou: {detalhe} ({type(exc).__name__}: {bruto})"[:300])
        await self._mudar("erro", detalhe)
        await asyncio.sleep(3)
        await self._mudar("repouso", "aguardando comando")
