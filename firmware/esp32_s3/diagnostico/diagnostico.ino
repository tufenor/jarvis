// JARVIS - diagnóstico inicial do ESP32-S3 DevKitC-1
// Primeiro teste: alimentação, USB serial e LED.

#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  delay(1200);
  Serial.println();
  Serial.println("JARVIS ESP32-S3 ONLINE");
  Serial.println("Diagnostico: USB serial e GPIO");
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.println("LED ON");
  delay(500);
  digitalWrite(LED_BUILTIN, LOW);
  Serial.println("LED OFF");
  delay(500);
}
