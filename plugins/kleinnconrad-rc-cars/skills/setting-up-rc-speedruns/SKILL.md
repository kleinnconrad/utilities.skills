---
name: setting-up-rc-speedruns
description: Sets up an RC car for speedruns, plans and evaluates test runs, and finds the cause when it is unstable or too slow. Covers toe, camber, caster, ride height, dampers, spool and differentials, tyres, weight distribution, servo, gyro, ESC calibration and punch, pinion choice, GPS and rpm measurements, setup sheets, test reports and inspection after a run. Use whenever someone wants an RC car to go faster or straighter, mentions a speedrun, top speed, torque steer, a nervous or spongy car, a motor that cuts out or a speed plateau, or wants to log a test drive, even without the word "setup". Not for designing or printing parts (use designing-rc-car-parts).
license: MIT
compatibility: The scripts need Python 3.12 or newer. setup_sheet.py also needs pyyaml.
---

# Setting up RC speedruns

Most failed speedruns are not caused by too little power. In the project behind this skill (Carten T410R, 1:10, 3S, 15
test drives and 5 speedrun sessions) the reasons were a loose grub screw, wheels that were not set equally on both
sides, screws so tight that the steering did not return, wind, and an ESC that was never recalibrated. Look there first.

The experience comes from this one car. Give its values as a starting point, not as the truth for every car.

## Safety comes first

A 1.8 kg car at 100 km/h carries about the energy of a 70 kg person falling from 1 m, in a hard and narrow body. In the
project a car hit its driver's foot, and another run ended in a pallet at 80 to 90 km/h with a destroyed car. Do not
help to plan a fast run without these points:

- Closed, empty area with permission. No traffic, no bystanders in front of or beside the track, everybody behind the
  driver. Curbs, posts and pallets count as obstacles.
- The fail-safe is tested: transmitter off means brakes on.
- Space to stop. 103 km/h needed 130 m in total, with braking. The distance grows with the square of the speed: plan at
  least 210 m for 130 km/h, plus room for a mistake.
- Dry and clean surface, no wind.
- LiPo batteries: hardcase, charged under supervision, not used again after a crash that deformed them.

If one is missing, say so and suggest a slower test instead.

## Principles

**One change per test.** Two changes at once tell you nothing about either. If time is short, change what can be undone.

**Suspect in this order:** loose or binding mechanics, then geometry that differs left and right, then setup values,
then electronics, then power. This is the order of effort too: the first two cost nothing.

**Measure, do not feel.** A freshly charged battery felt faster than the GPS showed. Note the speed, the battery voltage
and the motor temperature for each run.

**A result at low speed does not prove anything at high speed.** Extra weight on the front bumper calmed the car at
55 km/h and changed nothing in the fast test. Raise the speed in steps.

**Compare with the theory.** It tells apart "the car cannot" from "something limits it".

## Workflow

```
- [ ] 1. Write down the present setup (setup sheet)
- [ ] 2. Check the mechanics and the symmetry on the bench
- [ ] 3. Bench test: full throttle with the wheels in the air
- [ ] 4. Slow test after each change
- [ ] 5. Speedrun session
- [ ] 6. Inspect the car, write the report, decide on the next single change
```

1. **Setup sheet.** Copy `assets/setup_sheet.yaml`, or use the user's format. Fill in only what is known and leave the rest
   empty. `setup_sheet.py` checks it. Starting values and how sure they are:
   [references/baseline-setup.md](references/baseline-setup.md).
2. **Mechanics.** With the servo disconnected the steering must fall to each side by its own weight. Compare left and
   right for camber, toe, ride height and spring preload. Use threadlocker on every metal-to-metal screw.
3. **Bench test.** Secure the car on a stand, tape a reflector to a wheel, stay out of the plane of the wheels, and keep
   it short. Compare the axle speed with the theory: `setup_sheet.py sheet.yaml --axle-rpm 11200 --volts 12.6`. A
   calibrated drive reached 99 %. Details: [references/electronics.md](references/electronics.md).
4. **Slow test.** A straight line, hard acceleration, release of the throttle, braking.
5. **Session.** Checklist for the day: [references/speedrun-day.md](references/speedrun-day.md).
6. **Report.** Use `assets/test_report.md`. Separate what was observed from what is assumed to be the cause.

## Finding a fault

When the user describes a problem, read [references/diagnosis.md](references/diagnosis.md). Ask for what separates the
candidates, at most three questions, for example: "Same top speed on every run? Is the motor hot? What was changed since
it last worked?" Then give the most likely cause, the check that proves it, and the fix, in this order. Do not hand over
a list of ten possible causes.

The question about the last change is the most useful one. A new transmitter led to a plateau of 87 km/h, because the ESC
had kept the throttle range of the old one.

## Scripts

They are in the folder `scripts` of this skill (`${CLAUDE_SKILL_DIR}/scripts`). For example:

```
python "${CLAUDE_SKILL_DIR}/scripts/setup_sheet.py" new.yaml --previous old.yaml
python "${CLAUDE_SKILL_DIR}/scripts/setup_sheet.py" new.yaml --speed 87 --volts 12.6
python "${CLAUDE_SKILL_DIR}/scripts/gearing.py" --kv 3700 --cells 3 --spur 68 --pinion 38-46 --internal 2.47 --tyre 64 --target 130
```

If a package is missing, tell the user which one and point to the README of the plugin. Do not
install anything without asking.

| Script | Purpose |
|:---|:---|
| `setup_sheet.py` | Checks symmetry and ratio, lists the changes between two sheets, compares measured speed with the theory |
| `gearing.py` | Final drive and theoretical top speed for one or more pinions |

The theoretical top speed is without load. Do not promise it: the best run of the project reached 76 % of it.

## Choosing the next step

Suggest one change, with what it should improve, how to notice it, and what to do if it does not work. Prefer, in this
order: fixing a fault, making the car equal on both sides, grip (tyres), steering precision, gyro, gearing. Suggest a
taller gearing or more voltage only when the car runs straight at full throttle and the motor stays below approx. 80 °C.
