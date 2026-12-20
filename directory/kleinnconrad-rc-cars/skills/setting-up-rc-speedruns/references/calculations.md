# Calculations

## Contents
- [Speed without load](#speed-without-load)
- [Comparing with a measurement](#comparing-with-a-measurement)
- [Checking a setup sheet](#checking-a-setup-sheet)
- [Comparing two setup sheets](#comparing-two-setup-sheets)

## Speed without load

```text
final drive   = spur / pinion x internal ratio
motor rpm     = KV x volts                       (3.7 V per cell nominal, 4.2 V fully charged)
shaft rpm     = motor rpm x pinion / spur        (centre shaft that turns with the spur gear)
axle rpm      = motor rpm / final drive
km/h          = axle rpm x pi x tyre diameter in mm x 60 / 1,000,000
```

All values are without load. Known results for 3700 KV, 3S, 43T/68T, internal ratio 2.47, tyre 64 mm:

| Volts | Final drive | Shaft rpm | Axle rpm | km/h |
|---:|---:|---:|---:|---:|
| 11.1 | 3.91 | 25,970 | 10,514 | 126.8 |
| 12.6 | 3.91 | 29,480 | 11,935 | 144.0 |

130 km/h is reached from 45T at 11.1 V and from 39T at 12.6 V.

## Comparing with a measurement

| Measurement | Share of the value without load | Meaning |
|:---|:---|:---|
| Axle rpm, wheels in the air, full throttle | 95 % or more | The drive gets full throttle |
| | below 95 % | Throttle limited: calibrate the ESC, check end points, battery and binding of the drive line |
| Top speed on the track | about 70 to 80 % | Usual for this car |
| | below 70 % | Look for a limit before changing the gearing: calibration, track too short, trigger not at the stop, battery |

Use the voltage of the battery at the measurement. Known results:

- Bench test with 43T/72T at 12.6 V: calculated 11,272 rpm at the axle, measured 11,200 rpm, so 99 %.
- Track with 43T/68T at 12.6 V: 87 km/h of 144 km/h is 60 %. The ESC had not been calibrated to a new transmitter.

## Checking a setup sheet

Format: the template `assets/setup_sheet.yaml`.

1. Left and right are equal for toe, camber and spring preload. A steering trim may differ.
2. The front ride height is not higher than the rear one.
3. The final drive in the sheet fits spur, pinion and internal ratio (to 0.015).
4. List what was not filled in. An empty value is better than a guessed one.

## Comparing two setup sheets

List what changed. A value that was empty before is "noted for the first time", not a change. If more than one value changed, say that a different
driving behaviour cannot be traced to one of them.
