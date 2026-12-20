// Tests each part of the telemetry logger on its own. Upload it before the logger.
// Serial monitor at 115200 baud, then type one letter: t temperature, h hall sensor, s SD card, g GPS, b LED
// Pins as in telemetry/config.h: change them in both files.
#include <DallasTemperature.h>
#include <HardwareSerial.h>
#include <OneWire.h>
#include <SD.h>
#include <SPI.h>

const int PIN_SD_CS = 5, PIN_ONE_WIRE = 4, PIN_HALL = 27, PIN_GPS_RX = 16, PIN_GPS_TX = 17, PIN_LED = 2;

OneWire oneWire(PIN_ONE_WIRE);
DallasTemperature probes(&oneWire);
HardwareSerial gpsSerial(2);
volatile uint32_t pulses = 0;
char mode = 0;

void IRAM_ATTR onPulse() { pulses = pulses + 1; }

void help() { Serial.println("\nt temperature | h hall sensor | s SD card | g GPS | b LED"); }

void temperature() {
  probes.begin();
  const int n = probes.getDeviceCount();
  Serial.printf("%d probes. Expected 2. None: check the 4.7 kOhm resistor and the wiring\n", n);
  probes.requestTemperatures();
  for (int i = 0; i < n; i++) {
    DeviceAddress a;
    if (!probes.getAddress(a, i)) continue;
    Serial.printf("probe %d: %.1f C, for config.h: {", i, probes.getTempC(a));
    for (int k = 0; k < 8; k++) Serial.printf("0x%02X%s", a[k], k < 7 ? ", " : "}\n");
  }
  Serial.println("warm one probe in your hand: its address belongs to the place where you mount it");
}

void sdCard() {
  SD.end();
  if (!SD.begin(PIN_SD_CS)) {
    Serial.println("FAIL: no card. FAT32? 32 GB or less? wiring? supply?");
    return;
  }
  uint32_t longest = 0;
  File f = SD.open("/test.txt", FILE_WRITE);
  for (int i = 0; f && i < 200; i++) {
    const uint32_t t = millis();
    f.println("0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789");
    if (i % 5 == 4) f.flush();
    longest = max(longest, (uint32_t)(millis() - t));
  }
  if (f) f.close();
  f = SD.open("/test.txt");
  Serial.printf("%s: %u bytes read back, longest write %u ms (more than 200 ms: use another card)\n",
                f && f.size() == 200 * 102 ? "ok" : "FAIL", f ? (unsigned)f.size() : 0, (unsigned)longest);
  if (f) f.close();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_HALL, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_HALL), onPulse, FALLING);
  gpsSerial.begin(9600, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  help();
}

void loop() {
  static uint32_t last = 0, seen = 0;
  if (Serial.available()) {
    const char c = Serial.read();
    if (c < ' ') return;
    mode = c;
    seen = pulses;
    if (c == 't') temperature();
    else if (c == 's') sdCard();
    else if (c == 'h') Serial.printf("level now %s. Move the magnet past: exactly 1 pulse each time. No pulse: turn the magnet over\n", digitalRead(PIN_HALL) ? "high" : "low");
    else if (c == 'g') Serial.println("text with $G.. expected. Nothing: swap RX and TX. Signs: wrong baud rate (9600, or 38400 after the logger ran)");
    else if (c == 'b') Serial.println("the LED blinks, if the board has one on GPIO 2");
    else help();
  }
  if (mode == 'g') {
    while (gpsSerial.available()) Serial.write(gpsSerial.read());
  } else if (mode == 'h' && pulses != seen && millis() - last > 300) {
    Serial.printf("%u pulses\n", (unsigned)(pulses - seen));
    seen = pulses;
    last = millis();
  } else if (mode == 'b') {
    digitalWrite(PIN_LED, (millis() / 500) % 2);
  }
}
