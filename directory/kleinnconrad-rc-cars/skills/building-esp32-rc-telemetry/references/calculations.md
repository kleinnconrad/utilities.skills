# Calculations

## Contents
- [Design check](#design-check)
- [Cleaning a log](#cleaning-a-log)
- [Evaluating a log](#evaluating-a-log)
- [Testing your evaluation](#testing-your-evaluation)

## Design check

```text
smallest rpm step     = 60,000 / time in ms over which the rpm is taken / magnets
pulses per second     = rpm / 60 x magnets
length of a pulse     = 1 / pulses per second x magnet width / (2 pi x magnet radius)
time to the overflow  = counter limit / pulses per second
baud rate needed      = positions per second x bytes per position x 10
                        (480 bytes with all sentences, 150 with RMC and GGA only)
distance per position = speed in km/h / 3.6 / positions per second
force on a magnet     = mass x (2 pi x rpm / 60)^2 x radius
```

| Check | Limit |
|:---|:---|
| Rpm step | At most 1 % of the largest rpm |
| Length of a pulse | More than 4 times the glitch filter (at most 12.7 µs) |
| Baud rate needed | Below 70 % of the one that is set |
| GPS rate | NEO-6M 5 Hz, NEO-7M 10 Hz |
| Records per second | Twice the GPS rate |
| Speed values during the time at top speed | At least 8 |

Known results for 30,000 rpm and one magnet of 0.1 g, 4 mm wide, at a radius of 4 mm: 500 pulses per second, pulses of 318 µs, steps of 300 rpm over
200 ms and 120 rpm over 500 ms, overflow of 30,000 after 60 s, force 3.9 N (about 4,000 times the weight of the magnet). 5 Hz with RMC and GGA need
7,500 baud. At 130 km/h there are 36.1 m between two positions at 1 Hz and 7.2 m at 5 Hz.

## Cleaning a log

Count what you remove and tell the user. Never replace a removed value by a guess.

| Value | Rule |
|:---|:---|
| Last line | May be cut off: skip lines that are not valid JSON |
| `ts` falls | The logger was restarted: a new session |
| Temperature -127, or -250 to -254 (DallasTemperature 4) | No answer, too little supply or a fault of the sensor |
| Temperature exactly 85.0 | Start value of the sensor |
| Position 0/0 | No GPS fix (first version of the firmware): speed and position are missing |
| Fewer than 5 satellites or HDOP above 4 | Speed and position are not reliable |
| Rpm more than 1.5 times the values before and after it and 3,000 above them | Interference. One burst raises as many records as the rpm is averaged over (two): compare with the values before and after the whole burst |
| GPS speed above both neighbouring GPS values by more than 88 km/h x GPS period in s (17.7 km/h at 5 Hz) | An error: that is 2.5 g, and no car accelerates and brakes like that |

The log repeats a GPS value until the next one arrives. Treat repeated values as one, and estimate the GPS period from the changes while the car moves.

## Evaluating a log

- **Top speed:** the highest speed that was held for a second. Take the lowest record within a moving window of one second, or of two GPS periods if that
  is longer, and of these the highest. Report the highest single value next to it, with a remark if it is clearly higher.
- **Speed from the rpm:** rpm / internal ratio x pi x tyre diameter in mm x 60 / 1,000,000. It is the speed of the wheels.
- **Ratio of both speeds** at steady speed above 20 km/h: 0.97 to 1.08 is normal. Constantly different: tyre diameter, internal ratio or pulses per
  revolution are wrong. Higher only during acceleration: wheelspin.
- **Sprint:** from the last moment below 2 km/h to the first at or above the target. Take the best attempt.
- **Temperature:** highest value and when it occurred. It often comes after the run. Above 80 °C: let it cool down, shorter gearing.
- **Quality:** records per second, gaps of more than three intervals, share of valid GPS values, GPS values per second.

Chart: three panels with the same time axis (speed from GPS and rpm, rpm, temperatures). Leave gaps where values were removed.

## Testing your evaluation

Make a log with a known answer first: 0 to 100 km/h in 5 s, 2 s at 100 km/h, braking, rpm 3 % above the GPS speed, an rpm of 90,000 in two records in a row, one GPS speed of
240 km/h while standing, one missing temperature and a cut-off last line. Expected: top speed held for a second 100 km/h, ratio 1.03, sprint 5.0 s, both
errors removed, one line skipped.
