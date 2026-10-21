"""As maos do JARVIS: o que ele consegue de fato fazer.

Cada ferramenta e uma funcao simples com descricao. O cerebro escolhe qual
chamar. Nao existe ferramenta de "rodar qualquer comando": e poderosa demais
para ficar na mao de um modelo que pode errar. Acoes perigosas pedem
confirmacao falada antes.
"""
import datetime
import json
import os
import subprocess
import urllib.parse
import urllib.request

IP_PLACA = "192.168.0.7"
TIMEOUT = 6


def _placa(rota):
    url = "http://%s%s" % (IP_PLACA, rota)
    with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8", "replace")


# ------------------------------------------------------------- o mundo
def que_horas_sao(**_):
    agora = datetime.datetime.now()
    return agora.strftime("Sao %H:%M de %d/%m/%Y.")


def abrir_programa(nome: str, **_):
    """Abre um programa ou site. Usa o proprio Windows para resolver o nome."""
    conhecidos = {
        "navegador": "https://www.google.com",
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "whatsapp": "https://web.whatsapp.com",
        "calculadora": "calc.exe",
        "bloco de notas": "notepad.exe",
        "explorador": "explorer.exe",
        "configuracoes": "ms-settings:",
    }
    alvo = conhecidos.get(nome.strip().lower(), nome)
    try:
        os.startfile(alvo)
        return "Abri %s." % nome
    except Exception:
        try:
            subprocess.Popen(["cmd", "/c", "start", "", alvo], shell=False)
            return "Abri %s." % nome
        except Exception as exc:
            return "Nao consegui abrir %s: %s" % (nome, exc)


def pesquisar_na_web(assunto: str, **_):
    """Abre a busca no navegador. Nao le a pagina - so leva o usuario ate ela."""
    url = "https://www.google.com/search?q=" + urllib.parse.quote(assunto)
    os.startfile(url)
    return "Pesquisando por %s." % assunto


# ------------------------------------------------------ mundo fisico
def ler_sensores(**_):
    try:
        d = json.loads(_placa("/status"))
    except Exception as exc:
        return "Nao consegui falar com a placa: %s" % exc
    partes = []
    if d.get("temperature") is not None:
        partes.append("%d graus" % d["temperature"])
    if d.get("humidity") is not None:
        partes.append("%d por cento de umidade" % d["humidity"])
    partes.append("com movimento" if d.get("motion") else "sem movimento")
    return "Agora esta " + ", ".join(partes) + "."


def controlar_luz(ligar: bool = True, **_):
    try:
        _placa("/led/on" if ligar else "/led/off")
        return "Luz ligada." if ligar else "Luz desligada."
    except Exception as exc:
        return "Nao consegui controlar a luz: %s" % exc


def suspender_computador(**_):
    """Perigosa: quem chama precisa ter confirmado antes."""
    try:
        _placa("/dormir-pc")
        return "Suspendendo o computador."
    except Exception as exc:
        return "Nao consegui suspender: %s" % exc


# ------------------------------------------------------------ catalogo
CATALOGO = [
    {"nome": "que_horas_sao", "funcao": que_horas_sao, "perigosa": False,
     "descricao": "Diz a hora e a data de agora.", "parametros": {}},

    {"nome": "abrir_programa", "funcao": abrir_programa, "perigosa": False,
     "descricao": "Abre um programa ou site no computador.",
     "parametros": {"nome": "nome do programa ou site, ex: youtube, calculadora"}},

    {"nome": "pesquisar_na_web", "funcao": pesquisar_na_web, "perigosa": False,
     "descricao": "Pesquisa um assunto no Google, abrindo o navegador.",
     "parametros": {"assunto": "o que pesquisar"}},

    {"nome": "ler_sensores", "funcao": ler_sensores, "perigosa": False,
     "descricao": "Le temperatura, umidade e movimento do ambiente.",
     "parametros": {}},

    {"nome": "controlar_luz", "funcao": controlar_luz, "perigosa": False,
     "descricao": "Liga ou desliga a luz conectada.",
     "parametros": {"ligar": "true para ligar, false para desligar"}},

    {"nome": "suspender_computador", "funcao": suspender_computador,
     "perigosa": True,
     "descricao": "Coloca o computador em suspensao.", "parametros": {}},
]

POR_NOME = {f["nome"]: f for f in CATALOGO}


def descrever_para_o_modelo():
    linhas = []
    for f in CATALOGO:
        params = ", ".join("%s (%s)" % (k, v) for k, v in f["parametros"].items())
        linhas.append("- %s: %s%s" % (
            f["nome"], f["descricao"],
            (" Parametros: " + params) if params else " Sem parametros."))
    return "\n".join(linhas)


def executar(nome, argumentos):
    ferramenta = POR_NOME.get(nome)
    if ferramenta is None:
        return False, "Nao conheco a acao '%s'." % nome
    try:
        return True, ferramenta["funcao"](**(argumentos or {}))
    except TypeError as exc:
        return False, "Argumentos errados para %s: %s" % (nome, exc)
    except Exception as exc:
        return False, "A acao %s falhou: %s" % (nome, exc)
