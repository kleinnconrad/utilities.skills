---
name: building-esp32-rc-telemetry
description: Builds an offline telemetry logger for an RC car with an ESP32 - motor and ESC temperature (DS18B20), shaft rpm (Hall sensor and magnet), speed and position (u-blox GPS) and a microSD card - from wiring and firmware to bench tests, installation in the car and evaluation of the logs. Use whenever someone wants to log or measure data on an RC car, boat or other small vehicle with an ESP32 or Arduino, mentions telemetry, data logger, NEO-6M or NEO-7M, PCNT, Hall sensor rpm or DS18B20 in that context, has a sensor that shows -127, 85 or no GPS fix, or has a telemetry log to analyse. Not for choosing setup values from the results (use setting-up-rc-speedruns) or for designing the case as CAD (use designing-rc-car-parts).
license: MIT
compatibility: Contains no program files. Claude writes the firmware from the specification; compiling needs arduino-cli or the Arduino IDE with the ESP32 package 3.x.
---

# Building ESP32 RC telemetry

A logger is only worth its weight if its numbers can be trusted afterwards. Most problems are not in the code: a magnet
that flies off, a supply that drops when the servo moves, a GPS that is too slow for the peak, a missing value that was
stored as 0.

The design comes from one build (ESP32, two DS18B20, A3144, NEO-7M, microSD; Carten T410R). Its logger ran for 180 seconds
in the standing car. There is no documented test while driving. The improved design described here was compiled and
checked with simulated data, but has not run on hardware yet. Say this, and insist on the bench test.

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
- [ ] 2. Check the design: rpm steps, GPS rate, baud rate, magnet
- [ ] 3. Wiring: pin table, supply, checks before the first power-on
- [ ] 4. Component test on the bench
- [ ] 5. Logger firmware, compile it before handing it over
- [ ] 6. Bench run, then standing in the car, then a slow drive
- [ ] 7. Evaluate the log
```

1. **Clarify.** Ask for the internal ratio (shaft to wheel) and the tyre diameter: without them the rpm gives no speed. Check whether
   the user's numbers fit together, for example shaft speed, ratio and top speed. "Top speed" needs a fast GPS or the rpm. "Is the gearing right" needs motor temperature and rpm. Leave out
   sensors that answer no question. If the parts differ from the list above, adapt the firmware instead of making the
   user buy others.
2. **Design.** Get the largest shaft speed from the gearing (skill designing-rc-car-parts, at full charge) and
   check the design with [references/calculations.md](references/calculations.md): rpm steps, GPS rate, baud rate and the
   forces on the magnet.
3. **Wiring.** Read [references/hardware.md](references/hardware.md) before you give a pin table or a supply: some pins stop
   the ESP32 from starting, and the A3144 is not specified for 3.3 V.
4. **Component test.** Write one sketch that tests one part per letter typed in the serial monitor. It prints the addresses of
   the temperature probes.
5. **Firmware.** Write it from the specification in [references/firmware.md](references/firmware.md), with all pins and settings
   in one place. Go through its list of faults that a compiler does not find. Compile it for the board "ESP32 Dev Module" (the
   first time takes minutes: run it in the background). If no compiler is available, say that it was not compiled.
   Uploading to the board is the user's step, unless they ask you to do it.
6. **Tests.** Steps, expected results and faults: [references/testing.md](references/testing.md).
7. **Evaluate.** Clean the log first, as described in [references/calculations.md](references/calculations.md). Never read values straight from the raw log: it contains error values that look like data.

## Calculations

This edition contains no program files. Write each calculation as a short script in the user's project or a temporary folder,
**test it first against the known results in the reference**, then use it. Show the user inputs and result. If a package such as
pandas is missing, ask before installing it.

Design check and evaluation of the logs, with known results: [references/calculations.md](references/calculations.md).

## What the numbers can and cannot say

- **Which value is the top speed?** The one that was held for a full second, not the highest single value. Report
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

The log contains positions and times: where the user lives and drives. Leave the positions out of tables and
charts unless the user asks for them. Remind the user before a log is published, for example in a repository.
