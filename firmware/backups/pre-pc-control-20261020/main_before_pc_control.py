"""JARVIS ESP32-S3 - Wi-Fi, Bluetooth, controle remoto HTTP, sensores e LCD.

Primeira configuracao: conecte ao Wi-Fi JARVIS-SETUP e abra http://192.168.4.1.
SSID, senha Wi-Fi e token da API sao salvos localmente em /wifi.json.
Depois de conectado na rede de casa, acesse http://<ip-da-placa>/ no navegador
do celular (mesma rede Wi-Fi) para ver o status e controlar o LED remotamente,
sem precisar de cabo USB. O PC pode ser acordado por POST /wake autenticado.
"""
import time
import socket
import network
import machine
import dht
from wake_on_lan import decode_form_value, wake_response
from mobile_panel import control_page, send_response

try:
    from lcd_display import SensorDisplay
except ImportError as exc:
    SensorDisplay = None
    print("LCD: driver indisponivel", exc)

try:
    import ujson as json
except ImportError:
    import json

try:
    import bluetooth
except ImportError:
    bluetooth = None

SETUP_SSID = "JARVIS-SETUP"
SETUP_PASSWORD = "jarvis1234"
CONFIG_FILE = "wifi.json"
PC_WIFI_MAC = "48-A4-72-35-4F-E9"
# GPIO20/19 pertencem a USB nativa desta ESP32-S3; use GPIO4 para o LED externo.
# GPIO4 -> anodo (perna longa); catodo -> resistor 220-330 ohm -> GND.
external_led = machine.Pin(4, machine.Pin.OUT, value=0)
dht_sensor = dht.DHT11(machine.Pin(6))
# HC-SR501: saida OUT em GPIO7; o sensor precisa de alguns segundos para estabilizar.
pir_sensor = machine.Pin(7, machine.Pin.IN)
display = SensorDisplay() if SensorDisplay is not None else None

led_manual = False  # true = controlado por HTTP; false = pisca sozinho (heartbeat)

def load_wifi():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def save_wifi(ssid, password, api_token):
    with open(CONFIG_FILE, "w") as f:
        json.dump({"ssid": ssid, "password": password, "api_token": api_token}, f)

def start_bluetooth():
    if bluetooth is None:
        print("BLUETOOTH: modulo indisponivel")
        return False
    try:
        ble = bluetooth.BLE()
        ble.active(True)
        name = b"JARVIS-ESP32"
        adv = bytearray(b"\x02\x01\x06") + bytearray((len(name) + 1, 0x09)) + name
        ble.gap_advertise(100000, adv_data=adv)
        print("BLUETOOTH: anunciando JARVIS-ESP32")
        return True
    except Exception as exc:
        print("BLUETOOTH: erro", exc)
        return False

def start_wifi():
    cfg = load_wifi()
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    if cfg.get("ssid"):
        print("WIFI: conectando a", cfg["ssid"])
        sta.connect(cfg["ssid"], cfg.get("password", ""))
        for _ in range(25):
            if sta.isconnected():
                print("WIFI: conectado", sta.ifconfig()[0])
                return sta, True
            time.sleep(0.4)
        print("WIFI: nao conectou; abrindo rede de configuracao")
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    try:
        ap.config(ssid=SETUP_SSID, password=SETUP_PASSWORD,
                  authmode=network.AUTH_WPA2_PSK)
    except Exception as exc:
        print("WIFI SETUP: configuracao protegida falhou", exc)
        ap.config(ssid=SETUP_SSID, password=SETUP_PASSWORD)
    print("WIFI SETUP: ativo", ap.active(), ap.ifconfig())
    print("WIFI SETUP: conecte em", SETUP_SSID, "senha", SETUP_PASSWORD)
    print("WIFI SETUP: abra http://192.168.4.1")
    return ap, False

def setup_page(ip):
    body = ("<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1,viewport-fit=cover'>"
            "<meta name='theme-color' content='#07111f'><title>JARVIS Wi-Fi</title>"
            "<style>body{font:16px -apple-system,BlinkMacSystemFont,system-ui,sans-serif;max-width:520px;margin:0 auto;padding:24px 16px;background:#07111f;color:#eff7ff}"
            "h1{letter-spacing:.12em}p,label,small{line-height:1.55}label{display:block;margin:16px 0 6px;color:#a6bacd}"
            "input,button{width:100%;min-height:50px;padding:12px;border:1px solid #34516d;border-radius:10px;font:inherit}"
            "input{box-sizing:border-box;background:#0c1b2a;color:#fff}button{margin-top:12px;background:#43d9ff;color:#031a27;font-weight:700}"
            ".note{color:#ffd58a;font-size:13px}</style></head><body>"
            "<h1>J.A.R.V.I.S.</h1><p>Configure a conexão local da ESP32.</p>"
            "<form method='POST' action='/wifi'><label for='ssid'>Nome da rede Wi-Fi</label>"
            "<input id='ssid' name='ssid' maxlength='32' autocomplete='off' required>"
            "<label for='password'>Senha da rede</label>"
            "<input id='password' name='password' type='password' maxlength='63' autocomplete='off'>"
            "<label for='api_token'>Token local (32 caracteres hexadecimais)</label>"
            "<input id='api_token' name='api_token' type='text' inputmode='latin' autocapitalize='off' spellcheck='false' minlength='32' maxlength='32' pattern='[A-Fa-f0-9]{32}' autocomplete='off' required>"
            "<button type='button' id='generate'>Gerar token aleatório</button>"
            "<small>Anote ou copie o token para usar depois no botão de despertar do painel; ele não será mostrado de novo após salvar.</small>"
            "<button type='submit'>Salvar Wi-Fi e reiniciar</button></form>"
            "<p class='note'>A senha Wi-Fi e o token ficam em texto simples na flash da placa. O token também trafega sem criptografia nesta rede local. Não os envie pelo chat.</p>"
            "<small>Wi-Fi de configuração: JARVIS-SETUP · IP atual: %s</small>"
            "<script>document.getElementById('generate').onclick=function(){var b=new Uint8Array(16);crypto.getRandomValues(b);document.getElementById('api_token').value=Array.from(b,function(x){return x.toString(16).padStart(2,'0')}).join('')}</script>"
            "</body></html>" % ip)
    return ("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
            "Content-Length: %d\r\nConnection: close\r\n\r\n" % len(body.encode("utf-8"))) + body

def status_json(state):
    body = json.dumps(state)
    return ("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n" + body)

def simple_response(text):
    return "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\n" + text

def parse_form(body):
    result = {}
    for item in body.split("&"):
        pair = item.split("=", 1)
        if len(pair) == 2:
            result[decode_form_value(pair[0])] = decode_form_value(pair[1])
    return result

def current_state():
    return {
        "led": bool(external_led.value()),
        "motion": bool(pir_sensor.value()),
        "temperature": temperature,
        "humidity": humidity,
        "manual_led": led_manual,
    }

def serve_once(server, ip, sta_connected):
    global led_manual
    try:
        client, _ = server.accept()
    except Exception:
        return
    client.settimeout(1)
    try:
        request = client.recv(2048).decode()
        first_line = request.split("\r\n", 1)[0]
        parts = first_line.split(" ")
        method = parts[0] if len(parts) > 0 else ""
        path = parts[1] if len(parts) > 1 else "/"

        if method == "POST" and path == "/wifi":
            body = request.split("\r\n\r\n", 1)[-1]
            form = parse_form(body)
            if form.get("ssid"):
                token = form.get("api_token", "")
                if len(token) != 32 or any(char not in "0123456789abcdefABCDEF" for char in token):
                    send_response(client, "HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\nToken deve ter 32 caracteres hexadecimais.")
                else:
                    save_wifi(form["ssid"], form.get("password", ""), token)
                    send_response(client, "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nSalvo localmente. Reiniciando JARVIS...")
                    client.close()
                    time.sleep(1)
                    machine.reset()
        elif path == "/wake":
            config = load_wifi()
            station_config = iface.ifconfig()
            response = wake_response(request, config.get("api_token", ""),
                                     sta_connected, station_config[0], station_config[1],
                                     PC_WIFI_MAC, socket)
            send_response(client, response)
        elif method == "GET" and path == "/status":
            send_response(client, status_json(current_state()))
        elif method in ("GET", "POST") and path == "/led/on":
            led_manual = True
            external_led.value(1)
            if sta_connected:
                send_response(client, control_page(current_state()))
            else:
                send_response(client, simple_response("LED LIGADO"))
        elif method in ("GET", "POST") and path == "/led/off":
            led_manual = True
            external_led.value(0)
            if sta_connected:
                send_response(client, control_page(current_state()))
            else:
                send_response(client, simple_response("LED DESLIGADO"))
        elif method in ("GET", "POST") and path == "/led/auto":
            led_manual = False
            send_response(client, simple_response("LED voltou para modo automatico (heartbeat)"))
        elif sta_connected:
            send_response(client, control_page(current_state()))
        else:
            send_response(client, setup_page(ip))
    except Exception as exc:
        print("HTTP erro", exc)
    finally:
        try:
            client.close()
        except Exception:
            pass

print("JARVIS ESP32-S3 ONLINE")
start_bluetooth()
iface, sta_connected = start_wifi()
ip = iface.ifconfig()[0]
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 80))
server.listen(1)
server.settimeout(0.15)
print("HTTP: http://" + ip)
if sta_connected:
    print("CONTROLE REMOTO: abra http://" + ip + " no navegador do celular (mesma rede Wi-Fi)")

external_led.value(0)
print("JARVIS LED TESTE - GPIO4 alternando (modo automatico ate /led/on ou /led/off ser chamado)")
led_state = 0
pir_state = pir_sensor.value()
print("PIR GPIO7 inicial:", "MOVIMENTO" if pir_state else "SEM MOVIMENTO")
temperature = None
humidity = None
if display is not None:
    display.update(temperature, humidity, pir_state)
last_sensor = time.ticks_ms()
last_led = time.ticks_ms()
last_pir_check = time.ticks_ms()
while True:
    serve_once(server, ip, sta_connected)
    if not led_manual and time.ticks_diff(time.ticks_ms(), last_led) >= 1000:
        led_state = 0 if led_state else 1
        external_led.value(led_state)
        print("LED GPIO4:", "ON" if led_state else "OFF")
        last_led = time.ticks_ms()
    if time.ticks_diff(time.ticks_ms(), last_pir_check) >= 150:
        current_pir = pir_sensor.value()
        if current_pir != pir_state:
            pir_state = current_pir
            print("PIR GPIO7:", "MOVIMENTO" if pir_state else "SEM MOVIMENTO")
        last_pir_check = time.ticks_ms()
    if time.ticks_diff(time.ticks_ms(), last_sensor) >= 2500:
        try:
            dht_sensor.measure()
            temperature = dht_sensor.temperature()
            humidity = dht_sensor.humidity()
            if temperature == 0 and humidity == 0:
                raise ValueError("retorno zerado suspeito")
            print("DHT11: temperatura=%d C umidade=%d%%" % (temperature, humidity))
        except Exception as exc:
            temperature = None
            humidity = None
            print("DHT11: leitura indisponivel", exc)
        last_sensor = time.ticks_ms()
    if display is not None:
        display.update(temperature, humidity, pir_state)
    time.sleep(0.05)
