// Offline telemetry logger for an RC car: motor and ESC temperature, shaft rpm, GPS speed. ESP32 with Arduino core 3.x.
// Libraries: TinyGPSPlus, OneWire, DallasTemperature. Settings: config.h
// Based on embedded.rc.telemetry (MIT license).
//
// Each start writes a new file /log_0001.jsonl with one JSON object per line. A value that is not available is null,
// never 0: "no GPS" must not look like "standing still".
#include <DallasTemperature.h>
#include <HardwareSerial.h>
#include <OneWire.h>
#include <SD.h>
#include <SPI.h>
#include <TinyGPS++.h>
#include <driver/pulse_cnt.h>
#include <fcntl.h>
#include <unistd.h>

#include "config.h"

OneWire oneWire(PIN_ONE_WIRE);
DallasTemperature probes(&oneWire);
TinyGPSPlus gps;
HardwareSerial gpsSerial(2);
pcnt_unit_handle_t counter = nullptr;
int logFile = -1;                                   // file on the card, -1 = none

float tempMotor = NAN, tempEsc = NAN;
uint32_t lastLog = 0, lastFlush = 0, lastTemp = 0, lastSdTry = 0;

// ---------------------------------------------------------------- GPS
// The module starts with 1 position per second at 9600 baud. It is switched to GPS_RATE_HZ at GPS_BAUD, then the result is
// checked. If nothing readable arrives at GPS_BAUD (copy that ignores the command, module not ready yet), the logger goes
// back to 9600 baud and tries again, instead of losing the GPS for the whole run. All steps run without waiting.
enum GpsState { GPS_CONFIGURE, GPS_SWITCH, GPS_RATE, GPS_CHECK, GPS_CHECK_SLOW, GPS_RUN };
GpsState gpsState = GPS_CONFIGURE;
uint32_t gpsSince = 0;                              // start of the current state
uint32_t gpsWait = 1000;                            // the module needs a moment after power-on
uint32_t gpsMessages = 0;                           // RMC sentences with a correct checksum, also without a fix
uint32_t gpsMark = 0;
int gpsTries = 0;
uint32_t lastRmc = 0, lastSpeed = 0;
uint32_t speedPeriod = 1000;                        // ms between the last two speed values
bool speedWaiting = false;                          // a new speed value that is not in the log yet

// u-blox command with checksum (UBX protocol)
void sendUbx(uint8_t cls, uint8_t id, const uint8_t *payload, uint16_t len) {
  const uint8_t head[4] = {cls, id, (uint8_t)(len & 0xFF), (uint8_t)(len >> 8)};
  uint8_t a = 0, b = 0;
  for (int i = 0; i < 4; i++) { a += head[i]; b += a; }
  for (int i = 0; i < len; i++) { a += payload[i]; b += a; }
  gpsSerial.write(0xB5);
  gpsSerial.write(0x62);
  gpsSerial.write(head, 4);
  gpsSerial.write(payload, len);
  gpsSerial.write(a);
  gpsSerial.write(b);
}

void sendRate() {
  const uint16_t ms = 1000 / GPS_RATE_HZ;
  const uint8_t rate[6] = {(uint8_t)ms, (uint8_t)(ms >> 8), 1, 0, 1, 0};
  sendUbx(0x06, 0x08, rate, 6);                     // CFG-RATE
  const uint8_t nav[36] = {0x01, 0x00, 4};          // only the motion model is changed: 4 = car
  sendUbx(0x06, 0x24, nav, 36);                     // CFG-NAV5
}

void setGpsState(GpsState next, uint32_t wait) {
  gpsState = next;
  gpsSince = millis();
  gpsWait = wait;
  gpsMark = gpsMessages;
}

void updateGpsSetup() {
  const uint32_t passed = millis() - gpsSince;
  if (gpsState == GPS_RUN) {
    if (millis() - lastRmc > 3000) {                // loose plug or restart of the module: it is back at 9600 baud
      Serial.println("GPS: no data, starting again");
      gpsTries = 0;
      gpsSerial.updateBaudRate(9600);
      setGpsState(GPS_CONFIGURE, 500);
    }
    return;
  }
  if (passed < gpsWait) return;
  const uint32_t received = gpsMessages - gpsMark;
  switch (gpsState) {
    case GPS_CONFIGURE: {
      gpsTries++;
      const uint8_t off[] = {0x01, 0x02, 0x03, 0x05};   // GLL, GSA, GSV, VTG: not needed
      for (uint8_t id : off) {
        const uint8_t msg[3] = {0xF0, id, 0};
        sendUbx(0x06, 0x01, msg, 3);                // CFG-MSG
      }
      const uint8_t prt[20] = {1, 0, 0, 0, 0xD0, 0x08, 0, 0, (uint8_t)GPS_BAUD, (uint8_t)(GPS_BAUD >> 8),
                               (uint8_t)(GPS_BAUD >> 16), (uint8_t)(GPS_BAUD >> 24), 0x07, 0, 0x03, 0, 0, 0, 0, 0};
      sendUbx(0x06, 0x00, prt, 20);                 // CFG-PRT: UART 1, 8N1, new baud rate
      setGpsState(GPS_SWITCH, 200);                 // 72 bytes at 9600 baud need 75 ms
      break;
    }
    case GPS_SWITCH:
      gpsSerial.updateBaudRate(GPS_BAUD);
      setGpsState(GPS_RATE, 100);
      break;
    case GPS_RATE:
      sendRate();
      setGpsState(GPS_CHECK, 3000);
      break;
    case GPS_CHECK:
      if (received > 0) {
        Serial.printf("GPS: ok at %lu baud, %.1f values per second%s\n", (unsigned long)GPS_BAUD, received * 1000.0f / passed,
                      received * 1000.0f / passed < GPS_RATE_HZ * 0.7f ? " - SLOWER THAN SET, the module ignores the rate" : "");
        setGpsState(GPS_RUN, 0);
      } else {
        gpsSerial.updateBaudRate(9600);
        setGpsState(GPS_CHECK_SLOW, 2500);
      }
      break;
    case GPS_CHECK_SLOW:
      if (received > 0 && gpsTries >= 3) {
        sendRate();                                 // perhaps it accepts at least the rate
        Serial.println("GPS: the module stays at 9600 baud. Is its RX connected to PIN_GPS_TX? Expect a low rate");
        setGpsState(GPS_RUN, 0);
      } else {
        if (received == 0) Serial.println("GPS: no data. Wiring (TX and RX swapped?), supply?");
        setGpsState(GPS_CONFIGURE, 0);
      }
      break;
    default:
      break;
  }
}

// Reads until a new speed value is complete. The rest stays in the buffer (1024 bytes, more than 1 s) until the value has
// been logged, so a slow card cannot swallow the one value that is the top speed.
void readGps() {
  while (!speedWaiting && gpsSerial.available()) {
    if (!gps.encode(gpsSerial.read())) continue;    // true at the end of a correct sentence
    const uint32_t now = millis();
    if (gps.date.isUpdated()) {                     // only RMC carries the date
      gps.date.value();                             // reading it clears isUpdated
      gpsMessages++;
      lastRmc = now;
    }
    if (gps.speed.isUpdated()) {
      gps.speed.value();
      if (now - lastSpeed < 2000) speedPeriod = now - lastSpeed;   // not the pause after a loss of the GPS
      lastSpeed = now;
      speedWaiting = true;
    }
  }
}

// ---------------------------------------------------------------- rpm
// The pulse counter works in hardware. An interrupt per pulse would compete with the SD card and the GPS.
int rpmCount[RPM_WINDOW];
uint32_t rpmTime[RPM_WINDOW];
int rpmIndex = 0;

void setupCounter() {
  pcnt_unit_config_t unit = {};
  unit.low_limit = -1;
  unit.high_limit = 30000;
  unit.flags.accum_count = 1;                       // the driver adds the overflows up
  ESP_ERROR_CHECK(pcnt_new_unit(&unit, &counter));
  pcnt_glitch_filter_config_t filter = {};
  filter.max_glitch_ns = GLITCH_NS;
  ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(counter, &filter));
  pcnt_chan_config_t chan = {};
  chan.edge_gpio_num = PIN_HALL;
  chan.level_gpio_num = -1;
  pcnt_channel_handle_t channel = nullptr;
  ESP_ERROR_CHECK(pcnt_new_channel(counter, &chan, &channel));
  ESP_ERROR_CHECK(pcnt_channel_set_edge_action(channel, PCNT_CHANNEL_EDGE_ACTION_HOLD, PCNT_CHANNEL_EDGE_ACTION_INCREASE));
  ESP_ERROR_CHECK(pcnt_unit_add_watch_point(counter, 30000));
  pinMode(PIN_HALL, INPUT_PULLUP);                  // after the channel: the driver changes the pin
  ESP_ERROR_CHECK(pcnt_unit_enable(counter));
  ESP_ERROR_CHECK(pcnt_unit_clear_count(counter));
  ESP_ERROR_CHECK(pcnt_unit_start(counter));
}

// Mean rpm over the last RPM_WINDOW records. The time is taken together with the count: if the card or the temperature
// probes delay a record, the count and the time grow together and the rpm stays right.
float readRpm() {
  int count = 0;
  pcnt_unit_get_count(counter, &count);
  const uint32_t time = micros();
  const float rpm = (count - rpmCount[rpmIndex]) * 60e6f / (time - rpmTime[rpmIndex]) / PULSES_PER_REV;
  rpmCount[rpmIndex] = count;
  rpmTime[rpmIndex] = time;
  rpmIndex = (rpmIndex + 1) % RPM_WINDOW;
  return rpm;
}

// ---------------------------------------------------------------- temperature
bool isSet(const uint8_t *address) {
  for (int i = 0; i < 8; i++)
    if (address[i]) return true;
  return false;
}

float readProbe(const uint8_t *address, int index) {
  const float t = isSet(address) ? probes.getTempC(address) : probes.getTempCByIndex(index);
  // -127: no answer. 85: start value, the conversion did not finish (a real 85.0 is lost, its neighbours are not)
  return (t <= -126.0f || t == 85.0f) ? NAN : t;
}

// ---------------------------------------------------------------- SD card
// Written with write() and fsync(), because these report an error. File.println() of the Arduino library can report success
// for a card that is gone, and the rest of the run would be lost without a message.
void openLog() {
  if (!SD.begin(PIN_SD_CS)) return;
  char name[24];
  for (int i = 1; i < 10000; i++) {
    snprintf(name, sizeof(name), "/log_%04d.jsonl", i);
    if (SD.exists(name)) continue;
    char path[32];
    snprintf(path, sizeof(path), "/sd%s", name);
    logFile = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (logFile >= 0) Serial.printf("logging to %s\n", name);
    return;
  }
}

void writeLog(const char *text, size_t length) {
  if (logFile < 0) return;
  bool ok = write(logFile, text, length) == (ssize_t)length;
  if (ok && millis() - lastFlush >= FLUSH_INTERVAL_MS) {
    ok = fsync(logFile) == 0;                       // power can go off at any time: there is no switch-off routine
    lastFlush = millis();
  }
  if (!ok) {
    Serial.println("SD card: writing failed, starting a new file");
    close(logFile);
    logFile = -1;                                   // loop() opens the card again
    lastSdTry = millis();
  }
}

// Adds "key":value or "key":null
void add(char *line, size_t size, const char *key, bool valid, double value, int digits) {
  const size_t used = strlen(line);
  if (valid) snprintf(line + used, size - used, ",\"%s\":%.*f", key, digits, value);
  else snprintf(line + used, size - used, ",\"%s\":null", key);
}

void writeRecord() {
  const float rpm = readRpm();
  // A GPS value that was not renewed for 2.5 periods is not the speed of now
  const uint32_t maxAge = constrain(speedPeriod * 5 / 2, (uint32_t)500, (uint32_t)2500);
  const bool fix = gps.location.isValid() && gps.location.age() < maxAge;
  const bool speed = gps.speed.isValid() && gps.speed.age() < maxAge;
  char line[320];
  snprintf(line, sizeof(line), "{\"ts\":%lu,\"rpm\":%.0f", (unsigned long)millis(), rpm);
  add(line, sizeof(line), "t_m", !isnan(tempMotor), tempMotor, 1);
  add(line, sizeof(line), "t_e", !isnan(tempEsc), tempEsc, 1);
  add(line, sizeof(line), "lat", fix, gps.location.lat(), 6);
  add(line, sizeof(line), "lng", fix, gps.location.lng(), 6);
  add(line, sizeof(line), "spd", speed, gps.speed.kmph(), 2);
  add(line, sizeof(line), "sat", gps.satellites.isValid() && gps.satellites.age() < 2500, gps.satellites.value(), 0);
  add(line, sizeof(line), "hdop", gps.hdop.isValid() && gps.hdop.age() < 2500, gps.hdop.hdop(), 1);
  const size_t used = strlen(line);
  if (gps.date.isValid() && gps.time.isValid() && gps.date.year() > 2020)
    snprintf(line + used, sizeof(line) - used, ",\"utc\":\"%04d-%02d-%02dT%02d:%02d:%02d.%02d\"}\n", gps.date.year(), gps.date.month(),
             gps.date.day(), gps.time.hour(), gps.time.minute(), gps.time.second(), gps.time.centisecond());
  else
    snprintf(line + used, sizeof(line) - used, ",\"utc\":null}\n");
  speedWaiting = false;

  writeLog(line, strlen(line));
  static int skipped = 0;                           // serial monitor: twice per second is enough to read along
  if (++skipped >= 5) {
    skipped = 0;
    Serial.print(line);
  }
}

// ---------------------------------------------------------------- program
void setup() {
  Serial.begin(115200);
  setupCounter();
  gpsSerial.setRxBufferSize(1024);                  // the SD card can block the loop for more than 100 ms
  gpsSerial.begin(9600, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  gpsSince = millis();
  probes.begin();
  probes.setWaitForConversion(false);               // 750 ms at 12 bit: never wait for it
  probes.requestTemperatures();
  lastTemp = millis();
  Serial.printf("temperature probes found: %d\n", probes.getDeviceCount());
  openLog();
  if (logFile < 0) Serial.println("SD card: not found, trying again every 2 s (FAT32? wiring? supply?)");
  lastSdTry = lastLog = millis();
  for (int i = 0; i < RPM_WINDOW; i++) {            // pulses during the start do not count
    pcnt_unit_get_count(counter, &rpmCount[i]);
    rpmTime[i] = micros();
  }
}

void loop() {
  readGps();
  updateGpsSetup();

  if (millis() - lastTemp >= 800) {
    tempMotor = readProbe(PROBE_MOTOR, 0);
    tempEsc = readProbe(PROBE_ESC, 1);
    probes.requestTemperatures();
    lastTemp = millis();                            // after the request: the conversion needs the full 750 ms
  }

  if (logFile < 0 && millis() - lastSdTry >= 2000) {
    SD.end();
    openLog();
    lastSdTry = millis();
  }

  const uint32_t late = millis() - lastLog;
  if (late >= LOG_INTERVAL_MS) {
    lastLog += late < 2 * LOG_INTERVAL_MS ? LOG_INTERVAL_MS : late;   // keep the rhythm, but do not catch up after a long delay
    writeRecord();
  }
}
