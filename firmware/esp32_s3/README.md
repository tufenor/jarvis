# Firmware do ESP32-S3

## Primeiro teste

Use `diagnostico/diagnostico.ino` para confirmar a placa antes de ligar sensores.

- placa: ESP32-S3 DevKitC-1 N16R8
- porta detectada no Tufenor: COM6 (USB-Enhanced-SERIAL CH343)
- monitor serial: 115200 baud

O teste deve mostrar `JARVIS ESP32-S3 ONLINE`, `LED ON` e `LED OFF`.

Depois desse teste entram, um por vez, DHT11, PIR, LCD, RFID, buzzer, PCA9685 e servo.
