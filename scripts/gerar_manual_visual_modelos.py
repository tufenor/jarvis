"""Manual ilustrado JARVIS: geometria vetorial, fotos do usuario e fontes creditadas.

Gera somente documentos locais; nao acessa a ESP32 nem altera seu firmware.
"""
from pathlib import Path
from urllib.request import Request, urlopen
import math
import json
from html import escape

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'pdf' / 'Manual_Visual_JARVIS_Modelos.pdf'
ASSETS = ROOT / 'manual' / 'fontes_ifixit'
ATTACH = Path(r'C:\Users\tufen\.codex\codex-remote-attachments\01a10d09-1ff0-78d0-b81f-f26253df957f')
W, H = A4
NAVY = HexColor('#162C40')
TEAL = HexColor('#087C83')
ORANGE = HexColor('#CA5B1A')
RED = HexColor('#B62F36')
GRAY = HexColor('#536674')
PAPER = HexColor('#F4F7F8')
GREEN = HexColor('#267646')
WIRE = {'gnd': '#263442', 'power': '#BF3440', 'rst': '#8155A4',
        'miso': '#2877C0', 'mosi': '#D45E1C', 'sck': '#9B7800', 'ss': '#087C83'}
LEFT = ['3V3', '3V3', 'RST', '4', '5', '6', '7', '15', '16', '17', '18', '8',
        '3', '46', '9', '10', '11', '12', '13', '14', '5V', 'GND']
RIGHT = ['GND', 'TX', 'RX', '1', '2', '42', '41', '40', '39', '38', '37', '36',
         '35', '0', '45', '48', '47', '21', '20', '19', 'GND', 'GND']
RFID = [('GND', 'GND', 'gnd'), ('3.3V', '3V3', 'power'), ('RST', '9', 'rst'),
        ('SDA', '10', 'ss'), ('SCK', '12', 'sck'), ('MOSI', '11', 'mosi'), ('MISO', '13', 'miso')]
RC_ORDER = ['3.3V', 'RST', 'GND', 'IRQ', 'MISO', 'MOSI', 'SCK', 'SDA']
PHOTOS = {
    'esp': ATTACH / r'934C9752-84F5-43C8-8E5E-D9AD4B83A3E2\1-Foto-1.jpg',
    'rfid': ATTACH / r'9FE413C2-9B40-4687-A789-68FB7E1A2F23\2-Foto-2.jpg',
    'dht': ATTACH / r'6FD462F7-D5F0-42C0-9E18-C8D6FEB29EC4\1-Foto-1.jpg',
    'pir': ATTACH / r'70B4B81D-A266-4B2E-BEDD-C4A69C516927\1-Foto-1.jpg',
    'meter': ATTACH / r'06461760-82E6-466B-84DB-D829F1566170\1-Foto-1.jpg',
    'power': ATTACH / r'EF787F3C-CABB-45EE-A53E-74CE1FDD9C32\3-Foto-3.jpg',
}
SOURCES = [
    ('S1', 'iFixit - How To Use A Multimeter, Jeff Suovanen e colaboradores',
     'https://www.ifixit.com/Guide/How+To+Use+A+Multimeter/25632'),
    ('S2', 'iFixit - How To Solder and Desolder Connections, Arthur Shi e colaboradores',
     'https://www.ifixit.com/Guide/How+To+Solder+and+Desolder+Connections/750'),
    ('S3', 'iFixit - licenca das fotos e dos guias', 'https://www.ifixit.com/Info/Licensing'),
    ('S4', 'Espressif - ESP32-S3-DevKitC-1: pinos e memoria Octal',
     'https://docs.espressif.com/projects/esp-idf/en/v5.1/esp32s3/hw-reference/esp32s3/user-guide-devkitc-1-v1.0.html'),
    ('S5', 'NXP - datasheet MFRC522, tensao e VersionReg', 'https://www.nxp.com/docs/en/data-sheet/MFRC522.pdf'),
    ('S6', 'DHT11 - datasheet do sensor, hospedado pela DFRobot',
     'https://dfimg.dfrobot.com/enshop/image/data/KIT0003/DHT11%20datasheet.pdf'),
    ('S7', 'HC-SR501 - folha tecnica e pinagem, MPJA', 'https://www.mpja.com/download/31227sc.pdf'),
    ('S8', 'Adafruit - PCA9685, diferenca entre VCC e V+',
     'https://learn.adafruit.com/16-channel-pwm-servo-driver/pinouts'),
    ('S9', 'MicroPython - execucao temporaria e reset com mpremote',
     'https://docs.micropython.org/en/latest/reference/mpremote.html'),
    ('S10', 'Adafruit - soldagem de barras de pinos', 'https://learn.adafruit.com/how-to-solder-headers'),
]
WEB_IMAGES = [
    ('multimetro_ifixit_continuidade.jpg', 'https://guide-images.cdn.ifixit.com/igi/PCEYXVAECcQuBLeR.standard', 'S1', 'Passo 4'),
    ('solda_ifixit.jpg', 'https://guide-images.cdn.ifixit.com/igi/b1IAYvZaoe2UtLee.standard', 'S2', 'Passo 2'),
]


def acquire_assets():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, url, _, _ in WEB_IMAGES:
        dest = ASSETS / name
        if not dest.exists():
            req = Request(url, headers={'User-Agent': 'JARVIS-Manual-Educacional/1.0'})
            with urlopen(req, timeout=25) as response:
                data = response.read()
            dest.write_bytes(data)
        ImageReader(str(dest)).getSize()


class Manual:
    def __init__(self):
        OUT.parent.mkdir(parents=True, exist_ok=True)
        pdfmetrics.registerFont(TTFont('Arial', r'C:\Windows\Fonts\arial.ttf'))
        pdfmetrics.registerFont(TTFont('ArialB', r'C:\Windows\Fonts\arialbd.ttf'))
        self.c = canvas.Canvas(str(OUT), pagesize=A4)
        self.c.setTitle('JARVIS - Manual visual por modelos e montagem')
        self.c.setAuthor('Projeto JARVIS - guia independente; fontes nas paginas finais')
        self.n = 0
        self.y = 0
        self.contents = []

    def page(self, tag, title, subtitle='', sources='Projeto JARVIS / fotos do usuario'):
        if self.n:
            self.c.showPage()
        self.n += 1
        self.c.setFillColor(white)
        self.c.rect(0, 0, W, H, stroke=0, fill=1)
        self.c.setFillColor(NAVY)
        self.c.rect(0, H - 34, W, 34, stroke=0, fill=1)
        self.text(38, H - 22, 'JARVIS  /  MANUAL VISUAL DE MONTAGEM', 9, white, True)
        self.text(38, H - 61, tag.upper(), 9, TEAL, True)
        self.y = H - 95
        self.para(title, size=24, leading=28, bold=True, gap=8)
        if subtitle:
            self.para(subtitle, size=10.5, color=GRAY, leading=14, gap=12)
        self.c.setStrokeColor(HexColor('#CCD7DF'))
        self.c.line(38, 39, W - 38, 39)
        self.text(38, 25, 'Guia independente | 18/10/2026 | ' + sources, 6.7, GRAY)
        self.c.setFont('ArialB', 8)
        self.c.drawRightString(W - 38, 25, f'{self.n:02d}')
        key = f'page{self.n}'
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(title, key, level=0)
        self.contents.append({'pagina': self.n, 'titulo': title})

    def text(self, x, y, s, size=10, color=NAVY, bold=False):
        self.c.setFont('ArialB' if bold else 'Arial', size)
        self.c.setFillColor(color)
        self.c.drawString(x, y, s)

    def para(self, value, size=11.2, leading=16, color=NAVY, bold=False, gap=9, x=38, width=None):
        style = ParagraphStyle('p', fontName='ArialB' if bold else 'Arial', fontSize=size,
                               leading=leading, textColor=color)
        p = Paragraph(value, style)
        aw, ah = p.wrap(width or W - x - 38, H)
        if self.y - ah < 49:
            raise RuntimeError(f'Conteudo excede pagina {self.n}: {value[:65]}')
        p.drawOn(self.c, x, self.y - ah)
        self.y -= ah + gap

    def note(self, value, kind='info'):
        color = RED if kind == 'stop' else TEAL
        p = Paragraph(value, ParagraphStyle('note', fontName='ArialB', fontSize=10.3, leading=14, textColor=color))
        _, ah = p.wrap(W - 102, H)
        bh = ah + 22
        if self.y - bh < 49:
            raise RuntimeError(f'Nota excede pagina {self.n}')
        self.c.setFillColor(HexColor('#FFF1EC') if kind == 'stop' else HexColor('#EAF5F4'))
        self.c.roundRect(38, self.y - bh, W - 76, bh, 8, stroke=0, fill=1)
        p.drawOn(self.c, 51, self.y - ah - 11)
        self.y -= bh + 12

    def steps(self, items):
        for i, item in enumerate(items, 1):
            self.para(f'<b>{i:02d}.</b> {item}')

    def picture(self, path, x, y, width, height):
        image = ImageReader(str(path))
        iw, ih = image.getSize()
        scale = min(width / iw, height / ih)
        dw, dh = iw * scale, ih * scale
        self.c.drawImage(image, x + (width - dw) / 2, y + (height - dh) / 2, dw, dh, mask='auto')

    def panel(self, draw, height=300):
        base = self.y - height
        if base < 49:
            raise RuntimeError(f'Desenho excede pagina {self.n}')
        self.c.saveState()
        self.c.translate(38, base)
        draw(self.c, W - 76, height)
        self.c.restoreState()
        self.y = base - 13

    def table(self, rows, widths=None, font=10):
        widths = widths or [0.3, 0.3, 0.4]
        available = W - 76
        for rowno, row in enumerate(rows):
            parts = []
            for i, item in enumerate(row):
                style = ParagraphStyle('cell', fontName='ArialB' if rowno == 0 else 'Arial', fontSize=font,
                                       leading=font + 4, textColor=white if rowno == 0 else NAVY)
                p = Paragraph(str(item), style)
                _, ph = p.wrap(available * widths[i] - 14, H)
                parts.append((p, ph))
            rh = max(ph for _, ph in parts) + 14
            if self.y - rh < 49:
                raise RuntimeError(f'Tabela excede pagina {self.n}')
            self.c.setFillColor(NAVY if rowno == 0 else (PAPER if rowno % 2 else white))
            self.c.rect(38, self.y - rh, available, rh, stroke=0, fill=1)
            xx = 38
            for i, (p, ph) in enumerate(parts):
                p.drawOn(self.c, xx + 7, self.y - 7 - ph)
                xx += available * widths[i]
            self.y -= rh
        self.y -= 12


def label(c, x, y, s, size=9, color=NAVY, bold=False):
    c.setFont('ArialB' if bold else 'Arial', size)
    c.setFillColor(color)
    c.drawString(x, y, s)


def number(c, x, y, n, color=TEAL):
    c.setFillColor(color)
    c.circle(x, y, 10, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont('ArialB', 9)
    c.drawCentredString(x, y - 3, str(n))


def board(c, x=36, y=22, width=166, height=365, active=None):
    c.setFillColor(NAVY)
    c.roundRect(x, y, width, height, 8, stroke=0, fill=1)
    c.setFillColor(HexColor('#B9C4C7'))
    c.roundRect(x + 34, y + height - 138, width - 68, 90, 4, stroke=0, fill=1)
    label(c, x + 40, y + height - 83, 'ESP32-S3', 9, NAVY, True)
    label(c, x + 44, y + height - 99, 'N16R8', 9, NAVY)
    label(c, x + 45, y + height - 27, 'ANTENA', 9, white)
    label(c, x + 40, y + 108, 'RST     BOOT', 7, white)
    c.setFillColor(HexColor('#B9C4C7'))
    for usb_x in [x + 33, x + width - 62]:
        c.roundRect(usb_x, y - 5, 29, 27, 3, stroke=0, fill=1)
    label(c, x + 41, y + 28, 'USBs PARA BAIXO', 7, white)
    pins = {}
    start = y + height - 47
    step = (height - 82) / 21
    for side, values in [('left', LEFT), ('right', RIGHT)]:
        px = x - 3 if side == 'left' else x + width + 3
        for i, value in enumerate(values):
            py = start - i * step
            if side == 'left' and value not in pins:
                pins[value] = (px, py)
            fill = TEAL if value in (active or []) else HexColor('#7E929D')
            if value in ['19', '20', '35', '36', '37']:
                fill = HexColor('#C59782')
            c.setFillColor(fill)
            c.circle(px, py, 3.2, stroke=0, fill=1)
            label(c, x + 9 if side == 'left' else x + width - 30, py - 2.7,
                  value, 7.5, white, value in (active or []))
            if value in (active or []):
                c.setStrokeColor(TEAL)
                c.setLineWidth(1.8)
                c.circle(px, py, 6, stroke=1, fill=0)
    return pins


def rc522(c, x=345, y=180, width=155, height=210):
    c.setFillColor(HexColor('#25333A'))
    c.roundRect(x, y, width, height, 7, stroke=0, fill=1)
    c.setStrokeColor(HexColor('#B2C3C8'))
    for k in range(4):
        c.roundRect(x + 65 + k * 3, y + 20 + k * 3, 69 - k * 6, 160 - k * 6, 8, stroke=1, fill=0)
    label(c, x + 76, y + 93, 'RC522', 9, white, True)
    label(c, x + 78, y + 78, 'V2.0', 8, white)
    pins = {}
    for i, value in enumerate(RC_ORDER):
        py = y + height - 26 - i * 22
        c.setFillColor(HexColor('#E1C64B'))
        c.circle(x - 3, py, 3.5, stroke=0, fill=1)
        label(c, x + 10, py - 3, value, 8.5, white, True)
        pins[value] = (x - 3, py)
    return pins


def rfid_connections(c, ww, hh, count=7, highlighted=None):
    pins = board(c, x=43, y=33, width=164, height=hh - 49, active=[e[1] for e in RFID[:count]])
    rp = rc522(c, x=347, y=hh - 224, width=153, height=210)
    for i, (src, dst, key) in enumerate(RFID[:count]):
        px, py = pins[dst]
        qx, qy = rp[src]
        path = c.beginPath()
        path.moveTo(px, py)
        lane = 10 + i * 3
        bottom = 3 + i * 4
        path.lineTo(lane, py)
        path.lineTo(lane, bottom)
        path.lineTo(250 + i * 9, bottom)
        path.lineTo(250 + i * 9, qy)
        path.lineTo(qx, qy)
        c.setStrokeColor(HexColor(WIRE[key]) if highlighted in (None, i) else HexColor('#C4CDD2'))
        c.setLineWidth(2.8 if highlighted in (None, i) else 1.1)
        c.drawPath(path)
        if highlighted in (None, i):
            number(c, qx - 18, qy, i + 1, HexColor(WIRE[key]))
    label(c, 345, hh - 244, 'IRQ FICA SEM FIO', 9, RED, True)


def icon(c, kind, x, y, w=105, h=70):
    c.saveState()
    c.translate(x, y)
    c.scale(w / 120, h / 80)
    c.setLineWidth(2)
    if kind in ['esp', 'rfid', 'pca', 'lm', 'lcd', 'dht']:
        base = '#172F43' if kind in ['esp', 'rfid'] else '#23766A'
        if kind == 'dht':
            base = '#239CC2'
        c.setFillColor(HexColor(base))
        c.roundRect(10, 10, 100, 60, 6, fill=1, stroke=0)
        if kind == 'esp':
            c.setFillColor(HexColor('#BAC7CC'))
            c.rect(43, 20, 50, 37, fill=1, stroke=0)
            for xx in range(18, 105, 10):
                c.setFillColor(HexColor('#D7BD55'))
                c.rect(xx, 6, 4, 8, fill=1, stroke=0)
        elif kind == 'rfid':
            c.setStrokeColor(white)
            for k in range(4):
                c.roundRect(17 + k * 4, 16 + k * 4, 86 - 8 * k, 48 - 8 * k, 4, stroke=1, fill=0)
        elif kind == 'dht':
            for a in range(4):
                for b in range(3):
                    c.setFillColor(HexColor('#11566D'))
                    c.rect(23 + a * 20, 22 + b * 14, 9, 6, stroke=0, fill=1)
        elif kind == 'lcd':
            c.setFillColor(HexColor('#8BC9BE'))
            c.rect(23, 22, 74, 35, stroke=0, fill=1)
            label(c, 28, 35, 'JARVIS  16x2', 9, NAVY, True)
        elif kind == 'lm':
            c.setFillColor(HexColor('#2B3A42'))
            c.circle(73, 41, 20, stroke=0, fill=1)
            c.setFillColor(HexColor('#3480C3'))
            c.rect(18, 23, 17, 17, fill=1, stroke=0)
        else:
            c.setFillColor(HexColor('#202D34'))
            c.rect(45, 27, 30, 25, fill=1, stroke=0)
            for xx in range(17, 109, 6):
                c.setFillColor(HexColor('#E0C464'))
                c.rect(xx, 13, 3, 9, fill=1, stroke=0)
    elif kind == 'board':
        c.setFillColor(HexColor('#E1E7EA'))
        c.roundRect(5, 8, 110, 64, 4, fill=1, stroke=0)
        for xx in range(16, 109, 9):
            for yy in [20, 28, 36, 50, 58]:
                c.setFillColor(GRAY)
                c.circle(xx, yy, 1.3, fill=1, stroke=0)
    elif kind == 'led':
        c.setStrokeColor(GRAY)
        c.line(48, 36, 48, 1)
        c.line(70, 36, 70, 10)
        c.setFillColor(HexColor('#45B66B'))
        c.roundRect(38, 28, 42, 42, 16, fill=1, stroke=0)
    elif kind == 'res':
        c.setStrokeColor(GRAY)
        c.line(0, 40, 120, 40)
        c.setFillColor(HexColor('#E4CA94'))
        c.roundRect(27, 25, 66, 30, 9, fill=1, stroke=0)
        for xx, co in [(39, RED), (49, RED), (59, HexColor('#805129')), (79, HexColor('#B79831'))]:
            c.setFillColor(co)
            c.rect(xx, 25, 5, 30, fill=1, stroke=0)
    elif kind == 'pir':
        c.setFillColor(HexColor('#337366'))
        c.rect(15, 10, 90, 43, stroke=0, fill=1)
        c.setFillColor(HexColor('#EDF0F0'))
        c.circle(60, 47, 30, stroke=0, fill=1)
    elif kind == 'servo':
        c.setFillColor(HexColor('#276BA3'))
        c.rect(28, 9, 65, 46, stroke=0, fill=1)
        c.setStrokeColor(GRAY)
        c.setLineWidth(7)
        c.line(61, 56, 61, 73)
        c.line(28, 73, 99, 73)
    elif kind == 'buzzer':
        c.setFillColor(HexColor('#273640'))
        c.circle(60, 43, 30, stroke=0, fill=1)
        label(c, 54, 41, '+', 18, white, True)
    elif kind == 'meter':
        c.setFillColor(HexColor('#E17822'))
        c.roundRect(32, 1, 56, 78, 7, stroke=0, fill=1)
        c.setFillColor(HexColor('#C2CCB8'))
        c.rect(38, 50, 44, 21, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.circle(60, 30, 15, fill=1, stroke=0)
    elif kind in ['usb', 'wires']:
        for i, co in enumerate([RED, TEAL, GRAY] if kind == 'wires' else [NAVY]):
            c.setStrokeColor(co)
            c.setLineWidth(4)
            c.bezier(10, 12 + i * 10, 30, 70, 85, 65, 105, 20 + i * 10)
            c.setFillColor(NAVY)
            c.rect(0, 6 + i * 10, 17, 12, stroke=0, fill=1)
            c.rect(101, 14 + i * 10, 17, 12, stroke=0, fill=1)
    elif kind == 'power':
        c.setFillColor(NAVY)
        c.roundRect(27, 3, 67, 74, 7, fill=1, stroke=0)
        label(c, 41, 40, '5V USB', 11, white, True)
    c.restoreState()


def inventory_page(m, items, title):
    m.page('Reconhecer as pecas', title, 'Desenhos de identificacao. Os detalhes mecanicos variam; confira o nome e os rotulos da sua peca.')
    for name, kind, description in items:
        m.c.setFillColor(PAPER)
        m.c.roundRect(38, m.y - 115, W - 76, 105, 8, stroke=0, fill=1)
        icon(m.c, kind, 47, m.y - 95, 122, 81)
        yy = m.y
        m.y -= 15
        m.para(name, bold=True, size=12.5, x=184, width=W - 222, gap=4)
        m.para(description, size=10, leading=14, x=184, width=W - 222)
        m.y = yy - 123
    m.note('As figuras sao desenhos originais do JARVIS. Fotos do iFixit aparecem nas etapas de solda e multimetro, com credito.')


def breadboard(c, ww, hh, led=False):
    c.setFillColor(HexColor('#EEF1F2'))
    c.roundRect(20, 10, 475, hh - 24, 10, stroke=0, fill=1)
    col = {ch: 76 + idx * 21 + (30 if idx >= 5 else 0) for idx, ch in enumerate('abcdefghij')}
    top = hh - 38
    def xy(ch, row):
        return col[ch], top - (row - 1) * 13
    for ch, xx in col.items():
        label(c, xx - 3, top + 13, ch, 8, GRAY, True)
    c.setStrokeColor(RED)
    c.setLineWidth(2)
    c.line(421, 25, 421, top)
    c.setStrokeColor(HexColor('#2877C0'))
    c.line(465, 25, 465, top)
    label(c, 413, top + 10, '+', 12, RED, True)
    label(c, 458, top + 10, '-', 12, HexColor('#2877C0'), True)
    if led:
        for row, co in [(8, TEAL), (9, ORANGE), (13, GRAY)]:
            c.setStrokeColor(co)
            c.setLineWidth(5)
            c.line(*xy('f', row), *xy('j', row))
    else:
        for lo, hi in [('a', 'e'), ('f', 'j')]:
            c.setStrokeColor(TEAL)
            c.setLineWidth(6)
            c.line(*xy(lo, 5), *xy(hi, 5))
    for row in range(1, 18):
        label(c, 45, top - (row - 1) * 13 - 3, str(row), 7, GRAY)
        for ch in col:
            xx, yy = xy(ch, row)
            c.setFillColor(white)
            c.circle(xx, yy, 3.4, stroke=0, fill=1)
            c.setFillColor(HexColor('#647988'))
            c.circle(xx, yy, 1.2, stroke=0, fill=1)
    label(c, 184, 10, 'VAO CENTRAL', 8, GRAY, True)
    if led:
        xx, yy = xy('h', 8)
        x2, y2 = xy('h', 9)
        c.setStrokeColor(GRAY)
        c.setLineWidth(2)
        c.line(xx, yy, xx + 32, yy + 28)
        c.line(x2, y2, xx + 46, yy + 28)
        c.setFillColor(HexColor('#40AF68'))
        c.roundRect(xx + 25, yy + 26, 30, 34, 12, stroke=0, fill=1)
        label(c, 334, yy + 43, 'LED', 9, GREEN, True)
        label(c, 334, yy + 28, 'longa: h8', 8, TEAL)
        label(c, 334, yy + 14, 'curta: h9', 8, ORANGE)
        rx, ry = xy('f', 9)
        _, r2 = xy('f', 13)
        c.setStrokeColor(GRAY)
        c.line(rx, ry, rx, r2)
        c.setFillColor(HexColor('#E4CA94'))
        c.roundRect(rx - 5, r2 + 10, 10, 31, 4, stroke=0, fill=1)
        for by, co in [(r2 + 17, RED), (r2 + 23, RED), (r2 + 29, HexColor('#805129'))]:
            c.setStrokeColor(co)
            c.line(rx - 5, by, rx + 5, by)
        for row, dst, co in [(8, 'GPIO4', TEAL), (13, 'GND', GRAY)]:
            wx, wy = xy('j', row)
            c.setStrokeColor(co)
            c.setLineWidth(2.5)
            c.line(wx, wy, 399, wy)
            label(c, 339, wy - 12, dst, 8, co, True)
    else:
        label(c, 318, top - 53, 'a5-e5: unidos', 8, TEAL, True)
        label(c, 318, top - 70, 'f5-j5: unidos', 8, TEAL, True)
        label(c, 318, top - 91, 'e5 e f5: separados', 8, RED, True)
        label(c, 318, top - 119, 'A cor da faixa', 8, GRAY)
        label(c, 318, top - 131, 'nao cria energia.', 8, GRAY)
        label(c, 318, top - 158, 'Trilhos podem ter', 8, GRAY)
        label(c, 318, top - 170, 'interrupcao no meio.', 8, GRAY)


def simple_map(c, ww, hh, name, signals, kind):
    icon(c, 'esp', 18, hh - 100, 140, 90)
    icon(c, kind, ww - 155, hh - 100, 140, 90)
    label(c, 31, hh - 120, 'ESP32-S3 N16R8', 10, NAVY, True)
    label(c, ww - 160, hh - 120, name, 10, NAVY, True)
    for i, (left, right, co) in enumerate(signals):
        yy = hh - 154 - i * 25
        label(c, 45, yy - 3, left, 10, NAVY, True)
        label(c, ww - 156, yy - 3, right, 10, NAVY, True)
        c.setStrokeColor(HexColor(co))
        c.setLineWidth(3)
        c.line(139, yy, ww - 175, yy)
        number(c, ww / 2, yy, i + 1, HexColor(co))


def build():
    acquire_assets()
    m = Manual()
    m.page('Edicao por modelos / montagem fisica', 'Seu JARVIS,\num fio por vez'.replace('\n', '<br/>'),
           'Manual para iniciantes | ESP32-S3 N16R8 | RC522 V2.0 | DHT11 | HC-SR501', 'Desenhos JARVIS / S1-S10')
    m.panel(lambda c, w, h: rfid_connections(c, w, h, 7), 365)
    m.note('COMECE PELO QUE JA FUNCIONA: LED GPIO4, DHT11 GPIO6 e PIR GPIO7 foram testados. O RC522 ainda precisa responder ao diagnostico.')
    m.para('Figuras grandes, pinos escritos e testes de uma conexao por vez. O sumario lateral do PDF leva direto a cada etapa.', size=12)
    m.para('Baseado nas fotos enviadas no chat e no contexto do projeto em 18/10/2026. E um guia independente, sem afiliacao ao iFixit.', size=9.5, color=GRAY)

    inventory_page(m, [
        ('ESP32-S3 N16R8', 'esp', 'Placa controladora com duas USB-C e duas fileiras de pinos. Neste projeto, o computador executa a IA.'),
        ('Protoboard MB-102', 'board', 'Base branca de encaixe. Os grupos de cinco furos ligam os componentes sem solda entre eles.'),
        ('Cabos Dupont', 'wires', 'Macho tem ponta metalica; femea tem encaixe preto com furo. Femea-femea liga dois pinos machos.'),
        ('Cabo USB-C de dados', 'usb', 'Alimenta e permite programar. Para a bancada, use um cabo e uma fonte USB por vez.'),
    ], '01. Reconheca a base')
    inventory_page(m, [
        ('LED externo', 'led', 'Luz pequena com duas pernas. Longa = anodo; curta/lado achatado = catodo. Se cortadas, teste a polaridade.'),
        ('Resistor 220 ou 330 ohms', 'res', 'Limita a corrente do LED. O valor vem das faixas ou da medicao; nao e escolhido por ser fino ou grosso.'),
        ('DHT11', 'dht', 'Corpo azul perfurado. Sua foto mostra modulo de tres terminais; nao copie a ordem de um DHT11 solto de quatro pernas.'),
        ('PIR HC-SR501', 'pir', 'Detecta movimento. Tem lente branca, dois ajustes e uma barra com tres pinos.'),
    ], '02. Reconheca luz e sensores')
    inventory_page(m, [
        ('RC522 V2.0 / MH-ET LIVE', 'rfid', 'Leitor preto de oito terminais. O kit inclui cartao e chaveiro. Alimentacao planejada: 3,3 V.'),
        ('Multimetro VC830L', 'meter', 'Seu aparelho laranja. Mede tensao, resistencia e continuidade. As entradas corretas fazem parte do teste.'),
        ('PCA9685 + servo SG90/MG90', 'pca', 'Controlador e motor sao pecas distintas. A revisao e a corrente do servo ainda precisam ser confirmadas.'),
        ('LCD 16x2 I2C', 'lcd', 'Mostra duas linhas de texto. Confirmar o adaptador traseiro e a tensao dos resistores I2C antes da montagem.'),
    ], '03. Reconheca leitor e expansoes')
    m.page('Pecas restantes / compra so se necessaria', '04. Energia, som e movimento')
    for x, kind, name in [(49, 'power', 'Power bank USB'), (220, 'lm', 'LM2596'), (390, 'buzzer', 'Buzzer')]:
        icon(m.c, kind, x, m.y - 100, 110, 85)
        m.text(x, m.y - 119, name, 10, NAVY, True)
    m.y -= 145
    m.para('<b>Power bank:</b> usa a saida USB de 5 V para alimentar a placa pelo USB. Ela nao substitui o PC na execucao da IA. Alguns modelos desligam em carga pequena.')
    m.para('<b>LM2596:</b> conversor que reduz uma tensao maior. Nao e preciso para este teste USB e nao aumenta uma fonte de 5 V. Ajuste a saida no multimetro antes de ligar qualquer carga.')
    m.para('<b>Buzzer:</b> emite som. Pode ser ativo, passivo ou um modulo com transistor; a foto/modelo define a ligacao.')
    m.panel(lambda c, w, h: (icon(c, 'servo', 20, 18, 145, 100),
                            label(c, 190, 80, 'SG90 / MG90: braco movel', 13, NAVY, True),
                            label(c, 190, 56, 'Precisa de fonte adequada e GND comum.', 10),
                            label(c, 190, 36, 'Nao alimentar o motor pelo pino 3V3.', 10, RED)), 130)
    m.note('Possiveis complementos: barra de pinos soldada, cabos firmes, fonte para servo e conversor de nivel I2C para um LCD de 5 V. Confirmar as pecas antes de comprar.')

    m.page('Pinos / confira a orientacao', '05. Encontre os nomes certos',
           'Vista superior: antena em cima e USBs embaixo. Referencia das fotos do seu modelo compativel.', 'Foto do usuario / S4')
    m.panel(lambda c, w, h: (board(c, 185, 30, 154, h - 38, ['4', '6', '7', '9', '10', '11', '12', '13', '3V3', 'GND']),
                            label(c, 5, h - 35, '3V3 = alimentacao', 10, RED, True),
                            label(c, 5, h - 55, 'GND = referencia', 10, GRAY, True),
                            label(c, 5, h - 95, '4 = LED', 11, TEAL, True),
                            label(c, 5, h - 117, '6 = DHT11', 11, TEAL, True),
                            label(c, 5, h - 139, '7 = PIR', 11, TEAL, True),
                            label(c, 5, h - 180, '9 a 13 = RC522', 11, TEAL, True)), 392)
    m.note('GPIO13 e o pino escrito 13 na placa. Nao e a linha 13 da protoboard. Sempre siga o nome impresso.')
    m.para('Deixe GPIO19/20 para a USB nativa. No N16R8 com memoria Octal, GPIO35/36/37 sao usados pela memoria. Nao os use nestas ligacoes.', size=10.5)

    m.page('Base branca / exemplo de furos', '06. Como a protoboard conecta', sources='Desenho JARVIS / continuidade: S1')
    m.panel(lambda c, w, h: breadboard(c, w, h), 290)
    m.steps([
        'Na mesma linha numerada, <b>a-e</b> formam um grupo; <b>f-j</b> formam outro. O vao central separa os dois.',
        'Dois componentes no mesmo grupo ja estao unidos eletricamente. Use furos diferentes desse grupo: nao force duas pernas no mesmo furo.',
        'Os trilhos laterais + e - so tem tensao depois de receberem um fio da fonte. As linhas vermelha e azul sao apenas marcas.',
        'Alguns trilhos sao interrompidos no meio. Confira continuidade com tudo desligado antes de usar o trilho inteiro.',
    ])
    m.note('Se a ESP32 cobrir os furos livres, deixe-a ao lado da protoboard, sobre apoio isolante, e use cabos femea nos pinos. Os exemplos de furos adiante usam uma area livre da base.')

    m.page('Pinos e contato / antes dos fios', '07. Encaixar nao e soldar', sources='Foto iFixit S2 / desenho JARVIS / S10')
    m.picture(ASSETS / 'solda_ifixit.jpg', 38, m.y - 210, 250, 200)
    def header_drawing(c, w, h):
        c.setFillColor(TEAL)
        c.rect(25, 58, w - 50, 8, fill=1, stroke=0)
        c.setStrokeColor(HexColor('#AE9550'))
        c.setLineWidth(6)
        for xx in [75, 130, 185]:
            c.line(xx, 16, xx, 100)
            c.setFillColor(HexColor('#B7C4CD'))
            p=c.beginPath(); p.moveTo(xx-10, 66); p.lineTo(xx, 79); p.lineTo(xx+10,66); p.close()
            c.drawPath(p, fill=1, stroke=0)
        label(c, 30, 112, 'SOLDA une pino e placa', 10, TEAL, True)
        label(c, 35, 0, 'parte longa entra no encaixe', 9, GRAY)
    m.c.saveState(); m.c.translate(300, m.y - 195); header_drawing(m.c, 245, 160); m.c.restoreState()
    m.y -= 224
    m.para('Foto de tecnica geral: iFixit, guia 750, passo 2; Arthur Shi e colaboradores. E um exemplo de solda passante, nao uma foto do seu RC522.', size=8.5, leading=12, color=GRAY)
    m.steps([
        'A protoboard prende os pinos na base branca. O contato entre o pino e a placa preta do RC522 precisa estar firme e, no cabecalho comum do kit, soldado.',
        'Procure solda unindo cada pino ao anel metalico. Apenas atravessar o furo pode acender o LED e ainda falhar nos sinais.',
        'Se precisar soldar, retire a alimentacao e o modulo da montagem. Aprenda em uma peca de treino ou peca ajuda de alguem que saiba soldar.',
    ])
    m.note('Nao ha confirmacao de solda no seu modulo. O manual nao presume que ela foi feita. Confira os contatos com o multimetro.')

    m.page('Resistor / resposta sem adivinhar', '08. Qual resistor devo pegar?')
    m.panel(lambda c, w, h: (icon(c, 'res', 55, 35, 390, 115),
                            label(c, 64, 12, '220 ohms: vermelho | vermelho | marrom | dourado', 12, NAVY, True)), 172)
    m.table([
        ['Valor', 'Faixas de 4 bandas', 'Neste manual'],
        ['220 ohms', 'vermelho, vermelho, marrom, dourado', 'LED externo'],
        ['330 ohms', 'laranja, laranja, marrom, dourado', 'Alternativa para LED'],
        ['10 kohms', 'marrom, preto, laranja, dourado', 'Pull-up, se um sensor exigir'],
    ], [0.18, 0.53, 0.29])
    m.para('<b>Mais fino ou mais grosso?</b> Isso nao identifica a resistencia. O tamanho esta ligado principalmente a potencia. Para o LED, um resistor comum de 1/4 W de 220 ou 330 ohms serve.')
    m.para('A faixa dourada costuma ficar separada das demais. Leia a partir da outra ponta. Resistores de cinco bandas seguem outra regra; confirme pela medicao.')
    m.note('Para medir resistencia: desligue o circuito e tire pelo menos uma perna do resistor da montagem. Assim os outros componentes nao alteram a leitura.')

    m.page('LED / montagem em uma area livre', '09. Encaixe o LED externo',
           'Exemplo com furos definidos. ESP32 ao lado da base; USB desconectado durante o encaixe.')
    m.panel(lambda c, w, h: breadboard(c, w, h, led=True), 290)
    m.steps([
        '<b>LED:</b> perna longa em <b>h8</b>; perna curta em <b>h9</b>. Sao duas linhas diferentes.',
        '<b>Resistor:</b> uma perna em <b>f9</b>, outra em <b>f13</b>. Ele fica em serie com a perna curta do LED.',
        '<b>Fios:</b> pino <b>4</b> da ESP32 ate <b>j8</b>; <b>GND</b> da ESP32 ate <b>j13</b>.',
    ])
    m.note('Caminho: GPIO4 > perna longa do LED > perna curta > resistor > GND. Nao coloque as duas pernas do LED na mesma linha de cinco furos.')
    m.para('Teste esperado com o firmware atual: LED acende por aproximadamente 1 segundo e apaga por 1 segundo. O LED pequeno da propria ESP32 nao e esse LED externo.', size=10.5)

    m.page('Sensor de temperatura / modulo de 3 pinos', '10. Ligue o DHT11',
           'Siga os nomes + / OUT / - ou VCC / DATA / GND do seu modulo. A ordem fisica varia.', 'Foto do usuario / S6')
    m.panel(lambda c,w,h: simple_map(c,w,h,'DHT11', [('3V3','VCC / +',WIRE['power']),('GND','GND / -',WIRE['gnd']),('GPIO6','DATA / OUT',WIRE['ss'])],'dht'), 245)
    m.steps([
        'Retire o USB. Confirme que e o modulo de tres pinos da sua foto, nao o sensor solto de quatro pernas.',
        'Ligue <b>VCC/+ ao 3V3</b> da ESP32; ligue <b>GND/- ao GND</b>.',
        'Ligue <b>DATA/OUT ao GPIO6</b>. Nao escolha a posicao dos pinos apenas pela cor do cabo.',
        'Religue e aguarde leituras. O firmware faz a leitura periodica; nao se exige nova leitura a cada fracao de segundo.',
    ])
    m.note('Ja houve leituras validas no projeto. Se houver timeout, confira os tres contatos. Modulos costumam ter resistor pull-up; o DHT11 solto pode precisar de um, conforme seu datasheet.')

    m.page('Sensor de movimento / HC-SR501', '11. Ligue o PIR',
           'Identifique VCC, OUT e GND no seu modulo. A vista da lente e a vista de tras invertem esquerda/direita.', 'Foto do usuario / S7')
    m.panel(lambda c,w,h: simple_map(c,w,h,'PIR HC-SR501', [('5V da USB','VCC',WIRE['power']),('GND','GND',WIRE['gnd']),('GPIO7','OUT',WIRE['ss'])],'pir'), 245)
    m.steps([
        'Desligue o USB. Ligue <b>VCC do PIR ao 5V</b> disponivel na ESP32 alimentada por USB. Nao ligue esse 5V a um GPIO.',
        'Ligue <b>GND do PIR ao GND</b> da ESP32. Ligue <b>OUT ao GPIO7</b>. O sinal desse HC-SR501 e de cerca de 3,3 V.',
        'Religue. Aguarde cerca de um minuto sem mexer no sensor; depois passe a mao na frente da lente.',
    ])
    m.note('Teste esperado: alternancia entre MOVIMENTO e SEM MOVIMENTO. Ja foi observado no projeto. O tempo para desligar depende do ajuste; nao deve piscar igual ao LED.')
    m.para('Os dois ajustes controlam sensibilidade e tempo. Primeiro valide a deteccao; altere um ajuste por vez. O jumper H/L muda a forma de repetir o disparo.', size=10.5)

    m.page('Leitor de cartao / identificacao do seu modelo', '12. RC522: leia antes de encaixar',
           'MH-ET LIVE V2.0, preto, oito terminais. Confira os rotulos, inclusive se o modulo estiver girado.', 'Foto do usuario / S5')
    m.picture(PHOTOS['rfid'], 38, m.y - 215, 250, 210)
    m.c.saveState(); m.c.translate(0, m.y - 220); rc522(m.c, 348, 10, 153, 210); m.c.restoreState()
    m.y -= 230
    m.table([['RC522', 'ESP32', 'Funcao'], ['3.3V', '3V3', 'Alimentacao'],
             ['GND', 'GND', 'Referencia comum'], ['RST', '9', 'Reset do leitor'],
             ['SDA / SS', '10', 'Selecao SPI; nao e SDA de I2C aqui'],
             ['SCK', '12', 'Clock SPI'], ['MOSI', '11', 'ESP32 envia'],
             ['MISO', '13', 'RC522 responde'], ['IRQ', 'Sem fio', 'Nao usado neste teste']], [0.25,0.25,0.5],font=9.5)
    m.note('Use 3,3 V nominal. O RC522 nao deve receber 5 V. O LED vermelho indica alimentacao, mas nao comprova comunicacao nem leitura de cartao.', 'stop')

    instructions = [
        ('GND', 'GND', 'gnd', 'Estabeleca a referencia comum', 'Ligue GND do leitor a qualquer GND identificado da ESP32. O desenho usa o GND inferior esquerdo.', 'Sem USB, deve haver apito entre o anel GND do leitor e o GND da ESP32.'),
        ('3.3V', '3V3', 'power', 'Ligue a alimentacao correta', 'Ligue o terminal 3.3V do RC522 ao 3V3 da ESP32. Use um cabo curto e firme. Nao confunda com 5V.', 'Antes de energizar, confira que o fio sai realmente do 3V3. As leituras de tensao do chat ainda precisam de confirmacao.'),
        ('RST', '9', 'rst', 'Conecte o reset do leitor', 'Ligue RST do RC522 ao pino 9 da ESP32. O botao RST da placa nao e o destino deste fio.', 'Sem USB, teste continuidade de RST no RC522 ate GPIO9 na ESP32.'),
        ('SDA', '10', 'ss', 'Selecione o leitor no barramento', 'Ligue SDA do RC522 ao pino 10 da ESP32. Nesse uso, SDA significa SS/CS da comunicacao SPI.', 'Nao leve este SDA ao GPIO usado para I2C. O diagnostico atual seleciona o leitor pelo GPIO10.'),
        ('SCK', '12', 'sck', 'Conecte o clock', 'Ligue SCK do RC522 ao pino 12 da ESP32. Nao troque com MOSI, que vai ao 11.', 'Sem USB, teste o caminho SCK ate GPIO12. A cor desenhada e apenas uma legenda.'),
        ('MOSI', '11', 'mosi', 'Conecte o envio de dados', 'Ligue MOSI do RC522 ao pino 11 da ESP32. MOSI nao e MISO: os nomes parecem, mas sao sinais diferentes.', 'Sem USB, teste o caminho MOSI ate GPIO11. Um cabo por vez reduz confusao.'),
        ('MISO', '13', 'miso', 'Conecte a resposta do leitor', 'Ligue MISO do RC522 ao pino 13 da ESP32. Toque o metal da placa ao medir, nao so a ponta do cabo.', 'Voce relatou apito no teste MISO-GPIO13. Isso indica continuidade no caminho medido; ainda falta a resposta SPI.'),
    ]
    for i, (src,dst,key,title,action,check) in enumerate(instructions):
        m.page(f'RC522 / fio {i+1} de 7 / USB desligado', f'{13+i:02d}. {src} para {"GPIO" if dst.isdigit() else ""}{dst}',
               title + '. O fio novo aparece em cor; os anteriores ficam cinza.', 'Desenho por modelo / S4-S5')
        m.panel(lambda c,w,h,n=i: rfid_connections(c,w,h,n+1,n), 366)
        m.para('<b>Encaixe:</b> ' + action)
        m.para('<b>Confira:</b> ' + check)
        m.note('Faca a troca com o USB desconectado. IRQ fica sem fio. Encaixe firme nao substitui a solda dos pinos na placa do modulo.')

    m.page('Seu VC830L / medir volts', '20. Veja quanta energia chega',
           'Configuracao para tensao continua. Este teste exige a placa ligada, depois de revisar os fios.', 'Foto do usuario / iFixit S1 / S5')
    m.picture(PHOTOS['meter'], 38, m.y - 250, 200, 240)
    old_y=m.y; m.y-=12
    m.para('<b>PRETO: COM</b><br/>Entrada central inferior.', x=263, width=290, size=12)
    m.para('<b>VERMELHO: V ohm mA</b><br/>Entrada inferior direita.<br/>Deixe 10A vazia.', x=263, width=290, size=12)
    m.para('<b>SELETOR: 20 V continuo</b><br/>O 20 branco superior esquerdo, entre 2 e 200. Use o V com linha reta, nao V~.', x=263, width=290, size=12)
    m.y=old_y-264
    m.steps(['Com o USB ligado, encoste a ponta preta no metal GND e a vermelha no metal 3.3V da propria placa do RC522.',
             'Anote o valor. Depois compare GND/3V3 na ESP32, mantendo a mesma carga. Uma ponta nao deve encostar em dois pinos.',
             'Ao terminar, tire primeiro as pontas e depois desligue o USB para alterar qualquer conexao.'])
    m.note('O alvo e cerca de 3,3 V. Voce informou 2,97 V no leitor e depois 3,95/3,60 V na verificacao da ESP32. Sao relatos, nao medidas confirmadas; nao aumente a tensao para compensar.', 'stop')

    m.page('Seu VC830L / continuidade', '21. O fio realmente faz contato?',
           'Desligue USB, power bank e qualquer fonte antes deste teste.', 'Foto iFixit S1 / desenho JARVIS')
    m.picture(ASSETS/'multimetro_ifixit_continuidade.jpg', 38, m.y-165, 260, 155)
    m.c.saveState(); m.c.translate(318,m.y-154)
    label(m.c,0,120,'SEM ENERGIA',14,RED,True)
    label(m.c,0,91,'Ponta preta: COM',11,NAVY,True)
    label(m.c,0,68,'Vermelha: V ohm mA',11,NAVY,True)
    label(m.c,0,41,'Seletor: simbolo de som',10)
    label(m.c,0,20,'na parte de baixo do VC830L.',9)
    m.c.restoreState(); m.y-=180
    m.para('Foto iFixit: guia 25632, passo 4, Jeff Suovanen e colaboradores. O modelo da foto de referencia e diferente do seu VC830L.',size=8.5,leading=12,color=GRAY)
    m.steps(['Encoste as pontas uma na outra. Deve haver apito; isso confere o instrumento e as pontas.',
             'Teste entre o anel metalico MISO do RC522 e o metal do GPIO13 da ESP32. Um apito continuo sugere um caminho eletrico fechado.',
             'Repita para GND-GND, 3.3V-3V3, RST-9, SDA-10, SCK-12 e MOSI-11. Anote cada resultado.'])
    m.note('O apito de MISO-GPIO13 foi relatado por voce. Ele nao descarta curto entre fios nem contato intermitente e nao substitui a leitura de VersionReg.')
    m.para('Se nao apitar, separe o teste: confira o cabo sozinho e depois a uniao pino-placa. Se o som muda ao tocar de leve o cabo, refaca aquele contato com tudo desligado.',size=10.5)

    m.page('Teste serial / o que aprova o leitor', '22. Quando aproximar o cartao?', sources='Projeto JARVIS / S5 / S9')
    m.table([['Resultado', 'Significado', 'Proxima acao'],
             ['0x91 / 0x92 estavel', 'Versoes MFRC522 conhecidas', 'Executar teste de leitura de UID'],
             ['0x88 estavel', 'Versao reconhecida pelo script para alguns clones', 'Validar UID e funcionamento real'],
             ['0x00 ou 0xFF', 'Resposta nao validada', 'Conferir contato, alimentacao e sinais'],
             ['LED vermelho aceso', 'Ha alimentacao em parte do modulo', 'Nao e prova de cartao lido']], [0.25,0.39,0.36])
    m.para('<b>Resultado mais recente:</b> cinco leituras 0xFF em SoftSPI e cinco 0xFF em SPI de hardware. O diagnostico corrigido desliga um barramento antes de iniciar o outro.')
    m.steps(['Valide as sete conexoes. Depois rode o diagnostico temporario pela porta COM7.',
             'O teste interrompe o main.py enquanto executa. Ao terminar, reinicie a ESP32 para o programa normal e o LED voltarem.',
             'Somente apos resposta estavel, use o teste de UID: aproxime um cartao do kit a poucos centimetros da face da antena.'])
    m.note('O teste de cartao/UID ainda nao foi executado nem validado. Se o leitor responder, o proximo trabalho e preparar esse teste, sem substituir o main.py funcional.')
    m.para('Arquivo do diagnostico: firmware/micropython/diagnostico_rc522.py. Nao e necessario apagar a flash para investigar este problema.',size=10.5)

    m.page('Expansao futura / ainda nao conectar', '23. LCD 16x2 com I2C',
           'Este modulo nao foi conferido em detalhe nas fotos atuais. Diagrama condicional; GPIOs propostos, ainda nao configurados.', 'Referencia de integracao JARVIS')
    m.panel(lambda c,w,h: simple_map(c,w,h,'LCD + adaptador',[('GPIO15','SDA via nivel',WIRE['ss']),('GPIO16','SCL via nivel',WIRE['sck']),('GND','GND',WIRE['gnd'])],'lcd'),245)
    m.para('Um LCD com adaptador PCF8574 pode usar 5 V e ter pull-ups que levam SDA/SCL a 5 V. Nesse caso, use um conversor bidirecional de nivel I2C: lado LV em 3V3, lado HV na alimentacao do LCD e GND comum.')
    m.para('Plano: GPIO15 para SDA e GPIO16 para SCL, passando pelo conversor quando necessario. O LCD recebe a tensao exigida pelo seu modelo, nunca assumida pela cor da placa.')
    m.steps(['Identifique a placa adaptadora e os terminais GND, VCC, SDA e SCL.',
             'Confirme alimentacao e nivel dos sinais; monte o conversor se necessario.',
             'Depois prepare o driver e teste I2C. Enderecos comuns nao dispensam a busca do endereco real.'])
    m.note('Etapa planejada. O firmware atual nao inicializa LCD nem configura esse barramento. Nao ligue SDA/SCL puxados a 5 V diretamente a ESP32.', 'stop')

    m.page('Expansao futura / motor separado', '24. PCA9685 e servo',
           'GPIO15/16 propostos para I2C; nenhum deles esta ativado para estes modulos no firmware atual.', 'Referencia tecnica S8')
    m.panel(lambda c,w,h: simple_map(c,w,h,'PCA9685',[('3V3','VCC (logica)',WIRE['power']),('GND','GND',WIRE['gnd']),('GPIO15','SDA',WIRE['ss']),('GPIO16','SCL',WIRE['sck'])],'pca'),265)
    m.para('<b>VCC e V+ sao diferentes:</b> VCC alimenta a logica do PCA9685 em 3,3 V. V+ recebe a fonte regulada do servo, tipicamente 5 V, conforme o modelo. Una o negativo dessa fonte ao GND da ESP32.')
    m.para('No canal 0 do PCA9685, ligue o fio de sinal do servo ao S/PWM, o positivo ao V+ e o negativo ao GND. Cores comuns sao laranja/amarelo para sinal, vermelho para positivo e marrom/preto para GND; confirme no servo.')
    m.note('Antes de energizar: conferir rotulos, tensao e corrente da fonte, revisar o canal e deixar o braco do servo livre. Testar pequeno movimento com limites do modelo. Essa etapa ainda nao foi validada.', 'stop')

    m.page('Expansoes futuras / nao presumir o modulo', '25. Buzzer e LM2596')
    m.panel(lambda c,w,h: (icon(c,'buzzer',50,35,140,100),icon(c,'lm',315,35,150,100)),155)
    m.para('<b>Buzzer:</b> identifique se e ativo, passivo ou modulo de tres terminais. Um GPIO fornece sinal, mas nao deve alimentar uma carga desconhecida. Se necessario, use transistor/driver com GND comum e dimensionamento pelo consumo.')
    m.para('Proposta de reserva: GPIO17 para controle do buzzer. Nao existe comando de buzzer implementado no firmware atual. O esquema definitivo depende da peca; nao ha ligacao direta autorizada por este desenho.')
    m.para('<b>LM2596:</b> identifique IN+/IN- e OUT+/OUT-. E um redutor: precisa de entrada suficiente acima da saida. Ele nao transforma uma power bank de 5 V numa fonte regulada de 5 V com folga.')
    m.steps(['Para ajustar o LM2596, deixe a carga desconectada e use uma fonte de entrada adequada ao seu modulo.',
             'Meça OUT+/OUT- em tensao continua e ajuste antes de ligar a carga.',
             'Verifique novamente com carga apropriada. Esse ajuste nao faz parte do circuito RC522 atual.'])
    m.note('Nao use o LM2596 para corrigir as leituras inconsistentes do RC522 sem primeiro localizar a causa. O prototipo atual pode continuar usando a alimentacao USB correta.')

    m.page('Mapa rapido / integrar so depois dos testes isolados', 'Montagem conjunta: energia e sinais',
           'Use os mesmos pinos deste manual. Nenhuma faixa da protoboard recebe energia so por ser vermelha ou azul.')
    def power_map(c,w,h):
        icon(c,'esp',2,95,120,82)
        label(c,3,82,'ESP32 / USB',10,NAVY,True)
        for yy,name,co in [(170,'3V3',WIRE['power']),(130,'GND',WIRE['gnd']),(90,'5V',WIRE['mosi'])]:
            label(c,130,yy+7,name,10,HexColor(co),True)
            c.setStrokeColor(HexColor(co)); c.setLineWidth(3)
            c.line(128,yy,465,yy)
        for xx,kind,name,voltage in [(240,'dht','DHT11','3V3'),(335,'rfid','RC522','3V3'),(430,'pir','PIR','5V')]:
            icon(c,kind,xx-25,10,78,52)
            label(c,xx-17,0,name,9,NAVY,True)
            src_y=170 if voltage=='3V3' else 90
            c.setStrokeColor(HexColor(WIRE['power'] if voltage=='3V3' else WIRE['mosi'])); c.setLineWidth(2)
            c.line(xx,src_y,xx,65)
            c.setFillColor(HexColor(WIRE['power'] if voltage=='3V3' else WIRE['mosi']))
            c.circle(xx,src_y,3,fill=1,stroke=0)
            c.setStrokeColor(HexColor(WIRE['gnd'])); c.line(xx+10,130,xx+10,65)
            c.setFillColor(HexColor(WIRE['gnd'])); c.circle(xx+10,130,3,fill=1,stroke=0)
        label(c,129,201,'Trilhos separados: 3V3 e 5V nunca unidos.',11,RED,True)
        label(c,129,185,'Ponto marca uniao. Cruzamento sem ponto nao conecta.',8,GRAY)
    m.panel(power_map,228)
    m.table([['Parte', 'Sinal na ESP32', 'Alimentacao / retorno'],
             ['LED + resistor', 'GPIO4', 'Retorno pelo resistor ate GND'],
             ['DHT11', 'DATA = GPIO6', 'VCC em 3V3; GND comum'],
             ['PIR HC-SR501', 'OUT = GPIO7', 'VCC em 5V; GND comum'],
             ['RC522', 'RST 9; SDA 10; SCK 12; MOSI 11; MISO 13', '3.3V em 3V3; GND comum']], [0.25,0.43,0.32],font=9.5)
    m.para('Para dividir o 3V3 ou GND entre modulos, use um grupo de furos ou trilho com continuidade confirmada. Cada fio usa seu proprio furo. Nao enfie varios conectores no mesmo pino da ESP32.')
    m.note('Este desenho indica ligacoes eletricas, nao a posicao exata de cada peca na base. Primeiro estabilize a alimentacao e o RC522 sozinho; depois acrescente um modulo por vez.')

    m.page('Integracao / o que existe hoje', '26. Wi-Fi, Bluetooth e PC')
    def flow(c,w,h):
        for xx,title,sub in [(0,'PC / JARVIS','voz, IA e interface'),(184,'ESP32','sensores e atuadores'),(368,'USUARIO','comandos e retorno')]:
            c.setFillColor(PAPER); c.roundRect(xx,35,151,105,8,fill=1,stroke=0)
            label(c,xx+12,112,title,12,TEAL,True); label(c,xx+12,88,sub,9)
        c.setStrokeColor(TEAL); c.setLineWidth(3); c.line(153,80,182,80); c.line(337,80,366,80)
    m.panel(flow,160)
    m.steps(['Para programar e diagnosticar, mantenha a ligacao USB de dados com o PC. COM7 e a ultima porta confirmada; o Windows pode renumerar.',
             'O firmware preparado anuncia JARVIS-SETUP e oferece painel em 192.168.4.1 para cadastrar o Wi-Fi. Isso exige estar conectado a rede da propria placa.',
             'O Bluetooth anuncia JARVIS-ESP32. O canal BLE para enviar comandos ainda nao foi implementado.',
             'Depois de cada modulo validado sozinho, integrar um comando e sua resposta ao PC. Confirmar cada etapa por leitura serial ou resposta real.'])
    m.note('Power bank alimenta o dispositivo, mas nao instala firmware nem executa a IA do PC. Wi-Fi configurado tambem nao comprova integracao completa do JARVIS.')

    m.page('Checklist final / nao pular evidencias', '27. Onde o prototipo esta')
    m.table([['Parte', 'Estado neste chat', 'Como verificar'],
             ['LED GPIO4', 'Pisca; confirmado', 'Olhar o LED externo e mensagens ON/OFF'],
             ['DHT11 GPIO6', 'Leituras ja obtidas', 'Temperatura e umidade repetidas'],
             ['PIR GPIO7', 'Movimento ja detectado', 'Movimento / sem movimento'],
             ['RC522 GPIO9-13', 'SPI ainda sem resposta valida', 'VersionReg estavel, depois UID'],
             ['MISO-GPIO13', 'Apito informado pelo usuario', 'Continuidade do caminho medido'],
             ['LCD / servo / som', 'Planejado; modelos a conferir', 'Teste isolado de cada modulo'],
             ['Wi-Fi / BLE / IA', 'Integracao parcial', 'Comando real do PC e resposta da placa']], [0.24,0.35,0.41],font=9.4)
    m.para('Para chegar ao prototipo funcional: resolver RC522; validar UID do cartao; testar cada expansao; integrar telemetria e comandos com o PC; verificar funcionamento depois de desligar e ligar.')
    m.note('Seu unico arquivo de acompanhamento e PROJECT_CONTEXT.md. PROJECT_STATUS.md e legado. O manual descreve estados e planos; nao declara como pronta uma funcao que ainda nao passou no teste.')

    m.page('Origem dos desenhos e das fotos', '28. Referencias e creditos',
           'Consulta em 18/10/2026. Links clicaveis. O guia usa fotos do iFixit e desenhos proprios, sem alegar um catalogo iFixit de todas as pecas.', 'iFixit / fabricantes / fotos do usuario')
    for code, title, url in SOURCES:
        m.para(f'<b>{code}.</b> {escape(title)}<br/><link href="{escape(url, quote=True)}" color="#087C83">Abrir fonte</link>',size=9.4,leading=12.2,gap=8)
    m.para('Fotos iFixit: guia 25632/passo 4, Jeff Suovanen e colaboradores; guia 750/passo 2, Arthur Shi e colaboradores. Reproduzidas proporcionalmente, sem anotacao sobre a foto. Licenca <link href="https://creativecommons.org/licenses/by-nc-sa/3.0/" color="#087C83">CC BY-NC-SA 3.0</link>, conforme S3.',size=9,leading=12)
    m.para('Esta adaptacao educacional e distribuida sob CC BY-NC-SA 3.0, preservadas as licencas dos materiais citados. Nao e publicacao oficial do iFixit. Fotos pessoais: enviadas pelo usuario neste chat. Diagramas e sequencia de montagem: originais do projeto JARVIS.',size=9,leading=12)
    m.note('As figuras sao guias de conexao, nao desenhos mecanicos em escala. Rotulos e pinagem prevalecem sobre cor de fio, posicao aparente e numero de furo de uma montagem antiga.')
    m.c.save()
    (OUT.parent / 'Manual_Visual_JARVIS_Modelos_indice.json').write_text(
        json.dumps({'arquivo': str(OUT), 'paginas': m.contents, 'imagens_web': WEB_IMAGES},ensure_ascii=False,indent=2), encoding='utf-8')
    print(f'PDF: {OUT}\nPaginas: {m.n}')


if __name__ == '__main__':
    build()
