# Platform: Carten T410R

Measured data of one car (1:10 touring car kit, shaft drive, kit number NHA413). Kits of another batch can differ: have
the user confirm the two or three values that matter for the part before ordering. Not affiliated with Carten; the
instruction manual is available from the manufacturer and distributors.

## Contents
- [Coordinates](#coordinates)
- [Main dimensions](#main-dimensions)
- [Holes of the chassis plate](#holes-of-the-chassis-plate)
- [Drive line](#drive-line)
- [Wheels](#wheels)
- [Known weak points](#known-weak-points)

## Coordinates

Seen from above: x = 0 is the centre line, +x is the side of the motor window (right side seen toward the front). y = 0
is the rear edge of the plate, +y points to the front. z = 0 is the bottom face of the plate, its top face is at z = 2.0.

`assets/carten-t410r/chassis_plate_geometry.json` contains the stock plate in this system (outline, motor window, spur
gear slot, 36 holes). It works directly with `plate.py` and is the starting point for a changed plate: copy it, and
change only what has to change.

## Main dimensions

| Dimension | Value | Source |
|:---|:---|:---|
| Stock plate | 99.98 x 325.6 x 2.0 mm (measured thickness 2.03 mm) | Caliper, test print |
| Motor window | x = 16.59 to 40.06, y = 65.63 to 118.90 mm, corner radius 3 mm | Scaled photo. The same window, 10 mm longer, was milled and works in the car |
| Wheelbase | 258 mm | Specification |
| Outer faces of the hex hubs, front and rear | 173.7 mm | Caliper |
| Axis of the centre driveshaft and the bevel pinions | x = 0, z = 19.2 mm | Verified part |
| Lower face of the top brace | z = 34.6 mm | Verified part |
| Diff bearings | 10 x 15 x 4 mm | Caliper |
| Pinion shaft and axle bearings | 5 x 10 x 4 mm | Manual |

## Holes of the chassis plate

All holes are 3.2 mm (M3) with a countersink of 6.2 mm x 90 degrees on the bottom face. The numbers belong to the T410R
project, they are not from Carten. Positions in mm:

| Hole | x | y | Hole | x | y | Hole | x | y |
|:---|---:|---:|:---|---:|---:|:---|---:|---:|
| H01 | 15.91 | 5.02 | H13 | -4.51 | 101.39 | H25 | 21.70 | 242.69 |
| H02 | -15.91 | 5.02 | H14 | -42.51 | 114.97 | H26 | -14.55 | 267.26 |
| H03 | -14.08 | 11.42 | H15 | -22.46 | 115.08 | H27 | 14.55 | 267.26 |
| H04 | 14.08 | 11.42 | H16 | -4.46 | 142.83 | H28 | -14.07 | 277.26 |
| H05 | -14.09 | 31.64 | H17 | 7.98 | 174.15 | H29 | 14.07 | 277.26 |
| H06 | 14.09 | 31.64 | H18 | -42.46 | 175.64 | H30 | -14.06 | 297.45 |
| H07 | 14.59 | 44.41 | H19 | -22.43 | 175.66 | H31 | 14.06 | 297.45 |
| H08 | -14.59 | 44.41 | H20 | -4.50 | 183.05 | H32 | -14.54 | 306.48 |
| H09 | 45.33 | 62.48 | H21 | 8.00 | 199.15 | H33 | 14.54 | 306.48 |
| H10 | 0.00 | 62.49 | H22 | -22.52 | 218.11 | H34 | 16.68 | 317.98 |
| H11 | -42.60 | 72.31 | H23 | -42.58 | 218.13 | H35 | -16.68 | 317.98 |
| H12 | -22.56 | 72.37 | H24 | -21.70 | 242.69 | H36 | -0.11 | 321.22 |

| Holes | Use |
|:---|:---|
| H03 to H06, H28 to H31 | Lower bulkheads, rear and front |
| H01, H02, H07, H08 | Rear pivot blocks, outer and inner |
| H26, H27, H32, H33 | Front pivot blocks, inner and outer |
| H09, H10 | Motor mount |
| H11, H12, H22, H23 | Battery side; used for a battery tray |
| H16, H20 | Were free on the car measured; used for a shaft support |
| H17, H21 | Servo mount |
| H24, H25 | Steering posts |
| H34, H35, H36 | Front end; used for a splitter |

## Drive line

| Item | Value |
|:---|:---|
| Internal ratio | 42T / 17T = 2.47 |
| Spur gear | 48 dp, 4-hole touring car mount; kit 72T, changed to 68T steel in the project |
| Spur gear plane | y = 52.1 to 56.1 mm, runs in the slot of the plate |
| Motor mount plate | 6.0 mm thick, y = 59.48 to 65.48 mm (photos with a ruler, accuracy 0.3 to 0.5 mm) |
| Motor axis | z = 19.2 mm, x = approx. 24.8 to 32.5 mm. The long hole for the shaft is longer (23.8 to 37 mm), but the screws limit the range |
| Centre driveshaft | Aluminium, 6.0 mm, 173.0 mm over the ball ends, 168.0 mm between the pins (y = 78.5 to 246.5 mm) |
| Critical speed of the shaft | approx. 25,300 rpm without support |

`gearing.py --internal 2.47`, `critical_speed.py --span 168 --diameter 6`.

## Wheels

Centres of the wheels for `tyre_clearance.py`: front axle y = 284.9, rear axle y = 26.9 mm. With the hub faces of 173.7 mm
and a wheel centre 6.35 mm inside the hub face, x = 80.5 mm; this offset depends on the rim. z depends on the ride height
and was 23.9 mm (front) and 19.7 mm (rear) in the model of the project. Kingpin axis approx. x = 65.6, y = 284.9 mm.

## Known weak points

- **Centre driveshaft** whips at speedrun gearing (approx. 26,600 rpm at 130 km/h). A ball bearing at mid-span solved it.
- **Retaining pins of the cup joints:** the O-rings slipped at more than 25,000 rpm and the pins were thrown out.
- **Plastic spur gear:** destroyed on the first drive after the pinion had slipped. Steel pinion and steel spur gear since.
- **Front bevel gear:** moved by 2 mm on its shaft, because the screw had come loose.
- **Longer motor (3660):** the stock motor window is 53.3 mm long and must be 10 mm longer toward the front: y = 65.63 to 128.90 mm.
  A plate with this window was milled and works in the car. A 36 mm motor seems to overlap the rear edge of the window by 0.15 mm;
  that is within the accuracy of the photos.
- **3S hardcase battery:** approx. 35 mm high, too high for the stock battery brace. Raise the brace with
  spacers, or put the battery beside a narrower one.
- **Caster:** 10 degrees built into the C-hub made the front wishbone rub on the rim. 4 degrees in the C-hub and 6 degrees
  from tilted hinge pins gave 1 mm more room.
