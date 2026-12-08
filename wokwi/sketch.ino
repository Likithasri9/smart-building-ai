// Smart Building AI - ESP32 room node (Wokwi simulation)
// Sensors: DHT22 (temp/humidity), LDR (light), gas sensor used as MQ135 CO2/gas PROXY, PIR (motion)
// Actuators: 2 relay modules (lights, HVAC). Sampling: 1 sample per minute.
#include <WiFi.h>
#include <HTTPClient.h>
#include "DHT.h"

#define DHT_PIN 15
#define LDR_PIN 34
#define GAS_PIN 35
#define PIR_PIN 27
#define RELAY_LIGHT 26
#define RELAY_HVAC 25

// ---- configuration ----
const bool USE_WIFI = false;   // false: log CSV to Serial only (copy into data/raw). true: POST to the backend
const char* API_BASE = "https://YOUR-BACKEND-URL";  // set after YOU deploy the backend (no localhost in Wokwi free)
const char* ROOM_ID = "101";
const char* DEVICE_KEY = "";   // must match DEVICE_API_KEY in backend/.env if you set one
const unsigned long SAMPLE_MS = 60000;  // one-minute sampling (set 2000 to demo faster)

DHT dht(DHT_PIN, DHT22);
unsigned long lastSample = 0, minuteCounter = 0;
bool lightOn = true, hvacOn = true;   // fail-safe default: ON until the controller says otherwise

void setRelays(bool l, bool h) {
  lightOn = l; hvacOn = h;
  digitalWrite(RELAY_LIGHT, l ? HIGH : LOW);   // active-HIGH relay modules
  digitalWrite(RELAY_HVAC, h ? HIGH : LOW);
  Serial.printf("RELAY,light=%d,hvac=%d\n", l, h);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIR_PIN, INPUT);
  pinMode(RELAY_LIGHT, OUTPUT); pinMode(RELAY_HVAC, OUTPUT);
  dht.begin();
  setRelays(true, true);
  if (USE_WIFI) {
    WiFi.begin("Wokwi-GUEST", "", 6);
    while (WiFi.status() != WL_CONNECTED) { delay(250); }
  }
  Serial.println("minute,temperature_c,humidity_pct,ldr_raw,gas_raw,pir,relay_light,relay_hvac");
}

bool pollRelays() {   // backend decides relay state via the 10-minute vacancy rule
  HTTPClient http;
  http.begin(String(API_BASE) + "/api/relays/" + ROOM_ID);
  int code = http.GET();
  if (code != 200) { http.end(); return false; }
  String b = http.getString(); http.end();
  bool l = b.indexOf("\"light\":true") >= 0, h = b.indexOf("\"hvac\":true") >= 0;
  if (l != lightOn || h != hvacOn) setRelays(l, h);
  return true;
}

void loop() {
  if (millis() - lastSample < SAMPLE_MS && lastSample != 0) return;
  lastSample = millis(); minuteCounter++;
  float t = dht.readTemperature(), h = dht.readHumidity();   // NaN when the read fails -> sent as empty (backend handles it)
  int ldr = analogRead(LDR_PIN), gas = analogRead(GAS_PIN);
  int pir = digitalRead(PIR_PIN);
  Serial.printf("%lu,%s,%s,%d,%d,%d,%d,%d\n", minuteCounter,
                isnan(t) ? "" : String(t, 1).c_str(), isnan(h) ? "" : String(h, 1).c_str(),
                ldr, gas, pir, lightOn, hvacOn);
  if (USE_WIFI && WiFi.status() == WL_CONNECTED) {
    HTTPClient http; http.begin(String(API_BASE) + "/api/sensors/readings");
    http.addHeader("Content-Type", "application/json");
    if (strlen(DEVICE_KEY)) http.addHeader("X-API-Key", DEVICE_KEY);
    String body = "{\"room_id\":" + String(ROOM_ID) + ",\"source\":\"wokwi\"";
    if (!isnan(t)) body += ",\"temperature\":" + String(t, 1);
    if (!isnan(h)) body += ",\"humidity\":" + String(h, 1);
    body += ",\"ldr_raw\":" + String(ldr) + ",\"gas_raw\":" + String(gas) + ",\"pir\":" + String(pir) + "}";
    http.POST(body); http.end();
    pollRelays();
  }
}
