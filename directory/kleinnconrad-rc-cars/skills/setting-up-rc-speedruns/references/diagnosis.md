# Diagnosis: from the symptom to the cause

Each entry gives the causes in the order to check them. "Seen" means that it happened in the T410R project.

## Contents
- [Too slow](#too-slow)
- [Unstable or pulls to one side](#unstable-or-pulls-to-one-side)
- [Steering](#steering)
- [Does not start or cuts out](#does-not-start-or-cuts-out)
- [Noise and vibration](#noise-and-vibration)
- [After a crash](#after-a-crash)

## Too slow

Compare first: measured speed and speed without load ([calculations.md](calculations.md)).

| Pattern | Likely cause | Proof |
|:---|:---|:---|
| Same top speed on every run, motor and ESC stay cool | **Throttle limited.** The ESC does not know the full range of the transmitter. Seen: 87 km/h on several runs after a transmitter change, 61 % of the theory | Bench test with a tachometer: below 95 % of the theory. Then calibrate the ESC, see [electronics.md](electronics.md) |
| Same pattern, calibration is right | Throttle curve, end points or a speed limiter in the transmitter | Look at the channel display at full trigger |
| Still accelerating at the end of the track | Track too short | GPS curve has no flat part |
| Motor hot, speed falls from run to run | Gearing too tall, or drag in the drive line | Motor temperature, wheels turn freely by hand |
| Speed falls with the battery only | Normal | 10.8 V instead of 12.6 V is 14 % less speed |
| GPS values scatter or show gaps | GPS reception, not the car | A limit gives the same value each time, bad reception does not |

## Unstable or pulls to one side

| Pattern | Likely cause | Proof |
|:---|:---|:---|
| Nervous from a certain speed on | **Left and right not equal**, or a suspension that binds. Seen: unequal camber and toe, anti-roll bar screws too tight | Measure both sides. Press each corner down: it must return by itself |
| Breaks out to the same side under hard acceleration | **Torque twist** of the motor along the car. Seen with the shaft drive, not cured by a spool or front weight | Gentle acceleration goes straight. Fix: gyro (nearly removed it), softer punch and throttle curve, shaft drive cars suffer more than belt cars |
| Loses the rear when steering is corrected | Front differential, rear without grip | Spool in front, tyres |
| Dances on the surface | Surface rougher than the car can follow. Seen on a parking lot | Same setup on smoother asphalt. No setup change fixes the track |
| Suddenly unstable during a good session | Wind, or something came loose | Stop and check the screws. Seen: wind ended in a crash |
| Wanders slowly | Toe-out or zero toe with play in the steering | Turn the wheels by hand and feel for play |

## Steering

| Pattern | Likely cause | Proof |
|:---|:---|:---|
| Does not return to neutral | **Steering binds.** Seen: C-hub screws too tight | Disconnect the servo: the steering must fall by its own weight |
| Spongy, vague | Servo saver too soft, play in the linkage, weak servo. Seen: a stiffer servo saver made the steering clearly more precise | Hold the servo horn and move the wheels |
| Oscillates in a straight line | Gyro gain too high | Lower the gain in steps |
| Gyro makes it worse at once | Gyro corrects in the wrong direction | Turn the car by hand to the left: the wheels must steer to the right |
| Servo jitters | Supply voltage drops | Capacitor at the receiver, stronger BEC |

## Does not start or cuts out

| Pattern | Likely cause | Proof |
|:---|:---|:---|
| Stutters or the ESC shuts down when starting | Punch too high for a tall gearing, sensorless motor. Seen at punch level 5 | Punch 1, and push the car gently when starting |
| Drives forward only with the throttle reversed in the transmitter | **Motor runs in the reverse gear of the ESC**: weak start. Seen | Swap two motor wires, throttle channel back to normal, calibrate again |
| Cuts out at full throttle | Low voltage cutoff: battery too weak or empty, thin connector | Voltage under load |

## Noise and vibration

| Pattern | Likely cause | Proof |
|:---|:---|:---|
| Vibration from a certain speed, marks beside the centre shaft | **The driveshaft whips** near its critical speed. Seen at 103 km/h | Shaft speed against critical speed (skill designing-rc-car-parts). Fix: support bearing at mid-span |
| Sudden loud noise, no drive | Pinion moved on the shaft, spur gear stripped. Seen on the first drive | Grub screw on the flat of the shaft, threadlocker |
| Clicking | Pin or O-ring of a cup joint is gone. Seen above 25,000 rpm | Look at both ends of the shaft |
| Vibration at all speeds | Wheel out of balance, bent shaft | Wheels off, run again; roll the shaft over glass |
| Play in the wheels or the shaft afterwards | A bearing left its seat, a bevel gear moved. Both seen | Inspect after each session |

## After a crash

Do not run again before the inspection in [speedrun-day.md](speedrun-day.md). Check the battery case first. After a hard
hit, measure camber and toe on both sides: bent hinge pins and wishbone mounts are easy to miss.
