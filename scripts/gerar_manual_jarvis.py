from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
    TableStyle,
)


ROOT = Path(r"C:\JARVIS")
OUT = ROOT / "manual" / "Manual_JARVIS_ESP32.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

PHOTOS = [
    (Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\934C9752-84F5-43C8-8E5E-D9AD4B83A3E2\1-Foto-1.jpg"), "ESP32-S3 DevKitC-1 N16R8 ligada por USB-C"),
    (Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\8FFB5658-81D5-47DF-A18D-4B1B72FE1DB5\2-Foto-2.jpg"), "Kit de protoboard, cabos, LEDs, resistores e módulos"),
    (Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\8FFB5658-81D5-47DF-A18D-4B1B72FE1DB5\3-Foto-3.jpg"), "Módulo de alimentação da protoboard"),
    (Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\EF787F3C-CABB-45EE-A53E-74CE1FDD9C32\2-Foto-2.jpg"), "Power bank com tela de carga"),
]

NAVY = colors.HexColor("#071426")
CYAN = colors.HexColor("#21D4FD")
GREEN = colors.HexColor("#55E39A")
RED = colors.HexColor("#FF6B6B")
LIGHT = colors.HexColor("#EAF2FA")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Cover", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=30, leading=34, alignment=TA_CENTER, textColor=CYAN, spaceAfter=12))
styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"], fontName="Helvetica", fontSize=13, leading=18, alignment=TA_CENTER, textColor=colors.white))
styles.add(ParagraphStyle(name="H1J", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=CYAN, spaceBefore=8, spaceAfter=10))
styles.add(ParagraphStyle(name="H2J", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=6, spaceAfter=6))
styles.add(ParagraphStyle(name="BodyJ", parent=styles["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15, textColor=NAVY, spaceAfter=7))
styles.add(ParagraphStyle(name="SmallJ", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.HexColor("#38516A"), alignment=TA_CENTER))
styles.add(ParagraphStyle(name="Step", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=GREEN, spaceBefore=7, spaceAfter=5))
styles.add(ParagraphStyle(name="Warning", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=RED, backColor=colors.HexColor("#FFF0F0"), borderColor=RED, borderWidth=0.6, borderPadding=7, spaceBefore=5, spaceAfter=8))


def p(text, style="BodyJ"):
    return Paragraph(text, styles[style])


def image(path, width=15 * cm, max_height=10 * cm):
    if not path.exists():
        return p(f"Imagem não encontrada: {path.name}", "SmallJ")
    img = Image(str(path))
    ratio = min(width / img.imageWidth, max_height / img.imageHeight)
    img.drawWidth = img.imageWidth * ratio
    img.drawHeight = img.imageHeight * ratio
    return img


def photo_card(path, caption, width=7.3 * cm):
    img = image(path, width=width, max_height=7.5 * cm)
    return [img, Spacer(1, 0.12 * cm), p(caption, "SmallJ")]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#55718A"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(1.6 * cm, 0.85 * cm, "JARVIS - Manual de montagem ESP32-S3")
    canvas.drawRightString(19.4 * cm, 0.85 * cm, f"Página {doc.page}")
    canvas.restoreState()


story = []

# Capa
story.append(Spacer(1, 2.2 * cm))
story.append(p("J.A.R.V.I.S.", "Cover"))
story.append(p("Manual ilustrado de montagem", "Subtitle"))
story.append(Spacer(1, 0.5 * cm))
story.append(p("ESP32-S3 DevKitC-1 N16R8 + sensores e atuadores", "Subtitle"))
story.append(Spacer(1, 1.0 * cm))
story.append(image(PHOTOS[0][0], width=14 * cm, max_height=9 * cm))
story.append(Spacer(1, 0.7 * cm))
story.append(p("Versão 1.0 - montagem segura, passo a passo", "Subtitle"))
story.append(PageBreak())

# Parts inventory
story.append(p("1. Conheça as peças", "H1J"))
story.append(p("Antes de ligar qualquer coisa, separe as peças sobre a mesa. A primeira montagem será somente de teste: ESP32, protoboard e alimentação. Os sensores entram depois, um por vez.", "BodyJ"))
cards = []
for path, caption in PHOTOS[1:]:
    cards.append(photo_card(path, caption))
table = Table([[cards[0], cards[1]], [cards[2], [p("Peças principais", "H2J"), p("ESP32-S3 N16R8; cabo USB-C de dados; protoboard MB-102; fios Dupont; LEDs e resistores; DHT11; PIR; LCD I2C; RC522; servo MG90/SG90; PCA9685; buzzer e fonte.", "BodyJ")]]], colWidths=[8.4 * cm, 8.4 * cm])
table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#B6C7D8")), ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6E0EA"))]))
story.append(table)
story.append(Spacer(1, 0.25 * cm))
story.append(p("Atenção: o ESP32 usa lógica de 3,3 V. Nunca aplique 5 V diretamente em um pino GPIO.", "Warning"))
story.append(PageBreak())

# Step 1
story.append(p("2. Etapa 1 - preparar a placa", "H1J"))
story.append(p("Objetivo: confirmar que o JARVIS inicia sozinho antes de conectar sensores.", "BodyJ"))
story.append(p("PASSO 1", "Step"))
story.append(p("Coloque a ESP32 sobre uma superfície não metálica. Localize a entrada USB-C da placa e não conecte ainda nenhum sensor aos pinos.", "BodyJ"))
story.append(image(PHOTOS[0][0], width=12 * cm, max_height=8.5 * cm))
story.append(p("A placa já foi identificada pelo computador na porta COM6.", "SmallJ"))
story.append(p("PASSO 2", "Step"))
story.append(p("Use um cabo USB-C que transmita dados. Cabos que apenas carregam a power bank não permitem gravar o firmware.", "BodyJ"))
story.append(p("PASSO 3", "Step"))
story.append(p("Conecte a placa ao PC. O firmware atual deve mostrar no monitor serial: <b>JARVIS ESP32-S3 ONLINE</b> e <b>JARVIS HEARTBEAT ON/OFF</b>.", "BodyJ"))
story.append(PageBreak())

# Step 2 power
story.append(p("3. Etapa 2 - alimentação", "H1J"))
story.append(p("A power bank pode alimentar a ESP32 depois que a gravação estiver concluída.", "BodyJ"))
story.append(p("PASSO 1", "Step"))
story.append(p("Desconecte o cabo do PC somente depois de confirmar o teste serial.", "BodyJ"))
story.append(p("PASSO 2", "Step"))
story.append(p("Conecte o cabo USB-C na saída USB da power bank e na entrada USB-C da ESP32. A tela da power bank deve indicar consumo.", "BodyJ"))
story.append(image(PHOTOS[3][0], width=10 * cm, max_height=8 * cm))
story.append(p("PASSO 3", "Step"))
story.append(p("A placa deve iniciar sem computador. O LED de alimentação acende e o programa começa automaticamente.", "BodyJ"))
story.append(p("Não use simultaneamente a power bank e uma fonte externa nos mesmos pinos de alimentação.", "Warning"))
story.append(PageBreak())

# Step 3 breadboard
story.append(p("4. Etapa 3 - protoboard e LED", "H1J"))
story.append(p("Este é o primeiro circuito. Ele serve para confirmar que a ESP32 consegue controlar um componente externo.", "BodyJ"))
story.append(p("PASSO 1", "Step"))
story.append(p("Coloque o LED na protoboard. A perna longa é o ânodo (+); a perna curta é o cátodo (-).", "BodyJ"))
story.append(p("PASSO 2", "Step"))
story.append(p("Ligue o ânodo a um GPIO através de um resistor de 220 ohms. Ligue o cátodo ao GND.", "BodyJ"))
story.append(p("PASSO 3", "Step"))
story.append(p("Antes de alimentar, confira: GPIO -> resistor -> LED -> GND. Nunca ligue o LED direto ao GPIO.", "BodyJ"))
story.append(image(PHOTOS[1][0], width=13 * cm, max_height=8 * cm))
story.append(p("O módulo de alimentação da protoboard só será usado depois de confirmar a tensão correta. Comece sempre pelo USB da ESP32.", "SmallJ"))
story.append(PageBreak())

# Sensors sequence
story.append(p("5. Etapa 4 - sequência dos sensores", "H1J"))
rows = [
    [p("Ordem", "H2J"), p("Módulo", "H2J"), p("Função", "H2J"), p("Regra", "H2J")],
    [p("1", "BodyJ"), p("Buzzer", "BodyJ"), p("Resposta sonora", "BodyJ"), p("Testar com resistor/transistor se necessário", "BodyJ")],
    [p("2", "BodyJ"), p("DHT11", "BodyJ"), p("Temperatura e umidade", "BodyJ"), p("Alimentar com 3,3 V", "BodyJ")],
    [p("3", "BodyJ"), p("PIR HC-SR501", "BodyJ"), p("Movimento", "BodyJ"), p("Conferir nível do sinal", "BodyJ")],
    [p("4", "BodyJ"), p("LCD I2C", "BodyJ"), p("Texto e status", "BodyJ"), p("Confirmar endereço I2C", "BodyJ")],
    [p("5", "BodyJ"), p("RC522", "BodyJ"), p("RFID/NFC", "BodyJ"), p("Usar 3,3 V; não 5 V", "BodyJ")],
    [p("6", "BodyJ"), p("PCA9685 + servo", "BodyJ"), p("Movimento mecânico", "BodyJ"), p("Fonte separada para servo", "BodyJ")],
]
t = Table(rows, colWidths=[1.2 * cm, 4.0 * cm, 5.3 * cm, 6.0 * cm], repeatRows=1)
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B6C7D8")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
story.append(t)
story.append(Spacer(1, 0.4 * cm))
story.append(p("Nunca conecte um módulo novo junto com vários outros. Faça um teste, registre o resultado e só então avance.", "Warning"))
story.append(PageBreak())

# Verification checklist
story.append(p("6. Checklist de conclusão", "H1J"))
checks = [
    "A ESP32 liga pelo USB-C.",
    "O monitor serial mostra JARVIS ESP32-S3 ONLINE.",
    "O heartbeat alterna ON/OFF.",
    "A fonte não aquece e não há cheiro de componente queimando.",
    "O LED externo acende com resistor.",
    "Cada sensor foi testado individualmente.",
    "Os fios de GND estão em comum.",
    "Nenhum GPIO recebeu 5 V.",
]
for item in checks:
    story.append(p("[ ] " + item, "BodyJ"))
story.append(Spacer(1, 0.4 * cm))
story.append(p("Comandos de manutenção", "H2J"))
story.append(p("No PowerShell, dentro de C:\\JARVIS:", "BodyJ"))
story.append(p("C:\\JARVIS\\.venv\\Scripts\\python.exe -m mpremote connect COM6 reset", "BodyJ"))
story.append(p("O próximo manual poderá incluir os diagramas de ligação de cada sensor depois que o primeiro circuito de LED for confirmado.", "BodyJ"))

doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=1.6 * cm, leftMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.35 * cm, title="Manual JARVIS ESP32-S3")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
