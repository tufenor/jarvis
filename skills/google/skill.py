"""Google Agenda e Google Drive.

O que o JARVIS pode: LER a agenda e CRIAR evento; PROCURAR e ABRIR no Drive.
Apagar evento e mexer em arquivo do Drive ficaram de fora de propósito —
são coisas que um erro de transcrição não deveria conseguir fazer.

Credenciais: o usuário baixa `dados/google_credenciais.json` do Google Cloud
(ver `docs/GOOGLE.md`). O token fica em `dados/google_token.json`. Os dois
estão fora do git. Nada de chave escrita no código.
"""
import asyncio
import re
from datetime import datetime, time, timedelta
from pathlib import Path

from jarvis.ferramentas import ErroFerramenta, Ferramenta

RAIZ = Path(__file__).resolve().parents[2]
CREDENCIAIS = RAIZ / "dados" / "google_credenciais.json"
TOKEN = RAIZ / "dados" / "google_token.json"

# Só o necessário: criar evento na agenda e LER o Drive.
ESCOPOS = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/drive.readonly",
]

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _credenciais(interativo=False):
    """Devolve credenciais válidas, renovando o token quando dá."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    cred = None
    if TOKEN.is_file():
        try:
            cred = Credentials.from_authorized_user_file(str(TOKEN), ESCOPOS)
        except ValueError:
            cred = None
    if cred and cred.valid:
        return cred
    if cred and cred.expired and cred.refresh_token:
        cred.refresh(Request())
        TOKEN.write_text(cred.to_json(), encoding="utf-8")
        return cred
    if not interativo:
        raise ErroFerramenta(
            "ainda não estou autorizado na sua conta Google. Diga: Jarvis, autoriza o Google"
        )
    if not CREDENCIAIS.is_file():
        raise ErroFerramenta(
            "falta o arquivo de credenciais do Google. Veja as instruções em docs barra GOOGLE ponto M D"
        )
    fluxo = InstalledAppFlow.from_client_secrets_file(str(CREDENCIAIS), ESCOPOS)
    cred = fluxo.run_local_server(port=0, prompt="consent")
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(cred.to_json(), encoding="utf-8")
    return cred


def _servico(nome, versao, interativo=False):
    from googleapiclient.discovery import build
    return build(nome, versao, credentials=_credenciais(interativo), cache_discovery=False)


def _erro_legivel(exc):
    from googleapiclient.errors import HttpError
    if isinstance(exc, HttpError):
        return f"o Google respondeu {exc.resp.status}"
    if isinstance(exc, ErroFerramenta):
        return str(exc)
    return f"{type(exc).__name__}"


def quando_em_palavras(inicio, agora=None):
    """'2026-10-22T14:00:00-03:00' -> 'amanhã às 14h'."""
    agora = agora or datetime.now()
    if len(inicio) == 10:  # dia inteiro
        dia = datetime.strptime(inicio, "%Y-%m-%d").date()
        hora = ""
    else:
        quando = datetime.fromisoformat(inicio)
        # Sem zero à esquerda: falado, "09h30" sairia estranho.
        hora = f" às {quando.hour}h{quando.minute:02d}".replace("h00", "h")
        dia = quando.date()
    diferenca = (dia - agora.date()).days
    if diferenca == 0:
        nome = "hoje"
    elif diferenca == 1:
        nome = "amanhã"
    elif 0 < diferenca < 7:
        nome = DIAS[dia.weekday()]
    else:
        nome = f"{dia.day} de {MESES[dia.month - 1]}"
    return nome + hora


def interpretar_quando(texto, agora=None):
    """Aceita 'amanhã às 15h', 'hoje 9:30' ou uma data ISO. Devolve datetime."""
    agora = agora or datetime.now()
    limpo = texto.strip().lower()
    try:
        return datetime.fromisoformat(texto.strip())
    except ValueError:
        pass
    dia = agora.date()
    if "amanh" in limpo:
        dia += timedelta(days=1)
    elif "depois de amanh" in limpo:
        dia += timedelta(days=2)
    else:
        for i, nome in enumerate(DIAS):
            if nome in limpo:
                adiante = (i - agora.weekday()) % 7 or 7
                dia = agora.date() + timedelta(days=adiante)
                break
    m = re.search(r"(\d{1,2})\s*(?::|h|horas?)\s*(\d{2})?", limpo)
    if not m:
        raise ErroFerramenta("não entendi o horário; diga algo como 'amanhã às 15h'")
    hora, minuto = int(m.group(1)), int(m.group(2) or 0)
    if not (0 <= hora <= 23 and 0 <= minuto <= 59):
        raise ErroFerramenta("esse horário não existe")
    return datetime.combine(dia, time(hora, minuto))


def criar(contexto):
    abrir = contexto["abrir"]

    async def autorizar_google():
        if not CREDENCIAIS.is_file():
            raise ErroFerramenta(
                "primeiro você precisa baixar o arquivo de credenciais do Google Cloud; "
                "as instruções estão no arquivo docs barra GOOGLE"
            )
        # Abre o navegador para o usuário aprovar; a janela é dele, não minha.
        await asyncio.to_thread(_credenciais, True)
        return "Pronto, estou autorizado na sua conta Google."

    async def ver_agenda(dias=1):
        if not 1 <= dias <= 30:
            raise ErroFerramenta("posso ver de 1 a 30 dias")

        def buscar():
            servico = _servico("calendar", "v3")
            agora = datetime.now().astimezone()
            fim = agora + timedelta(days=dias)
            r = servico.events().list(
                calendarId="primary", timeMin=agora.isoformat(), timeMax=fim.isoformat(),
                singleEvents=True, orderBy="startTime", maxResults=15,
            ).execute()
            return r.get("items", [])
        try:
            eventos = await asyncio.to_thread(buscar)
        except Exception as exc:
            raise ErroFerramenta(f"não consegui ler a agenda: {_erro_legivel(exc)}")
        if not eventos:
            return "Nada na agenda" + (" para hoje." if dias == 1 else f" para os próximos {dias} dias.")
        partes = []
        for e in eventos[:8]:
            inicio = e["start"].get("dateTime") or e["start"].get("date")
            partes.append(f"{quando_em_palavras(inicio)}: {e.get('summary', 'sem título')}")
        return "Na agenda: " + "; ".join(partes) + "."

    async def criar_evento(titulo, quando, duracao_min=60):
        if not 5 <= duracao_min <= 1440:
            raise ErroFerramenta("a duração tem que ficar entre 5 minutos e 24 horas")
        inicio = interpretar_quando(quando)

        def gravar():
            servico = _servico("calendar", "v3")
            corpo = {
                "summary": titulo,
                "start": {"dateTime": inicio.astimezone().isoformat()},
                "end": {"dateTime": (inicio + timedelta(minutes=duracao_min)).astimezone().isoformat()},
            }
            return servico.events().insert(calendarId="primary", body=corpo).execute()
        try:
            await asyncio.to_thread(gravar)
        except Exception as exc:
            raise ErroFerramenta(f"não consegui criar o evento: {_erro_legivel(exc)}")
        return f"Marquei {titulo} para {quando_em_palavras(inicio.isoformat())}."

    async def procurar_no_drive(nome):
        def buscar():
            servico = _servico("drive", "v3")
            # O nome vai como parâmetro da consulta, não concatenado cru.
            seguro = nome.replace("\\", "\\\\").replace("'", "\\'")
            r = servico.files().list(
                q=f"name contains '{seguro}' and trashed = false",
                fields="files(id, name, mimeType, webViewLink, modifiedTime)",
                pageSize=10, orderBy="modifiedTime desc",
            ).execute()
            return r.get("files", [])
        try:
            arquivos = await asyncio.to_thread(buscar)
        except Exception as exc:
            raise ErroFerramenta(f"não consegui procurar no Drive: {_erro_legivel(exc)}")
        if not arquivos:
            return f"Não achei nada no Drive com '{nome}'."
        nomes = "; ".join(a["name"] for a in arquivos[:6])
        return f"Achei {len(arquivos)} no Drive: {nomes}."

    async def abrir_do_drive(nome):
        def buscar():
            servico = _servico("drive", "v3")
            seguro = nome.replace("\\", "\\\\").replace("'", "\\'")
            r = servico.files().list(
                q=f"name contains '{seguro}' and trashed = false",
                fields="files(name, webViewLink)", pageSize=1, orderBy="modifiedTime desc",
            ).execute()
            return r.get("files", [])
        try:
            arquivos = await asyncio.to_thread(buscar)
        except Exception as exc:
            raise ErroFerramenta(f"não consegui procurar no Drive: {_erro_legivel(exc)}")
        if not arquivos:
            raise ErroFerramenta(f"não achei '{nome}' no seu Drive")
        await asyncio.to_thread(abrir, arquivos[0]["webViewLink"])
        return f"Abri {arquivos[0]['name']} no navegador."

    return [
        Ferramenta("autorizar_google",
                   "Abre o navegador para o usuário autorizar o JARVIS na conta Google dele. "
                   "Use quando outra ferramenta do Google disser que falta autorização.",
                   autorizar_google, resposta_pronta=True),
        Ferramenta("ver_agenda",
                   "Lê os próximos compromissos do Google Agenda do usuário.", ver_agenda,
                   {"dias": {"type": "integer", "description": "Quantos dias olhar à frente, de 1 a 30."}},
                   [], resposta_pronta=True),
        Ferramenta("criar_evento", "Marca um compromisso novo no Google Agenda.", criar_evento,
                   {"titulo": {"type": "string"},
                    "quando": {"type": "string", "description": "Ex.: 'amanhã às 15h', 'sexta 9:30'."},
                    "duracao_min": {"type": "integer", "description": "Duração em minutos (padrão 60)."}},
                   ["titulo", "quando"],
                   perigosa=True,
                   pergunta_confirmacao=lambda a: f"Confirma marcar {a.get('titulo')} para {a.get('quando')}?",
                   resposta_pronta=True),
        Ferramenta("procurar_no_drive", "Procura arquivos no Google Drive do usuário pelo nome.",
                   procurar_no_drive, {"nome": {"type": "string"}}, ["nome"], resposta_pronta=True),
        Ferramenta("abrir_do_drive", "Abre no navegador um arquivo do Google Drive, pelo nome.",
                   abrir_do_drive, {"nome": {"type": "string"}}, ["nome"], resposta_pronta=True),
    ]
