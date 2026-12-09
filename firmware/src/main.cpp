#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include <Wire.h>
#include "secrets.h"
#include "page.h"
#include "icons.h"

#define HMC5883L_ADDR 0x1E
const int batteryPin = 35; // GPIO 35 за делителот на напон

WebServer server(80);

void initHMC5883L() {
  Wire.beginTransmission(HMC5883L_ADDR);
  Wire.write(0x00);
  Wire.write(0x70);
  Wire.endTransmission();

  Wire.beginTransmission(HMC5883L_ADDR);
  Wire.write(0x01);
  Wire.write(0x20);
  Wire.endTransmission();

  Wire.beginTransmission(HMC5883L_ADDR);
  Wire.write(0x02);
  Wire.write(0x00);
  Wire.endTransmission();
}

float getBatteryVoltage() {
  int rawValue = analogRead(batteryPin);
  // ADC референтен напон 3.3V, 12-bit (0-4095)
  // Напонот е преполовен со 10k/10k делителот, па го множиме со 2.0
  float pinVoltage = (rawValue / 4095.0) * 3.3;
  float batteryVoltage = pinVoltage * 2.0;
  return batteryVoltage;
}

int getBatteryPercentage(float voltage) {
  if (voltage >= 4.2) return 100;
  if (voltage <= 3.2) return 0;
  return (int)((voltage - 3.2) / (4.2 - 3.2) * 100.0);
}

void handleData() {
  int16_t x = 0, y = 0, z = 0;

  Wire.beginTransmission(HMC5883L_ADDR);
  Wire.write(0x03);
  Wire.endTransmission(false);
  Wire.requestFrom(HMC5883L_ADDR, 6);

  if (Wire.available() == 6) {
    x = (int16_t)(Wire.read() << 8 | Wire.read());
    z = (int16_t)(Wire.read() << 8 | Wire.read());
    y = (int16_t)(Wire.read() << 8 | Wire.read());
  }

  float heading = atan2((float)y, (float)x);
  if (heading < 0) heading += 2 * PI;
  int headingDegrees = heading * 180 / M_PI;

  // Пресметка за батерија
  float vBat = getBatteryVoltage();
  int pct = getBatteryPercentage(vBat);
  int mah = (int)((pct / 100.0) * 450.0);

  // JSON Одговор
  String json = "{";
  json += "\"x\":" + String(x) + ",";
  json += "\"y\":" + String(y) + ",";
  json += "\"z\":" + String(z) + ",";
  json += "\"heading\":" + String(headingDegrees) + ",";
  json += "\"battery_pct\":" + String(pct) + ",";
  json += "\"battery_mah\":" + String(mah) + ",";
  json += "\"battery_volts\":" + String(vBat, 2);
  json += "}";

  // the GY-271 app is served from the home PC (another origin), so it may read this
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Private-Network", "true");
  server.send(200, "application/json", json);
}

// Prvo hotspotot 10 s, pa doma 10 s, naizmenicno dodeka ne se povrze.
// (WiFiMulti go bira najsilniot signal, a ne hotspotot prv, zatoa e ovaka.)
void connectWiFi() {
  const char* ssids[] = {HOTSPOT_SSID, HOME_SSID};
  const char* passes[] = {HOTSPOT_PASS, HOME_PASS};
  for (int n = 0; WiFi.status() != WL_CONNECTED; n = 1 - n) {
    Serial.print("\nProbuvam: ");
    Serial.println(ssids[n]);
    WiFi.disconnect();
    WiFi.begin(ssids[n], passes[n]);
    for (int i = 0; i < 20 && WiFi.status() != WL_CONNECTED; i++) {
      delay(500);
      Serial.print(".");
    }
  }

  Serial.println("\n--- Wi-Fi E POVRZANO ---");
  Serial.print("Mreza: ");
  Serial.println(WiFi.SSID());
  Serial.print("IP Adresa: ");
  Serial.println(WiFi.localIP());

  // vo aplikacijata moze da se vnese gy271.local namesto IP
  MDNS.end();
  if (MDNS.begin("gy271")) MDNS.addService("http", "tcp", 80);
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  analogReadResolution(12);
  Wire.begin(21, 22);
  initHMC5883L();

  WiFi.mode(WIFI_STA);
  connectWiFi();

  server.on("/data", handleData);
  server.on("/", [] { server.send_P(200, "text/html; charset=utf-8", PAGE_HTML); });
  server.on("/manifest.json", [] { server.send_P(200, "application/manifest+json", MANIFEST_JSON); });
  server.on("/sw.js", [] { server.send_P(200, "text/javascript", SW_JS); });
  server.on("/icon-192.png", [] { server.send_P(200, "image/png", (const char*)ICON192, ICON192_LEN); });
  server.on("/icon-512.png", [] { server.send_P(200, "image/png", (const char*)ICON512, ICON512_LEN); });
  server.begin();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {  // mrezata padna: pak prvo hotspotot, pa doma
    Serial.println("\nWi-Fi se izgubi, povtorno povrzuvanje...");
    connectWiFi();
  }
  server.handleClient();
}