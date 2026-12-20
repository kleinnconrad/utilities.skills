// Settings of the telemetry logger. Everything that depends on the car or the wiring is here.
// Values for an ESP32 DevKit (30 pins), NEO-6M or NEO-7M, A3144 and 2 x DS18B20.
#pragma once
#include <Arduino.h>

// ---- CHANGE THIS: addresses of the temperature probes. The component test prints them (letter t).
// With all zeros the order on the bus is used: the logger works, but motor and ESC may be swapped.
const uint8_t PROBE_MOTOR[8] = {0, 0, 0, 0, 0, 0, 0, 0};
const uint8_t PROBE_ESC[8] = {0, 0, 0, 0, 0, 0, 0, 0};

// ---- CHANGE THIS if you use two magnets
const int PULSES_PER_REV = 1;    // magnets on the shaft that trigger the sensor (a counterweight that does not trigger it is not counted)

// ---- Pins. GPIO 0, 2, 5, 12 and 15 decide how the ESP32 starts: avoid them for sensors that can pull them low.
const int PIN_SD_CS = 5;         // SPI bus: MOSI 23, MISO 19, SCK 18
const int PIN_ONE_WIRE = 4;      // both DS18B20 in parallel, one 4.7 kOhm to 3.3 V
const int PIN_HALL = 27;         // open collector, 10 kOhm to 3.3 V
const int PIN_GPS_RX = 16;       // to TX of the GPS module
const int PIN_GPS_TX = 17;       // to RX of the GPS module: needed to raise its rate

// ---- Rates
const int GPS_RATE_HZ = 5;                 // NEO-6M: up to 5, NEO-7M: up to 10
const uint32_t GPS_BAUD = 38400;           // the factory setting 9600 is too slow for 5 Hz
const uint32_t LOG_INTERVAL_MS = 100;      // twice the GPS rate, so that every GPS value gets into the log
const int RPM_WINDOW = 2;                  // rpm over this many records: 2 x 100 ms = steps of 300 rpm with one magnet
const uint32_t FLUSH_INTERVAL_MS = 1000;   // at most about this much is lost when the power goes off
const int GLITCH_NS = 12000;               // shorter pulses are ignored (largest value: about 12.7 us)
