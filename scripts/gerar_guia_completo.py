from pathlib import Path
from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(r"C:\JARVIS")
OUT = ROOT / "manual" / "Guia_Completo_JARVIS_ESP32.pdf"
ASSETS = ROOT / "manual" / "componentes"
ASSETS.mkdir(parents=True, exist_ok=True)

photo_board = Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\934C9752-84F5-43C8-8E5E-D9AD4B83A3E2\1-Foto-1.jpg")
photo_kit = Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\8FFB5658-81D5-47DF-A18D-4B1B72FE1DB5\2-Foto-2.jpg")
photo_power = Path(r"C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f\EF787F3C-CABB-45EE-A53E-74CE1FDD9C32\2-Foto-2.jpg")

font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 34)
small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)

components = [
    ("ESP32-S3 N16R8", "CONTROLADOR", "esp32"),
    ("USB-C de dados", "GRAVAÇÃO", "usb"),
    ("Protoboard MB-102", "MONTAGEM", "board"),
    ("Cabos Dupont", "LIGAÇÕES", "wires"),
    ("LED + resistor 220R", "SAÍDA", "led"),
    ("Resistores", "VALOR POR CORES", "resistor"),
    ("DHT11/DHT22", "TEMPERATURA", "dht"),
    ("PIR HC-SR501", "MOVIMENTO", "pir"),
    ("LCD 16x2 I2C", "DISPLAY", "lcd"),
    ("RC522 RFID/NFC", "IDENTIFICAÇÃO", "rfid"),
    ("MG90/SG90", "SERVO", "servo"),
    ("PCA9685", "CONTROLE PWM", "pca"),
    ("LM2596", "REGULADOR", "lm"),
    ("Buzzer", "ÁUDIO", "buzzer"),
    ("Power bank 5 V", "ALIMENTAÇÃO", "power"),
]

def card(path, title, subtitle, kind):
    im = PILImage.new("RGB", (700, 420), (8, 20, 38))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 692, 412), radius=24, outline=(33, 212, 253), width=4)
    d.text((32, 28), title, font=font, fill=(33, 212, 253))
    d.text((34, 75), subtitle, font=small_font, fill=(130, 220, 230))
    cx, cy = 350, 245
    if kind == "esp32":
        d.rounded_rectangle((180, 130, 520, 340), 15, fill=(28, 38, 52), outline=(220, 220, 220), width=3); d.rectangle((360, 155, 495, 315), fill=(150, 150, 150)); d.text((260, 220), "ESP32-S3", font=small_font, fill="white")
    elif kind == "usb":
        d.line((150, 240, 550, 240), fill=(210, 210, 210), width=16); d.rounded_rectangle((90, 215, 180, 265), 8, fill=(40, 40, 40)); d.rounded_rectangle((520, 215, 610, 265), 8, fill=(40, 40, 40)); d.text((260, 285), "USB-C", font=font, fill="white")
    elif kind == "board":
        d.rounded_rectangle((170, 125, 530, 340), 12, fill=(245, 245, 245), outline=(30, 30, 30), width=4)
        for x in range(200, 510, 28):
            for y in range(155, 320, 28): d.ellipse((x, y, x+8, y+8), fill=(30, 30, 30))
    elif kind == "wires":
        for i, col in enumerate([(230,50,50),(50,140,255),(240,190,40),(50,200,100),(230,80,200)]): d.arc((150+i*35, 120, 470+i*25, 360), 180, 360, fill=col, width=14)
    elif kind == "led":
        d.ellipse((270, 140, 430, 300), fill=(40, 210, 140), outline="white", width=4); d.line((350, 300, 350, 350), fill="white", width=8); d.rectangle((250, 350, 450, 370), fill=(220, 180, 60)); d.text((280, 205), "LED", font=small_font, fill="white")
    elif kind == "dht":
        d.rounded_rectangle((260, 130, 440, 335), 15, fill=(230,230,220), outline=(20,20,20), width=4); d.rectangle((290, 185, 410, 265), fill=(30,30,30)); d.text((300, 275), "DHT", font=small_font, fill=(20,20,20))
    elif kind == "pir":
        d.rounded_rectangle((225, 140, 475, 325), 25, fill=(40, 70, 110), outline="white", width=3); d.ellipse((280, 160, 420, 300), fill=(230,230,230), outline="white", width=4); d.text((300, 315), "PIR", font=small_font, fill="white")
    elif kind == "lcd":
        d.rounded_rectangle((160, 125, 540, 330), 12, fill=(35, 55, 70), outline="white", width=3); d.rectangle((220, 165, 480, 260), fill=(75, 170, 120)); d.text((270, 190), "JARVIS", font=small_font, fill=(0,30,0))
    elif kind == "rfid":
        d.rounded_rectangle((220, 125, 480, 340), 15, fill=(25, 105, 80), outline="white", width=3); d.ellipse((280, 170, 420, 310), outline=(230, 220, 80), width=7); d.text((290, 255), "RC522", font=small_font, fill="white")
    elif kind == "servo":
        d.rectangle((250, 160, 450, 325), fill=(40, 100, 180), outline="white", width=3); d.line((350, 160, 350, 80), fill="white", width=8); d.line((350, 90, 470, 50), fill="white", width=8); d.text((295, 260), "SERVO", font=small_font, fill="white")
    elif kind == "pca":
        d.rectangle((220, 130, 480, 335), fill=(25, 120, 90), outline="white", width=3); d.text((285, 215), "PCA9685", font=small_font, fill="white")
    elif kind == "lm":
        d.rectangle((220, 150, 480, 315), fill=(30, 120, 105), outline="white", width=3); d.ellipse((380, 185, 430, 235), fill=(60,60,60)); d.text((300, 250), "LM2596", font=small_font, fill="white")
    elif kind == "buzzer":
        d.ellipse((270, 135, 430, 295), fill=(30,30,30), outline="white", width=3); d.text((285, 315), "BUZZER", font=small_font, fill="white")
    elif kind == "power":
        d.rounded_rectangle((260, 100, 440, 350), 20, fill=(35,35,40), outline="white", width=3); d.rectangle((295, 160, 405, 210), fill=(20,20,20)); d.text((300, 180), "5V", font=small_font, fill=(80,180,255))
    elif kind == "resistor":
        d.line((160, 245, 245, 245), fill=(210, 180, 120), width=8); d.line((455, 245, 540, 245), fill=(210, 180, 120), width=8)
        d.rounded_rectangle((245, 185, 455, 305), 20, fill=(232, 205, 145), outline=(80, 60, 30), width=3)
        for x, col in [(285, (180, 30, 30)), (325, (180, 30, 30)), (365, (100, 55, 20)), (420, (210, 190, 140))]: d.rectangle((x, 185, x+18, 305), fill=col)
        d.text((265, 325), "faixas = valor", font=small_font, fill="white")
    im.save(path)

for title, subtitle, kind in components:
    card(ASSETS / f"{kind}.png", title, subtitle, kind)

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="C", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=28, leading=33, alignment=TA_CENTER, textColor=colors.HexColor("#21D4FD")))
styles.add(ParagraphStyle(name="H", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=colors.HexColor("#21D4FD"), spaceAfter=10))
styles.add(ParagraphStyle(name="B", parent=styles["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15, textColor=colors.HexColor("#10263B"), spaceAfter=7))
styles.add(ParagraphStyle(name="S", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#456176")))
styles.add(ParagraphStyle(name="W", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=colors.HexColor("#B32121"), backColor=colors.HexColor("#FFF0F0"), borderColor=colors.HexColor("#FF6B6B"), borderWidth=0.5, borderPadding=6, spaceAfter=8))
def P(x, s="B"): return Paragraph(x, styles[s])
def I(path, w=7.4*cm, h=5.0*cm):
    im = Image(str(path)); ratio = min(w/im.imageWidth, h/im.imageHeight); im.drawWidth=im.imageWidth*ratio; im.drawHeight=im.imageHeight*ratio; return im
def footer(c, d):
    c.saveState(); c.setFont("Helvetica",8); c.setFillColor(colors.HexColor("#55718A")); c.drawString(1.5*cm, .8*cm, "JARVIS - Guia completo do protótipo"); c.drawRightString(19.5*cm,.8*cm,f"Página {d.page}"); c.restoreState()

story=[]
story += [Spacer(1,2*cm), P("J.A.R.V.I.S.","C"), P("Guia completo do protótipo físico", "S"), Spacer(1,.5*cm), I(photo_board, 12*cm,8*cm), Spacer(1,.5*cm), P("Da ESP32 ligada até o sistema integrado com sensores, atuadores e o JARVIS no PC.","S"), PageBreak()]

story += [P("1. Visão geral do sistema","H"), P("O PC será o cérebro: voz, IA, interface e decisões. A ESP32 será o corpo: sensores, LEDs, buzzer, servo e comunicação Wi-Fi. Essa separação facilita manutenção e evita sobrecarregar a placa.","B"), P("Fluxo: Microfone -> PC/JARVIS -> intenção segura -> Wi-Fi/USB -> ESP32 -> sensor ou atuador -> resposta.","B"), P("Atenção: o protótipo deve ser montado sem energia durante toda a preparação dos fios.","W")]
story += [P("2. Inventário ilustrado","H")]
grid=[]
for i,(title,sub,kind) in enumerate(components):
    cell=[I(ASSETS/f"{kind}.png", 7.2*cm, 4.2*cm), P(title,"S")]
    grid.append(cell)
rows=[grid[i:i+2] for i in range(0,len(grid),2)]
t=Table(rows,colWidths=[8.4*cm,8.4*cm]); t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#B8C9D8")),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)])); story.append(t); story.append(PageBreak())

story += [P("3. Como identificar resistores e fios","H"), P("Não escolha o resistor pela grossura. O valor é indicado pelas faixas coloridas. O tamanho físico geralmente indica potência, não resistência.","B"), I(ASSETS/"resistor.png",8*cm,4.8*cm)]
res_rows = [[P("Valor", "B"), P("Faixas mais comuns (4 bandas)", "B"), P("Uso neste projeto", "B")], [P("220 ohms", "B"), P("vermelho - vermelho - marrom - dourado", "B"), P("LED", "B")], [P("330 ohms", "B"), P("laranja - laranja - marrom - dourado", "B"), P("LED", "B")], [P("1 kohm", "B"), P("marrom - preto - vermelho - dourado", "B"), P("sinal/proteção", "B")], [P("10 kohms", "B"), P("marrom - preto - laranja - dourado", "B"), P("pull-up do DHT11 ou entrada", "B")]]
rt=Table(res_rows,colWidths=[3*cm,8*cm,4.8*cm]); rt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#071426")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#B8C9D8")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#EAF2FA")]),("VALIGN",(0,0),(-1,-1),"TOP")]))
story += [rt, Spacer(1,.25*cm), P("Cabos: macho-macho liga dois pontos da protoboard; macho-fêmea liga protoboard a módulo; fêmea-fêmea liga dois pinos machos. Para sinais, a espessura comum do Dupont serve. Para servo e alimentação, use fios mais grossos e fonte separada.","B"), P("Nunca use um resistor desconhecido no lugar do 220 ohms do LED. Se não conseguir ler as faixas, envie uma foto aproximada antes de energizar.","W"), PageBreak()]

story += [P("4. Fase A - colocar a ESP32 em funcionamento","H"), P("1) Conecte o cabo USB-C de dados ao PC. 2) Confirme a porta COM6. 3) Reinicie o firmware. 4) Abra o monitor serial em 115200 baud.","B"), P("Comandos no PowerShell:","B"), P(r"C:\JARVIS\.venv\Scripts\python.exe -m mpremote connect COM6 reset", "B"), P(r"C:\JARVIS\.venv\Scripts\python.exe -m mpremote connect COM6 repl", "B"), P("Resultado esperado: JARVIS ESP32-S3 ONLINE e JARVIS HEARTBEAT ON/OFF.","B"), I(photo_board,12*cm,8*cm), P("A placa está usando MicroPython com PSRAM Octal e inicia main.py automaticamente.","S"), PageBreak()]

story += [P("5. Fase B - alimentação segura","H"), P("Para testes de bancada, use o USB do PC. Depois, a power bank pode alimentar a ESP32 pelo USB. O LM2596 só entra quando houver necessidade real de regular uma fonte; ajuste a saída com multímetro antes de conectar a placa.","B"), I(photo_power,9*cm,7*cm), P("Nunca conecte duas fontes de 5 V em paralelo. O ESP32 usa GPIO de 3,3 V.","W"), P("Checklist: polaridade correta; GND comum; nenhum fio solto; nada aquecendo.","B"), PageBreak()]

story += [P("6. Fase C - primeiro circuito: LED","H"), P("Monte apenas um LED com resistor de 220 ohms: GPIO escolhido -> resistor -> ânodo do LED; cátodo -> GND. Ligue a energia somente depois de revisar o caminho.","B"), I(ASSETS/"led.png",10*cm,6*cm), P("Teste aprovado quando o LED acende e apaga sem aquecimento ou reinicialização da placa.","B"), PageBreak()]

story += [P("7. Fase D - sensores, um por vez","H"), P("DHT11: VCC 3,3 V, GND, DATA com pull-up. PIR: VCC, GND e OUT em um GPIO. LCD: VCC, GND, SDA e SCL; confirme o endereço I2C. RC522: use somente 3,3 V e SPI. Buzzer: GPIO e GND, respeitando a corrente do módulo.","B"), P("Ordem recomendada: buzzer -> DHT11 -> PIR -> LCD -> RC522. Tire uma foto e registre o resultado de cada etapa.","B"), P("O servo MG90/SG90 não deve ser alimentado diretamente pelo GPIO. Use alimentação própria e GND comum; o PCA9685 controla o sinal.","W"), PageBreak()]

story += [P("8. Fase E - servo e PCA9685","H"), P("Conecte VCC e GND do PCA9685, depois SDA/SCL à ESP32. Alimente o servo pela fonte adequada do módulo e conecte o fio de sinal ao canal 0. Teste primeiro 0 graus, depois 90 e 180 graus.","B"), I(ASSETS/"pca.png",7*cm,4*cm), I(ASSETS/"servo.png",7*cm,4*cm), P("Se o servo tremer ou reiniciar a ESP32, interrompa: a fonte está insuficiente ou o GND não está comum.","W"), PageBreak()]

story += [P("9. Fase F - integrar ao JARVIS no PC","H"), P("Depois dos testes locais, o PC passa a enviar comandos autenticados para a ESP32 por Wi-Fi local. O protocolo inicial deve ter: /health, /telemetry, /gpio e /actuator, com token local e lista explícita de pinos permitidos.","B"), P("O wake word, STT, TTS e IA ficam no PC. A ESP32 não recebe shell, não executa código arbitrário e não aceita comandos fora da lista.","B"), P("Teste final: pedir ao JARVIS a temperatura, detectar movimento, acender LED, tocar buzzer e mover servo. Cada ação deve gerar log.","B"), PageBreak()]

story += [P("10. Quando o protótipo estará funcional?","H")]
for x in ["ESP32 inicializa sem erro", "LED e buzzer respondem", "DHT11 publica temperatura/umidade", "PIR publica movimento", "LCD mostra estado", "RC522 identifica cartão", "Servo obedece ângulo", "PC/JARVIS lê telemetria", "Comandos de voz acionam somente ações autorizadas", "Logs e recuperação de erro funcionam"]: story.append(P("[ ] "+x,"B"))
story += [Spacer(1,.3*cm), P("Manual complementar: C:\\JARVIS\\PROJECT_CONTEXT.md e PROJECT_STATUS.md. Não avance para a etapa seguinte sem validar a anterior.","B")]

doc=SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.5*cm,rightMargin=1.5*cm,topMargin=1.2*cm,bottomMargin=1.3*cm,title="Guia Completo JARVIS ESP32")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
