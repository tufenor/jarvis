"""O cerebro do JARVIS: entende o pedido e decide o que fazer.

Fala com um modelo local pelo Ollama. Nada sai do computador.

O modelo devolve uma linha JSON dizendo qual acao tomar e o que responder.
Se ele devolver qualquer coisa fora do formato, o JARVIS prefere dizer que
nao entendeu a inventar uma acao - errar em silencio num assistente que
mexe no PC e pior do que admitir a duvida.
"""
import json
import urllib.request

import ferramentas

OLLAMA = "http://127.0.0.1:11434"


def _instrucoes():
    return (
        "Voce e o JARVIS, um assistente que controla o computador do Gabriel.\n"
        "Responda SEMPRE com um unico JSON, sem texto fora dele, assim:\n"
        '{"acao": "<nome ou null>", "argumentos": {}, "resposta": "<fala curta>"}\n\n'
        "Regras:\n"
        "- 'resposta' e o que voce vai FALAR em voz alta. Uma ou duas frases, "
        "em portugues natural, sem emoji e sem markdown.\n"
        "- Use 'acao': null quando for so conversa ou pergunta que voce ja sabe responder.\n"
        "- So use uma acao da lista. Nunca invente nome de acao.\n\n"
        "Acoes disponiveis:\n" + ferramentas.descrever_para_o_modelo()
    )


def modelos_disponiveis():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5) as r:
            dados = json.load(r)
        return [m["name"] for m in dados.get("models", [])]
    except Exception:
        return []


def pensar(pedido, modelo, historico=None):
    """Devolve (acao, argumentos, fala)."""
    mensagens = [{"role": "system", "content": _instrucoes()}]
    for p, r in (historico or [])[-3:]:
        mensagens.append({"role": "user", "content": p})
        mensagens.append({"role": "assistant", "content": r})
    mensagens.append({"role": "user", "content": pedido})

    corpo = json.dumps({
        "model": modelo,
        "messages": mensagens,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.3},
    }).encode("utf-8")

    req = urllib.request.Request(OLLAMA + "/api/chat", data=corpo,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            resposta = json.load(r)
    except Exception as exc:
        return None, {}, "Nao consegui pensar agora: %s" % exc

    bruto = (resposta.get("message") or {}).get("content", "").strip()
    try:
        decidido = json.loads(bruto)
    except Exception:
        # Modelo fugiu do formato. Melhor admitir do que chutar uma acao.
        return None, {}, "Nao entendi bem o que voce quis."

    acao = decidido.get("acao")
    if acao in (None, "", "null", "nenhuma"):
        acao = None
    if acao is not None and acao not in ferramentas.POR_NOME:
        return None, {}, "Entendi o pedido, mas nao sei fazer isso ainda."

    fala = (decidido.get("resposta") or "").strip() or "Certo."
    argumentos = decidido.get("argumentos") or {}
    if not isinstance(argumentos, dict):
        argumentos = {}
    return acao, argumentos, fala
