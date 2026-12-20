# Baseline setup for a straight line

Starting values for a 1:10 on-road car on asphalt, from the last setup of the T410R project (November 2026, 3S, 3660 motor
with 3700 KV). With it the car ran in a straight line and "sat on the road" at 87 km/h. The fastest run of the project,
103 km/h, was made earlier with another setup, so this one is not proven above 87 km/h.

How sure a value is: **tested** = an effect was seen on the track; **used** = part of the working setup, no separate test;
**rule** = common practice, not tested in the project.

| Setting | Value | How sure | Reason, experience |
|:---|:---|:---|:---|
| Left and right equal | all values | tested | Unequal front camber and rear toe, with blocked anti-roll bars, made the car unstable at 72 km/h |
| Toe front | 0 degrees | used | Earlier 1.5 degrees toe-in, set together with other changes, was better than the unequal setup before it |
| Toe rear | 2.5 degrees toe-in | used | Keeps the rear behind the front. Given by the rear blocks on the T410R |
| Camber front and rear | 0 degrees | used | Full contact patch in a straight line |
| Caster | 10 degrees | used | Straight-line stability. Check that the wishbones clear the rims |
| Ride height | front 10 mm, rear 15 mm | used | As low as the surface allows, front never higher than the rear |
| Springs | hard, 5 mm preload on all four | tested | Together with thick oil and a precise servo the car became more stable and could be corrected during the run |
| Damper oil | 1000 (as labelled by the manufacturer: check whether cSt or WT) | tested | See springs |
| Anti-roll bars | none, or free-moving | unclear | Screws that were too tight blocked the suspension, and the bars were removed. The last setup sheet lists them again ("medium hard"), without a comparison. If fitted, they must move freely |
| Front axle | spool | used | With a front differential the car was lost at 80 to 90 km/h as soon as the steering was corrected. The spool alone did not cure the instability |
| Rear differential | open, thick oil | used | Oil of approx. 10,000 cSt is suggested in the project notes |
| Tyres | foam, 35 shore, 30 mm wide, 64 mm | tested | More grip and stability than belted rubber. Foam grows far less with speed than rubber without a belt, but stones damage it |
| Tyres, alternative | belted rubber, asphalt compound | tested | Ran 103 km/h. Better on a dusty road |
| Gyro gain | 40 % | tested | Torque steer nearly gone, straight under acceleration and on throttle release |
| Punch of the ESC | level 1 | tested | Level 5 could not start the car with the tall gearing |

Never use rubber tyres without a belt: they grow in the middle at speed and can burst.

## Weight

- Weigh all four corners, or the left/right and front/rear pairs, with the battery in place. The T410R had 49 % left, 51 %
  right, 45 % front and 55 % rear at 1.62 kg.
- Aim for equal left and right. Slightly more weight at the front is common advice, not a result of the project: 140 to
  175 g on the front bumper helped up to 55 km/h and showed no effect in a faster test later.

## Order of adjustment

1. Ride height, with the battery in the car
2. Camber, then toe, each side on its own, on a flat plate
3. Steering trim, with the wheels straight and the transmitter trim at zero
4. Check everything again after the first run: a ball joint that had turned loose ended one test drive
