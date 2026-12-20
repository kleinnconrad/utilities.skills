---
name: building-esp32-rc-telemetry
description: Builds an offline telemetry logger for an RC car with an ESP32 - motor and ESC temperature (DS18B20), shaft rpm (Hall sensor and magnet), speed and position (u-blox GPS) and a microSD card - from wiring and firmware to bench tests, installation in the car and evaluation of the logs. Use whenever someone wants to log or measure data on an RC car, boat or other small vehicle with an ESP32 or Arduino, mentions telemetry, data logger, NEO-6M or NEO-7M, PCNT, Hall sensor rpm or DS18B20 in that context, has a sensor that shows -127, 85 or no GPS fix, or has a telemetry log to analyse. Not for choosing setup values from the results (use setting-up-rc-speedruns) or for designing the case as CAD (use designing-rc-car-parts).
license: MIT
compatibility: The scripts need Python 3.12 or newer. analyze_log.py also needs pandas, numpy and matplotlib. Compiling needs arduino-cli or the Arduino IDE with the ESP32 package 3.x.
---

# Building ESP32 RC telemetry

A logger is only worth its weight if its numbers can be trusted afterwards. Most problems are not in the code: a magnet
that flies off, a supply that drops when the servo moves, a GPS that is too slow for the peak, a missing value that was
stored as 0.

The design comes from one build (ESP32, two DS18B20, A3144, NEO-7M, microSD; Carten T410R). Its logger ran for 180 seconds
in the standing car. There is no documented test while driving, and the firmware in this skill is a further development that
has been compiled and checked with simulated data, but not yet run on hardware. Say this, and insist on the bench test.

## Principles

**Test each part alone, then together, then in the car.** With five parts on three buses, a fault in the complete build can
be anywhere.

**A missing value is `null`, never 0.** 0 km/h and "no GPS" must not look the same in the log.

**Nothing in the loop may wait.** One blocking call (temperature conversion, SD card, `delay`) loses GPS data. Pulses are
counted in hardware.

**The car comes first.** The logger shares the supply of the receiver and the servo. If it pulls the voltage down, the car
is out of control. A logger that fails must never take the car with it.

**Offline by default.** A log on the card has no gaps and no delay, and needs no second radio next to the receiver.

## Workflow

```
- [ ] 1. Clarify: which questions should the data answer, which parts exist, which car
- [ ] 2. Check the design with telemetry_calc.py
- [ ] 3. Wiring: pin table, supply, checks before the first power-on
- [ ] 4. Component test on the bench (assets/component_test)
- [ ] 5. Logger firmware (assets/telemetry), compile it before handing it over
- [ ] 6. Bench run, then standing in the car, then a slow drive
- [ ] 7. Evaluate with analyze_log.py
```

1. **Clarify.** Ask for the internal ratio (shaft to wheel) and the tyre diameter: without them the rpm gives no speed. Check whether
   the user's numbers fit together, for example shaft speed, ratio and top speed. "Top speed" needs a fast GPS or the rpm. "Is the gearing right" needs motor temperature and rpm. Leave out
   sensors that answer no question. If the parts differ from the list above, adapt the firmware instead of making the
   user buy others.
2. **Design.** Get the largest shaft speed from the gearing (skill designing-rc-car-parts, `gearing.py`, full charge) and run
   `telemetry_calc.py`. It shows whether the rpm steps, the GPS rate, the baud rate and the magnet fit.
3. **Wiring.** Read [references/hardware.md](references/hardware.md) before you give a pin table or a supply: some pins stop
   the ESP32 from starting, and the A3144 is not specified for 3.3 V.
4. **Component test.** One sketch, one letter per part. It prints the addresses of the temperature probes for `config.h`.
5. **Firmware.** Copy `assets/telemetry` and change `config.h`. For other sensors or rates read
   [references/firmware.md](references/firmware.md). Compile it:
   `arduino-cli compile --fqbn esp32:esp32:esp32 telemetry` (the first time takes minutes: run it in the background). If no compiler is available, say that it was not compiled.
   Uploading to the board is the user's step, unless they ask you to do it.
6. **Tests.** Steps, expected results and faults: [references/testing.md](references/testing.md).
7. **Evaluate.** Give the user a copy of `analyze_log.py` if they want to run it themselves. Never read values straight from the raw log: it contains error values that look like data.

## Scripts

They are in the folder `scripts` of this skill (`${CLAUDE_SKILL_DIR}/scripts`). Run them with `python`.
If a package is missing, tell the user which one and point to the README of the plugin. Do not
install anything without asking.

| Script | Purpose |
|:---|:---|
| `telemetry_calc.py --max-rpm 30000 --interval-ms 100 --gps-hz 5 --module NEO-6M --baud 38400 --top-speed 130` | Checks the design: rpm steps, pulse length, GPS rate and baud rate, forces on the magnet, file size |
| `analyze_log.py log_0001.jsonl --internal 2.47 --tyre 64 --out results` | Removes error values, finds sessions, top speed, sprint times, temperatures, compares rpm and GPS, draws a chart |

`analyze_log.py` reads the logs of this firmware and those of the original project (one file for all sessions, zeros for
missing GPS data).

## What the numbers can and cannot say

- **Which value is the top speed?** The one that was held for a full second, not the highest single value. `analyze_log.py` prints
  both. Drive in both directions and take the mean, because of wind and slope.
- **Top speed from GPS:** at 1 Hz and 130 km/h there are 36 m between two values, so a peak of two seconds may fall between
  them. Report the rate next to the value. A single high value without neighbours is an error, not a record.
- **Speed from rpm:** fast and fine, but it is the speed of the wheels. It is too high with wheelspin, and wrong if the tyre
  diameter is wrong.
- **Both together** show slip and check each other. If the ratio is constant but not near 1, a constant is wrong: tyre
  diameter, internal ratio or pulses per revolution.
- **Temperature:** a DS18B20 on the case lags behind by many seconds, and the case of the motor is cooler than the winding. The
  maximum often comes after the run. Keep logging for one or two minutes.

## Privacy

The log contains positions and times: where the user lives and drives. `analyze_log.py` leaves them out of its table unless
`--position` is given. Remind the user before a log is published, for example in a repository.
