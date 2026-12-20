# Checklist for a speedrun day

Give the user the parts that fit their car, not the whole list.

## At home

```
- [ ] Setup sheet is up to date, only one change since the last session
- [ ] Camber, toe, ride height and preload equal on both sides
- [ ] Steering falls by its own weight with the servo disconnected
- [ ] Pinion grub screw on the flat, with threadlocker; gear mesh turns without tight spots
- [ ] Ball joints, hinge pins, wheel nuts and shaft pins secured
- [ ] Centre shaft straight, its joints greased
- [ ] Tyres: glue seam all around, no cuts, balanced
- [ ] ESC calibrated with this transmitter; bench test at least 95 % of the theory
- [ ] Fail-safe tested
- [ ] Batteries charged; GPS and transmitter charged
- [ ] Spares: pinion, spur gear, pins, ball joints, wishbones, body clips
```

## At the track

```
- [ ] Permission, closed area, no people in front of or beside the track
- [ ] Length: total distance for the planned speed plus run-off
- [ ] Surface walked and swept: stones, oil, joints, puddles
- [ ] Wind: none or very little. Stop when it comes up
- [ ] Range check and fail-safe again
- [ ] GPS has a fix
```

**Length of the track.** 103 km/h needed 130 m including braking. At equal grip the distance grows with the square of the
speed: distance = 130 m x (speed / 103)². That is 120 m for 100 km/h, 175 m for 120 km/h and 210 m for 130 km/h. Near
the top speed the car accelerates more slowly, so it needs more.

## Runs

1. Slow run to warm the tyres and check the trim.
2. Half speed. Then more in steps of 10 to 20 km/h. Go on only if the last run was straight.
3. Roll on the throttle, do not jump to full. Brake early and gently, in a straight line.
4. After each run: speed, voltage, motor temperature, one sentence on how it drove.
5. Stop at: a new noise, a car that suddenly drives differently, wind, motor above approx. 80 °C, people nearby.

## Inspection afterwards

In the project almost every session left one of these, several of them without being noticed while driving:

```
- [ ] Pinion and spur gear: position, teeth, grub screw
- [ ] Centre shaft: marks on the parts beside it, pins and O-rings of the joints
- [ ] Bevel gears: did one move on its shaft, is its screw tight
- [ ] Diff bearings fully in their seats
- [ ] Ball joints and wishbones: loose, bent, cracked
- [ ] Wheels: nuts, glue seam, foam pieces missing
- [ ] Camber and toe measured again on both sides
- [ ] Battery: case and cables
```

Write the report the same day with `assets/test_report.md`.
