# Hardware

## Contents
- [Parts](#parts)
- [Pin table](#pin-table)
- [Pins to avoid](#pins-to-avoid)
- [Supply](#supply)
- [Hall sensor and magnet](#hall-sensor-and-magnet)
- [Temperature probes](#temperature-probes)
- [GPS](#gps)
- [microSD](#microsd)
- [Installation in the car](#installation-in-the-car)

## Parts

| Part | Used in the project | Remark |
|:---|:---|:---|
| Controller | ESP32 DevKit, 30 pins, on a terminal board | Classic ESP32. S3 and C3 have other pins, the C3 has no pulse counter |
| Temperature | 2 x DS18B20 with cable, adapter with 4.7 kOhm | -55 to 125 °C, ±0.5 °C between -10 and 85 °C |
| Rpm | A3144 Hall sensor, neodymium magnet | See the voltage below |
| GPS | u-blox NEO-7M | 1 Hz from the factory, up to 10 Hz. NEO-6M: up to 5 Hz |
| Memory | microSD module, card up to 32 GB, FAT32 | Larger cards are delivered with exFAT: format them |
| Case | 3D print in PETG or ABS | PLA gets soft at approx. 60 °C |

## Pin table

| Part | Pin of the part | ESP32 | In config.h |
|:---|:---|:---|:---|
| Receiver (BEC) | + | VIN (5V) | |
| | − | GND | |
| GPS | TX | GPIO 16 | `PIN_GPS_RX` |
| | RX | GPIO 17 | `PIN_GPS_TX`, needed to raise the rate |
| microSD | MOSI, MISO, SCK, CS | GPIO 23, 19, 18, 5 | `PIN_SD_CS` |
| DS18B20, both | Data | GPIO 4, with 4.7 kOhm to 3.3 V | `PIN_ONE_WIRE` |
| Hall sensor | Output | GPIO 27 | `PIN_HALL` |
| GPS, DS18B20 | VCC | 3.3 V | |
| microSD | VCC | VIN (5V) or 3.3 V | With a voltage regulator on the module VIN, without one 3.3 V only: see [microSD](#microsd) |
| Hall sensor | VCC | VIN (5V) or 3.3 V | A3144 VIN, a switch made for 3.3 V gets 3.3 V: see [below](#hall-sensor-and-magnet) |
| all | GND | common GND | |

The original build has the Hall sensor on GPIO 2. This works, but the upload fails with "Wrong boot mode detected" while a
magnet holds the sensor, and the board LED hangs on the same pin. GPIO 27 avoids both. For an existing build either move
the wire or set `PIN_HALL = 2` and unplug the sensor for the upload.

## Pins to avoid

- **GPIO 0, 2, 5, 12, 15** are read at the start. A sensor that holds them at the wrong level prevents the start or the upload.
  GPIO 5 as chip select is fine, because the SD module holds it high.
- **GPIO 6 to 11** belong to the flash memory.
- **GPIO 34 to 39** are inputs only and have no internal pull-up.
- **GPIO 16 and 17** are used by the memory on boards with a WROVER module.

## Supply

- BEC of the ESC through a free channel of the receiver to VIN. The regulator of the board makes 3.3 V for everything.
- **Set the BEC to 6.0 V, not 7.4 V**, if the servo allows it. At 250 mA the small regulator turns (7.4 - 3.3) x 0.25 = 1 W into heat,
  at 6.0 V only 0.7 W.
- **Never USB and BEC at the same time,** unless the board separates them. Unplug the plug from the receiver before connecting USB.
- The ESP32 draws short peaks of 250 mA and more at the start. Switch off WiFi and Bluetooth (they are off if the code does not use
  them). A capacitor of 470 µF at VIN helps against drops when the servo moves.
- Check after the installation: full steering back and forth with the logger running. If the ESP32 restarts (a new file appears) or the
  servo twitches, give the logger its own small battery or regulator. Then connect only the GND.

Before the first power-on: measure between 3.3 V and GND (no short circuit), and check plus and minus of each module.

## Hall sensor and magnet

- **Voltage:** the data sheet of the A3144 asks for at least 4.5 V. Many run at 3.3 V, but this is not guaranteed and can fail when
  cold or with a weak magnet. Safe: supply it with 5 V (VIN only if the BEC is about 5 to 6 V) and pull the output up to 3.3 V only. The output
  is an open collector, so no 5 V reach the ESP32. Check that a ready-made module has no pull-up to its own supply: then 5 V would
  reach the pin. Better for a new build: a Hall switch that is made for 3.3 V.
- Use an external pull-up of 10 kOhm to 3.3 V as well. The internal one is weak, and the cable runs past the motor.
- It reacts to the south pole on the marked side. No pulse: turn the magnet over.
- Pins of the bare sensor, printed side toward you, legs down, from the left: supply, GND, output.
- Distance 1 to 2 mm with a small disc magnet (4 x 1 mm). Its field falls quickly: at 3 to 4 mm the sensor may no longer switch. Fix the sensor to the chassis, not to a part that moves with the suspension.
- **The magnet is pulled outward.** 0.1 g at a radius of 4 mm and 30,000 rpm: 3.9 N, about 4,000 times its weight. Glue alone is not
  enough. Put a sleeve or shrink tube over it, and stand aside at the first full throttle.
- **One magnet is an imbalance.** Put a second one, or the same mass, opposite. With two magnets set `PULSES_PER_REV = 2`. On the centre
  shaft of a car that is near its critical speed this matters twice (skill designing-rc-car-parts, drive line). Keep the radius small: the force grows with it (14.8 N at
  15 mm). An axle or a wheel hub turns more slowly by the internal ratio; note the ratio then.

## Temperature probes

- Both on the same wire. One resistor of 4.7 kOhm for the bus, not one per probe.
- The order on the bus follows the address of each probe, not the wiring. Read the addresses with the component test and enter
  them in `config.h`, otherwise motor and ESC can be swapped after a replacement.
- Mount the metal tip flat on the motor case with thermal paste or a thermal pad and a cable tie. Keep it away from the rotating parts.
- Keep the cables away from the motor wires. Errors (-127) only under load mean interference.

## GPS

- Free view of the sky. Carbon shields: on top of the body post level or on the front bumper, not below a carbon plate.
- Away from the ESC and the motor wires.
- The first fix after a long break takes some minutes. Wait for it before the run.
- The settings (rate, baud rate) are lost without power. The firmware sends them at every start.

## microSD

- A module with a small voltage regulator on it gets 5 V (VIN), one without gets 3.3 V only: 5 V would destroy the card.
- The card can need 100 ms or more for a single write. The component test prints the longest time. Above 200 ms use another card.
- Vibration: the card must be held by the socket, secure it with tape.

## Installation in the car

- Weigh the finished logger and place it so that left and right stay equal. The speedrun setup is sensitive to this.
- Plug in all connectors with a locking clip or secure them. Lever terminals are good on the bench, heavy in the car.
- Fix everything so that it survives a crash: hook tape plus cable tie.
- Nothing may reach the centre shaft, the spur gear or the steering at full lock.
