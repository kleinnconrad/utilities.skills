# Firmware

## Contents
- [Structure](#structure)
- [Log format](#log-format)
- [Decisions and their reasons](#decisions-and-their-reasons)
- [Faults that a compiler does not find](#faults-that-a-compiler-does-not-find)
- [GPS commands](#gps-commands)
- [Rpm with the pulse counter](#rpm-with-the-pulse-counter)
- [GPS rate and baud rate](#gps-rate-and-baud-rate)
- [Changing or adding a sensor](#changing-or-adding-a-sensor)
- [Building](#building)

## Structure

| Task | When | Why it does not block |
|:---|:---|:---|
| Read GPS bytes | Every pass of the loop, until a new speed value is complete | Buffer of 1024 bytes, more than a second of data |
| Set up the GPS | In steps while the loop runs | Each step only waits for its time, then checks the result |
| Temperatures | Every 800 ms: read the last conversion, start the next | A conversion takes 750 ms and runs in the sensor |
| Rpm | Once per record: difference of the pulse counter | Counted in hardware |
| Write a line | Every 100 ms | File stays open, written to the card once per second |
| Search for the SD card | Every 2 s, only while there is none | It blocks for a moment, which costs nothing as long as nothing can be written |

Writing to the card once per second (`fsync`) limits the loss when the power goes off. Nobody shuts down an RC car properly.

## Log format

One file per start: `/log_0001.jsonl`, `/log_0002.jsonl`, ... One JSON object per line:

```json
{"ts":152500,"rpm":8040,"t_m":41.3,"t_e":36.8,"lat":52.520008,"lng":13.404954,"spd":27.45,"sat":9,"hdop":1.1,"utc":"2026-05-18T14:47:28.20"}
```

| Field | Unit | Missing |
|:---|:---|:---|
| `ts` | ms since the start | never |
| `rpm` | 1/min of the shaft with the magnet | 0 means standing, or no signal from the sensor |
| `t_m`, `t_e` | °C motor, ESC | `null` |
| `lat`, `lng`, `spd` | degrees, km/h | `null`, also if the last value is older than 2.5 GPS periods (0.5 s at 5 Hz) |
| `sat`, `hdop` | number of satellites, accuracy of the geometry (below 2 is good) | `null` |
| `utc` | date and time from the GPS | `null` until the first fix |

A cut-off last line is normal. JSON lines survive it, the rest of the file stays readable.

## Decisions and their reasons

| First version (embedded.rc.telemetry) | Better | Reason |
|:---|:---|:---|
| Missing GPS data as 0.0 | `null` | 0 km/h and "no data" looked the same |
| One file for all sessions, `.csv` with JSON inside | One `.jsonl` file per start | Sessions can be told apart |
| GPS at 1 Hz | 5 Hz (up to 10), checked at the start | At 130 km/h the car drives 36 m in one second |
| File opened and closed for each record | Stays open, `fsync` each second, errors are noticed | Less waiting for the card. `File.println()` can report success for a card that is gone |
| One record per 500 ms, whatever the GPS does | Twice the GPS rate | Every GPS value gets into the log, also the one that is the top speed |
| Temperature by order on the bus | By address | Motor and ESC cannot be swapped |
| SD card only searched at the start | Searched again every 2 s | A loose card does not cost the session |
| Old counter driver `driver/pcnt.h` | `driver/pulse_cnt.h` | The old one is marked as outdated and will be removed |
| Hall sensor on GPIO 2 | GPIO 27 | GPIO 2 disturbs start and upload |

## Faults that a compiler does not find

Check your firmware against this list before you hand it over:

- **GPS lost for the whole run.** The ESP32 changes its baud rate, but the module did not follow (copy, not ready yet). Check that correct RMC
  sentences arrive, otherwise go back to 9,600 baud and try again.
- **Rpm too high after a delay.** Count and time are read at different moments. Take both directly after each other, the time in microseconds.
- **Lost card not noticed.** `File.println()` can report success for a card that is gone. `File.flush()` returns nothing either.
  Open the file with the POSIX functions `open`, `write` and `fsync` (path `/sd/...`) and check their results.
- **Peaks skipped.** GPS and log run at the same rate without being synchronised. Log twice as often, and do not read further GPS data until a new
  speed has been logged.
- **Old values repeated.** Treat a GPS value as missing when it is older than 2.5 periods.
- **Temperature read too early.** The 750 ms of a conversion start after the request, not at the beginning of the loop.
- **Wrong pins for the GPS.** Always pass both pins to `Serial2.begin`. Since version 3 of the ESP32 package the default is GPIO 4 and 25, and 4 is the pin of the temperature probes.
- **Own types.** Define a `struct` or `enum` before the first function: the Arduino build puts the declarations of all functions there.
- **Counter not extended.** Without `accum_count` and a watch point at the limit, the rpm jumps at each overflow.

## GPS commands

u-blox frame: `B5 62`, class, id, length (2 bytes, low byte first), payload, 2 check bytes. Check bytes over class to payload: a = a + byte, then
b = b + a, each modulo 256.

| Command | Class, id | Payload (hexadecimal) |
|:---|:---|:---|
| Switch a sentence off (CFG-MSG) | 06 01 | F0, number, 00. Numbers: GLL 01, GSA 02, GSV 03, VTG 05 |
| Baud rate (CFG-PRT), 20 bytes | 06 00 | 01 00 00 00, D0 08 00 00, baud rate (4 bytes, low byte first), 07 00, 03 00, 00 00 00 00 |
| Rate (CFG-RATE), 6 bytes | 06 08 | Period in ms (2 bytes, low byte first), 01 00, 01 00 |
| Motion model car (CFG-NAV5), 36 bytes | 06 24 | 01 00 04, then zeros |

Order: switch the sentences off and set the baud rate at 9,600 baud, wait 200 ms, change the baud rate of the ESP32, wait 100 ms, set rate and motion
model, wait 3 s, count the correct RMC sentences. They also arrive without a fix: with TinyGPSPlus, `gps.date.isUpdated()` is true after each of them. None: back to
9,600 baud. Fewer than 70 % of the expected number: the module ignores the rate, say so in the message.

## Rpm with the pulse counter

rpm = pulses x 60,000 / interval in ms / pulses per revolution.

- The smallest step is 60,000 / time / pulses per revolution: 300 rpm over 200 ms with one magnet, 120 rpm over 500 ms. The firmware therefore
  should take the rpm over two records of 100 ms. Two magnets halve the step.
- Take the time together with the count. If the card delays a record, both grow and the rpm stays right.
- The glitch filter of the hardware ignores pulses up to about 12.7 µs. At 30,000 rpm a magnet gives pulses of about 300 µs, so the largest filter
  is safe.
- The driver adds up overflows only with `accum_count` and a watch point at the limit. Without them the rpm jumps every 30,000 pulses.
- For very low speeds (below about 1,000 rpm) measure the time between two pulses instead.

## GPS rate and baud rate

More positions per second need a higher baud rate, otherwise sentences are cut and the values freeze or jump.

| Rate | All sentences (about 480 bytes) | Only RMC and GGA (about 150 bytes) |
|---:|:---|:---|
| 1 Hz | 9,600 is enough | 9,600 |
| 5 Hz | 38,400 | 9,600 just fits (78 %), without reserve: better 19,200 or more |
| 10 Hz | 115,200 | 38,400 |

The firmware switches off GLL, GSA, GSV and VTG, changes the baud rate (UBX-CFG-PRT), the rate (UBX-CFG-RATE) and the motion model to "car"
(UBX-CFG-NAV5). These commands are for u-blox 6, 7 and 8. Copies with a u-blox label often ignore them. Check in the log how
many different GPS values per second really arrive.

The firmware should check the result: after about 5 seconds the serial monitor shows `GPS: ok at 38400 baud, 5.0 values per second`. If nothing readable
arrives, it goes back to 9,600 baud, tries three times, and then keeps the slow rate instead of losing the GPS. If the module restarts while driving
(loose plug), the setup starts again after 3 seconds without data. After a change of the baud rate disconnect the power once.

## Changing or adding a sensor

- Keep the rule: start a measurement, come back later, never wait.
- Give it a field with a unit in this table, and `null` for "no value". Remove the error values of the sensor in the evaluation.
- Voltage of the battery: two resistors to a pin of ADC1 (GPIO 32 to 39), at most 3.1 V at the pin with a full battery. Very useful next to speed.
- Motor temperature above 125 °C or faster: thermocouple with MAX31855 on the SPI bus with its own chip select.
- Radio transmission: an earlier version of the project sent the data by LTE and was given up because of delays and lost connections. If live
  data is wanted, keep the card as the main log.

## Building

The user installs once, in the Arduino IDE or with arduino-cli: the board package "esp32" by Espressif (3.x), and the libraries TinyGPSPlus (Mikal
Hart), OneWire (Paul Stoffregen) and DallasTemperature (Miles Burton). Board: "ESP32 Dev Module" (`esp32:esp32:esp32`). If the upload stops at
"Connecting...", hold the BOOT button.
