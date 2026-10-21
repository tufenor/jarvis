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
    return ("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n"
            "<!doctype html><meta charset=utf-8><title>JARVIS Wi-Fi</title>"
            "<body style='font:18px system-ui;max-width:520px;margin:40px auto;background:#071426;color:#eef'>"
            "<h1>J.A.R.V.I.S.</h1><p>Configure a rede Wi-Fi da placa.</p>"
            "<form method=POST action=/wifi><label>Nome da rede</label><br>"
            "<input name=ssid required style='width:100%;padding:12px'><br><br>"
            "<label>Senha</label><br><input name=password type=password style='width:100%;padding:12px'><br><br>"
            "<label>Token local (32 caracteres hexadecimais)</label><br>"
            "<input name=api_token type=password minlength=32 maxlength=32 pattern='[A-Fa-f0-9]{32}' required style='width:100%;padding:12px'><br>"
            "<small>Crie um token aleatorio e guarde-o. Ele fica salvo nesta ESP32, junto da senha Wi-Fi.</small><br><br>"
            "<button style='padding:12px'>Salvar e reiniciar</button></form>"
            "<p>IP atual: %s</p></body>" % ip)

def control_page(state):
    led_txt = "LIGADO" if state["led"] else "DESLIGADO"
    motion_txt = "SIM" if state["motion"] else "NAO"
    temp_txt = "%s C" % state["temperature"] if state["temperature"] is not None else "sem leitura"
    hum_txt = "%s%%" % state["humidity"] if state["humidity"] is not None else "sem leitura"
    return ("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n"
            "<!doctype html><meta charset=utf-8><title>JARVIS</title>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            "<body style='font:20px system-ui;max-width:420px;margin:30px auto;background:#071426;color:#eef;text-align:center'>"
            "<h1>J.A.R.V.I.S.</h1>"
            "<p>Temperatura: %s &nbsp;|&nbsp; Umidade: %s</p>"
            "<p>Movimento: %s</p>"
            "<p>LED: <b>%s</b></p>"
            "<p><a href='/led/on' style='display:inline-block;padding:14px 22px;margin:6px;background:#1b7a3d;color:#fff;border-radius:8px;text-decoration:none'>Ligar LED</a>"
            "<a href='/led/off' style='display:inline-block;padding:14px 22px;margin:6px;background:#7a1b1b;color:#fff;border-radius:8px;text-decoration:none'>Desligar LED</a></p>"
            "<p><a href='/status' style='color:#9db4d8'>ver status em JSON</a></p>"
            "</body>" % (temp_txt, hum_txt, motion_txt, led_txt))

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
                    client.send("HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\nToken deve ter 32 caracteres hexadecimais.".encode())
                else:
                    save_wifi(form["ssid"], form.get("password", ""), token)
                    client.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nSalvo localmente. Reiniciando JARVIS...".encode())
                    client.close()
                    time.sleep(1)
                    machine.reset()
        elif path == "/wake":
            config = load_wifi()
            station_config = iface.ifconfig()
            response = wake_response(request, config.get("api_token", ""),
                                     sta_connected, station_config[0], station_config[1],
                                     PC_WIFI_MAC, socket)
            client.send(response.encode())
        elif method == "GET" and path == "/status":
            client.send(status_json(current_state()).encode())
        elif method == "GET" and path == "/led/on":
            led_manual = True
            external_led.value(1)
            if sta_connected:
                client.send(control_page(current_state()).encode())
            else:
                client.send(simple_response("LED LIGADO").encode())
        elif method == "GET" and path == "/led/off":
            led_manual = True
            external_led.value(0)
            if sta_connected:
                client.send(control_page(current_state()).encode())
            else:
                client.send(simple_response("LED DESLIGADO").encode())
        elif method == "GET" and path == "/led/auto":
            led_manual = False
            client.send(simple_response("LED voltou para modo automatico (heartbeat)").encode())
        elif sta_connected:
            client.send(control_page(current_state()).encode())
        else:
            client.send(setup_page(ip).encode())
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
