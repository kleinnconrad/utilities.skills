# Testing

## 1. Component test on the bench

A sketch that tests one part per typed letter, serial monitor at 115,200 baud. Supply by USB, the receiver is not connected.

| Letter | Expected | If not |
|:---|:---|:---|
| `b` | LED blinks (if the board has one) | Upload or USB cable (some only charge) |
| `t` | 2 probes with room temperature and their addresses | No probe: resistor, wiring. -127: contact. 85: supply |
| `h` | Exactly 1 pulse for each pass of the magnet | 0: turn the magnet over. More than 1: distance, loose sensor |
| `s` | `ok`, longest write below 200 ms | FAT32, 32 GB or less, wiring, supply |
| `g` | Lines with `$G...` once per second. Outdoors `RMC` changes from `V` to `A` | Nothing: swap RX and TX. Signs: baud rate |

Write the two addresses into the settings. Warm one probe in the hand to find out which is which.

## 2. Logger on the bench

- `logging to /log_0001.jsonl` appears, after about 5 seconds `GPS: ok at 38400 baud, 5.0 values per second`, and two lines per second to read along
  (the card gets all records).
- Turn the shaft by hand or with a drill of known speed: compare the rpm. A drill is the cheapest calibration.
- Pull the SD card and put it back: after 2 s a new file starts.
- Let it run for 10 minutes, then evaluate the log: no gaps, the expected number of records.

## 3. Standing in the car

- Supply from the receiver, USB unplugged.
- Steer fully from side to side for a minute, then short full throttle with the wheels in the air (safety rules of a bench run: nobody in the plane
  of the wheels, only seconds).
- Passed if: only one new log file (no restart), no twitching servo, temperatures without `null`, rpm as calculated from the gearing.
- Test the fail-safe of the car again: transmitter off, the car must brake, also with the logger connected.

The original project passed a test of 180 seconds in the standing car. Everything after this point is new ground: plan it as a test, not as a
speedrun.

## 4. First drive

- Slow, on a closed area. Wait for the GPS fix. Without USB it is not visible: let the car stand in the open for 2 to 5 minutes first, or look at
  the LED of the GPS module, which blinks on most modules once there is a fix.
- Check the magnet, the sensor and the fixings afterwards.
- Keep logging for one or two minutes after the last run: the highest temperature comes late.
- Then raise the speed in steps.

## Faults

| Symptom | Likely cause | Check |
|:---|:---|:---|
| Does not start or no upload with the sensors connected | A sensor holds a start pin (GPIO 0, 2, 5, 12, 15) | Unplug the sensors one by one |
| Restarts while driving (several short files) | Supply drops when the servo or the motor pulls current | Own supply for the logger, capacitor, BEC voltage |
| Temperature -127 (`null`) only with the motor running | Interference, loose contact | Cable away from the motor wires, contact |
| Motor and ESC temperature swapped | Order on the bus | Addresses in the settings |
| rpm 0 although the shaft turns | Magnet gone or turned over, sensor too far away, supply of the A3144 | Component test `h` |
| rpm doubled or jumping | Two pulses per pass, interference | Pulses per revolution in the settings, distance, cable |
| rpm correct when slow, too low when fast | Pulses get lost: filter too long or magnet too far away | [calculations.md](calculations.md), smaller distance |
| Never a GPS fix | Antenna below carbon or next to the ESC, indoors | Outdoors, other place, wait 5 minutes |
| GPS values only once per second | Module ignores the commands (copy), or its RX is not connected | Message about the GPS at the start, GPIO 17 to RX of the module |
| GPS speed freezes or jumps | Baud rate too low for the rate, long waiting for the card | Table in firmware.md, other card |
| Gaps in the log | Slow card | Component test `s` |
| Last line cut off | Power off while writing | Normal |
