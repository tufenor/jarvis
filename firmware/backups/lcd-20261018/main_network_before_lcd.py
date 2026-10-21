"""JARVIS ESP32-S3 - Wi-Fi de provisionamento + Bluetooth + LED de teste.

Primeira configuração: conecte ao Wi-Fi JARVIS-SETUP e abra http://192.168.4.1.
As credenciais informadas são salvas localmente em /wifi.json.
"""
import time
import socket
import network
import machine
import dht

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
# GPIO20/19 pertencem à USB nativa desta ESP32-S3; use GPIO4 para o LED externo.
# GPIO4 -> anodo (perna longa); catodo -> resistor 220-330 ohm -> GND.
external_led = machine.Pin(4, machine.Pin.OUT, value=0)
dht_sensor = dht.DHT11(machine.Pin(6))
# HC-SR501: saída OUT em GPIO7; o sensor precisa de alguns segundos para estabilizar.
pir_sensor = machine.Pin(7, machine.Pin.IN)

def load_wifi():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def save_wifi(ssid, password):
    with open(CONFIG_FILE, "w") as f:
        json.dump({"ssid": ssid, "password": password}, f)

def start_bluetooth():
    if bluetooth is None:
        print("BLUETOOTH: módulo indisponível")
        return False
    try:
        ble = bluetooth.BLE()
        ble.active(True)
        name = b"JARVIS-ESP32"
        # Anúncio simples para aparecer no celular; comandos BLE entram em fase posterior.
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
                return sta
            time.sleep(0.4)
        print("WIFI: não conectou; abrindo rede de configuração")
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    try:
        # API atual do MicroPython ESP32 usa ssid/authmode.
        ap.config(ssid=SETUP_SSID, password=SETUP_PASSWORD,
                  authmode=network.AUTH_WPA2_PSK)
    except Exception as exc:
        print("WIFI SETUP: configuração protegida falhou", exc)
        # Fallback compatível com builds que não expõem AUTH_WPA2_PSK.
        ap.config(ssid=SETUP_SSID, password=SETUP_PASSWORD)
    print("WIFI SETUP: ativo", ap.active(), ap.ifconfig())
    print("WIFI SETUP: conecte em", SETUP_SSID, "senha", SETUP_PASSWORD)
    print("WIFI SETUP: abra http://192.168.4.1")
    return ap

def html_page(ip):
    return """HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n<!doctype html><meta charset=utf-8><title>JARVIS Wi-Fi</title><body style='font:18px system-ui;max-width:520px;margin:40px auto;background:#071426;color:#eef'><h1>J.A.R.V.I.S.</h1><p>Configure a rede Wi-Fi da placa.</p><form method=POST action=/wifi><label>Nome da rede</label><br><input name=ssid required style='width:100%;padding:12px'><br><br><label>Senha</label><br><input name=password type=password style='width:100%;padding:12px'><br><br><button style='padding:12px'>Salvar e reiniciar</button></form><p>IP atual: %s</p></body>""" % ip

def parse_form(body):
    result = {}
    for item in body.split("&"):
        pair = item.split("=", 1)
        if len(pair) == 2:
            result[pair[0].replace("+", " ")] = pair[1].replace("+", " ")
    return result

def serve_once(server, ip):
    try:
        client, _ = server.accept()
    except Exception:
        return
    client.settimeout(1)
    try:
        request = client.recv(2048).decode()
        if request.startswith("POST /wifi"):
            body = request.split("\r\n\r\n", 1)[-1]
            form = parse_form(body)
            if form.get("ssid"):
                save_wifi(form["ssid"], form.get("password", ""))
                client.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nSalvo. Reiniciando JARVIS...".encode())
                client.close()
                time.sleep(1)
                machine.reset()
        else:
            client.send(html_page(ip).encode())
    except Exception as exc:
        print("HTTP erro", exc)
    finally:
        try:
            client.close()
        except Exception:
            pass

print("JARVIS ESP32-S3 ONLINE")
start_bluetooth()
iface = start_wifi()
ip = iface.ifconfig()[0]
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 80))
server.listen(1)
server.settimeout(0.15)
print("HTTP: http://" + ip)

external_led.value(0)
print("JARVIS LED TESTE - GPIO4 alternando")
led_state = 0
pir_state = pir_sensor.value()
print("PIR GPIO7 inicial:", "MOVIMENTO" if pir_state else "SEM MOVIMENTO")
last_sensor = time.ticks_ms()
last_led = time.ticks_ms()
last_pir_check = time.ticks_ms()
while True:
    serve_once(server, ip)
    if time.ticks_diff(time.ticks_ms(), last_led) >= 1000:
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
            print("DHT11: temperatura=%d C umidade=%d%%" % (dht_sensor.temperature(), dht_sensor.humidity()))
        except Exception as exc:
            print("DHT11: leitura indisponível", exc)
        last_sensor = time.ticks_ms()
    time.sleep(0.1)
