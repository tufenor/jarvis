from pathlib import Path
from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT=Path(r"C:\JARVIS"); OUT=ROOT/"manual"/"Guia_Iniciante_JARVIS.pdf"; AS=ROOT/"manual"/"iniciante"; AS.mkdir(parents=True,exist_ok=True)
F=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",32); S=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",23)

def new(name):
    im=PILImage.new("RGB",(1000,600),(247,250,253)); d=ImageDraw.Draw(im); d.text((30,20),name,font=F,fill=(7,20,38)); return im,d
def save(im,name): im.save(AS/name)

# Protoboard: center trench and connected rows
im,d=new("Como funciona a protoboard")
d.rounded_rectangle((80,130,920,500),18,fill=(240,240,235),outline=(40,40,40),width=4); d.rectangle((475,130,525,500),fill=(210,215,220))
for x in list(range(120,450,45))+list(range(570,900,45)):
    for y in range(180,460,45): d.ellipse((x,y,x+10,y+10),fill=(35,35,35))
d.text((150,95),"cada grupo de 5 furos é conectado",font=S,fill=(0,100,140)); d.text((350,520),"o vão central separa os dois lados",font=S,fill=(140,40,40)); save(im,"protoboard.png")

# LED wiring
im,d=new("Primeiro circuito: LED + resistor")
d.line((100,310,290,310),fill=(60,80,220),width=10); d.text((105,330),"GPIO",font=S,fill=(20,40,120))
d.rounded_rectangle((290,275,510,345),15,fill=(230,205,150),outline=(80,60,30),width=3); d.rectangle((335,275,355,345),fill=(190,30,30)); d.rectangle((380,275,400,345),fill=(190,30,30)); d.rectangle((425,275,445,345),fill=(100,55,20)); d.text((330,365),"220 ohms",font=S,fill=(80,60,30))
d.line((510,310,635,310),fill=(40,40,40),width=8); d.ellipse((635,250,755,370),fill=(50,210,130),outline=(20,90,60),width=4); d.line((695,370,695,470),fill=(40,40,40),width=8); d.line((695,470,880,470),fill=(40,40,40),width=8); d.text((780,430),"GND",font=S,fill=(40,40,40)); d.text((620,190),"perna longa = +",font=S,fill=(0,100,80)); d.text((610,395),"perna curta = -",font=S,fill=(120,40,40)); save(im,"led_ligacao.png")

# Power diagram
im,d=new("Alimentação com power bank")
d.rounded_rectangle((80,180,330,440),25,fill=(45,45,50),outline=(20,20,20),width=4); d.text((140,270),"POWER",font=F,fill=(100,190,255)); d.text((150,315),"BANK",font=F,fill=(100,190,255)); d.line((330,310,620,310),fill=(30,30,30),width=12); d.rounded_rectangle((600,260,690,360),18,fill=(30,30,30),outline=(0,100,170),width=4); d.line((690,310,920,310),fill=(30,30,30),width=12); d.rounded_rectangle((820,190,920,430),18,fill=(15,90,120),outline=(20,40,60),width=4); d.text((830,280),"ESP32",font=S,fill="white"); d.text((285,470),"USB-C",font=S,fill=(30,30,30)); d.text((700,470),"não inverter a conexão",font=S,fill=(150,40,40)); save(im,"power_ligacao.png")

# Sensor legend
im,d=new("Como ligar um sensor simples")
for i,(name,col) in enumerate([("VCC",(220,40,40)),("GND",(30,30,30)),("SINAL",(40,100,220))]):
    y=170+i*115; d.line((130,y,500,y),fill=col,width=14); d.text((170,y+20),name,font=F,fill=col); d.line((500,y,760,y),fill=col,width=14); d.text((790,y+20),"ESP32",font=S,fill=(20,40,70))
d.text((130,500),"sempre confira VCC, GND e SINAL no rótulo do módulo",font=S,fill=(130,40,40)); save(im,"sensor_pinos.png")

st=getSampleStyleSheet(); st.add(ParagraphStyle(name="C",parent=st["Title"],fontName="Helvetica-Bold",fontSize=27,leading=32,alignment=TA_CENTER,textColor=colors.HexColor("#21D4FD"))); st.add(ParagraphStyle(name="H",parent=st["Heading1"],fontName="Helvetica-Bold",fontSize=19,leading=23,textColor=colors.HexColor("#21D4FD"))); st.add(ParagraphStyle(name="B",parent=st["BodyText"],fontName="Helvetica",fontSize=11,leading=16,textColor=colors.HexColor("#10263B"),spaceAfter=8)); st.add(ParagraphStyle(name="S",parent=st["BodyText"],fontName="Helvetica",fontSize=8.5,leading=11,alignment=TA_CENTER,textColor=colors.HexColor("#456176"))); st.add(ParagraphStyle(name="W",parent=st["BodyText"],fontName="Helvetica-Bold",fontSize=10,leading=14,textColor=colors.HexColor("#B32121"),backColor=colors.HexColor("#FFF0F0"),borderColor=colors.HexColor("#FF6B6B"),borderWidth=.5,borderPadding=6,spaceAfter=8))
def P(x,s="B"): return Paragraph(x,st[s])
def I(path,w=15*cm,h=8*cm): im=Image(str(path)); r=min(w/im.imageWidth,h/im.imageHeight); im.drawWidth=im.imageWidth*r; im.drawHeight=im.imageHeight*r; return im
def foot(c,d): c.saveState(); c.setFont("Helvetica",8); c.setFillColor(colors.HexColor("#55718A")); c.drawString(1.5*cm,.8*cm,"JARVIS - Guia para iniciantes"); c.drawRightString(19.5*cm,.8*cm,f"Página {d.page}"); c.restoreState()

story=[Spacer(1,1.5*cm),P("J.A.R.V.I.S.","C"),P("Guia visual para quem nunca montou eletrônica","S"),Spacer(1,.5*cm),I(AS/"power_ligacao.png",14*cm,8*cm),Spacer(1,.4*cm),P("Leia na ordem. Não pule etapas e não ligue a energia enquanto estiver montando os fios.","W"),PageBreak()]
story += [P("1. O que é cada objeto?","H"),P("ESP32: computador pequeno que executa o firmware. Protoboard: base com furos conectados. Dupont: fios de ligação. Resistor: limita corrente. LED: luz. DHT: temperatura/umidade. PIR: movimento. LCD: texto. RC522: cartão RFID. Servo: movimento. PCA9685: controlador de servos. Buzzer: som. Power bank: fonte de energia.","B"),P("Consulte o guia completo para ver uma ilustração de cada peça. A imagem de cada objeto é uma representação didática; o formato da sua peça pode mudar.","B"),I(AS/"sensor_pinos.png",12*cm,6*cm),PageBreak()]
story += [P("2. Como ler a protoboard","H"),I(AS/"protoboard.png",15*cm,8*cm),P("Furos na mesma coluna de cinco ficam conectados. O vão do meio separa os lados. Coloque componentes atravessando o vão quando as pernas não puderem ficar no mesmo grupo.","B"),P("Regra de iniciante: não confie somente na aparência; siga a ilustração e confira com um multímetro quando possível.","W"),PageBreak()]
story += [P("3. Primeiro teste: LED","H"),I(AS/"led_ligacao.png",15*cm,8*cm),P("Passo 1: coloque o resistor de 220 ohms. Passo 2: ligue o resistor ao GPIO. Passo 3: ligue a perna longa do LED ao resistor. Passo 4: ligue a perna curta ao GND. Passo 5: só agora ligue o USB.","B"),P("Se o LED não acender, desligue e revise a polaridade. Nunca ligue o LED sem resistor.","W"),PageBreak()]
story += [P("4. Como escolher o resistor","H"),P("O resistor correto não é escolhido pela espessura. Leia as faixas: 220 ohms = vermelho-vermelho-marrom; 330 ohms = laranja-laranja-marrom; 1 kohm = marrom-preto-vermelho; 10 kohms = marrom-preto-laranja. A faixa dourada normalmente indica tolerância.","B"),P("Para o primeiro LED, use 220 ohms ou 330 ohms. Se não conseguir ler as cores, não arrisque: tire uma foto aproximada.","W"),PageBreak()]
story += [P("5. Power bank e USB-C","H"),I(AS/"power_ligacao.png",15*cm,8*cm),P("Use o cabo USB-C de dados no PC para programar. Depois use a power bank para funcionamento portátil. O cabo deve encaixar sem força. Se a placa não aparecer no PC, o cabo pode ser somente de carga.","B"),P("Não use duas fontes ao mesmo tempo. Não aplique 5 V diretamente em GPIO.","W"),PageBreak()]
story += [P("6. Sensores: sempre procure VCC, GND e SINAL","H"),I(AS/"sensor_pinos.png",15*cm,8*cm),P("VCC é alimentação, GND é negativo e SINAL vai para um GPIO ou barramento I2C/SPI. Leia a etiqueta do módulo antes de ligar. O RC522 e os GPIO da ESP32 devem receber 3,3 V.","B"),PageBreak()]
story += [P("7. Ordem completa de montagem","H")]
for n,x in enumerate(["ESP32 e firmware no PC", "LED com resistor", "Buzzer", "DHT11", "PIR", "LCD I2C", "RC522", "PCA9685 e servo", "Wi-Fi entre ESP32 e PC", "Comandos de voz do JARVIS"]): story.append(P(f"{n+1}. {x}","B"))
story += [P("Em cada etapa: desligue -> monte -> fotografe -> revise VCC/GND/SINAL -> ligue -> teste -> registre o resultado.","W"),PageBreak()]
story += [P("8. Quando pedir ajuda","H"),P("Pare imediatamente se houver cheiro, fumaça, aquecimento forte, reinicializações, cabo ou módulo invertido. Envie uma foto aproximada do circuito e diga qual era a fonte de alimentação.","B"),P("A montagem só estará concluída quando cada item funcionar sozinho e depois em conjunto com o JARVIS no PC.","B")]

doc=SimpleDocTemplate(str(OUT),pagesize=A4,leftMargin=1.5*cm,rightMargin=1.5*cm,topMargin=1.2*cm,bottomMargin=1.3*cm,title="Guia Iniciante JARVIS")
doc.build(story,onFirstPage=foot,onLaterPages=foot); print(OUT)
