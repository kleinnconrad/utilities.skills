# Drive line: gearing, shaft speed, motor changes

## Contents
- [Gearing and top speed](#gearing-and-top-speed)
- [Critical speed of the centre driveshaft](#critical-speed-of-the-centre-driveshaft)
- [Moving or changing the motor](#moving-or-changing-the-motor)
- [Two motors](#two-motors)
- [Pinion and spur gear](#pinion-and-spur-gear)

## Gearing and top speed

`gearing.py --kv 3700 --cells 3 --spur 68 --pinion 43 --internal 2.47 --tyre 64`

- The result is the speed without load. On the road it is lower: the T410R project measured 103 km/h with a theoretical
  135 km/h at full charge (76 %, not at full throttle). Never present the theoretical value as the expected top speed.
- State the voltage. 3S is 11.1 V nominal and 12.6 V fully charged, a difference of 13.5 %.
- The internal ratio is the bevel gear ratio of the differentials: ring gear teeth / pinion teeth, 42 / 17 = 2.47 for
  the T410R. Count the teeth if it is not in the manual.
- If a number from a web calculator disagrees with the formula, trust the formula and look for a hidden input (tyre
  growth, another internal ratio). In one project all speeds from a web calculator were 6 % above the formula.
- `1/FDR` in percent ("wheel load") is a rule of thumb for the thermal load of the motor. Guide values used in the
  project: up to 22 % uncritical and up to 25 % acceptable for a 3660 motor on 3S, 3 points less for a 3650. The car then
  ran 25.6 % without significant heating. Use it to compare gearings, and let the measured motor temperature decide.

## Critical speed of the centre driveshaft

A long thin shaft whips when its speed comes near its first bending critical speed. It then hits the parts beside it and
throws out the pins of its joints. Check it whenever the shaft gets faster, longer or thinner.

1. Take the shaft speed from `gearing.py`, at full charge. If the shaft turns with the spur gear, it is the column
   "shaft rpm".
2. `critical_speed.py --span 168 --diameter 6 --shaft-rpm 29250`
3. Aim for a ratio of at least 1.2.

Real example: 6 mm aluminium shaft, 168 mm between the joints. Critical speed 25,300 rpm, shaft speed at 130 km/h
26,600 rpm. In the car the shaft whipped and touched the servo mount. After a ball bearing was added at mid-span it no
longer oscillated at full throttle.

What helps:

- **A support bearing at mid-span** is the strongest measure. Its stiffness counts as much as its position: a bearing in
  an O-ring is a soft spring. 85 N/mm was the estimate for a printed support with an O-ring (critical speed 37,400 rpm),
  a rigid support would give 101,000 rpm. Calculate with a low and a high value.
- **Two supports** if one is not enough or cannot sit at mid-span.
- **A larger diameter:** the critical speed rises in proportion to it.
- **Steel instead of aluminium does not help:** both have nearly the same ratio of stiffness to density.
- **Runout:** roll the shaft over a glass plate. A bent shaft vibrates at any speed.

Check the speed limit of the bearing. Catalogue values for a shielded 10 x 15 x 4 mm bearing are 15,000 to 17,000 rpm,
below the speed of the shaft; light oil instead of grease helps, and the temperature needs checking after the first runs.

## Moving or changing the motor

- **Distance between motor and spur gear axis** = (spur teeth + pinion teeth) / 2 x module. For 48 dp the module is
  25.4 / 48 = 0.529 mm. Add approx. 0.15 mm in the model for backlash. Example 64T + 47T: 29.37 mm.
- Check that the long holes of the mount cover the smallest and the largest pinion, not only the present one.
- Motor length: 3650 is approx. 50 to 52 mm long, 3660 approx. 60 mm. The window in the chassis plate must grow with it,
  toward the side where no countersink is in the way.
- Shaft diameter differs: 3.175 mm on most 3650 motors, 5 mm on most 3660 motors. The pinion must match.
- The motor shaft must reach through the whole pinion. Calculate this length, it is easily forgotten.
- A heavier motor and battery move the centre of mass. The user should weigh left/right and front/rear afterwards.

## Two motors

Designed for the T410R and checked in the model, not yet built. Treat it as a concept.

- Two motors can drive one spur gear from both sides. Both face the same way and turn in the same direction.
- Each brushless motor needs its own ESC. The gear couples the rotors at a fixed, arbitrary angle, and one ESC can only
  follow one rotor position. One ESC for both gives circulating current, less torque and lost synchronisation.
- Both ESCs get the same throttle signal through a Y cable. Only one may supply the receiver: remove the red wire of the
  other one.
- The torque on the spur gear, the shaft and the differentials doubles. Their strength was not calculated.

## Pinion and spur gear

- Put the grub screw on the flat of the motor shaft and use medium strength threadlocker. A pinion that slipped on the
  shaft destroyed a plastic spur gear on the first drive.
- Use hardened steel on steel. An aluminium pinion is for plastic spur gears. Plastic gears need a check after every
  session when the motor is strong.
- The grub screw must be reachable with a hex key in the assembled car.
