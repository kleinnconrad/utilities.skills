# Checks before ordering

## Which check for which part

| Part | Overlap | Tyres | Drive line | Also check |
|:---|:---:|:---:|:---:|:---|
| Chassis plate | yes | yes | | Holes and walls ([calculations.md](calculations.md#flat-plate)), motor window, spur gear slot, screws from below |
| Top brace | yes | | | Spur gear and servo below it |
| Battery tray | yes | yes | | Battery goes in and out, straps, cables, steering at full lock |
| Motor mount | yes | | yes | Range of the pinion, length of the motor shaft, tool access to the grub screw |
| Splitter, bumper | yes | yes | | Body posts, ground clearance when the suspension is compressed |
| Shaft support | yes | | yes | The bearing passes over the shaft end, screws reach the thread |
| Wishbone, hub carrier, knuckle | yes | yes | | Full suspension travel and steering, inside of the rim |

## Overlap and clearance

Method: [calculations.md](calculations.md#overlap-and-clearance).

- List the part names of the assembly first. Leave out the part that the new one replaces, and allow contact only with parts
  that are meant to touch, such as the chassis plate below a tray.
- The check only knows what is in the assembly. Motors, ESC, receiver, screws, cables and the body are often missing.
  Name them in the report. Add simple boxes and cylinders for the ones near the part.
- If the car has overlaps that were there before and are known (for example a suspension arm that dips into a bulkhead
  face by a few mm³), write them down with their volume. Then a new overlap stands out.

Limits that worked on a 1:10 touring car:

| Between | Clearance |
|:---|:---|
| Two parts fixed to the chassis | 0.5 mm |
| Printed part next to a purchased part | 0.5 mm plus the tolerance of the print (MJF approx. 0.3 mm) |
| Battery in its tray, each side | 0.5 mm |
| Anything next to the spinning driveshaft | 2 mm, more without a support bearing, because the shaft whips |
| Anything next to a tyre at full lock | 3 mm, better 5 mm |
| Motor end to the end of its window | 3 mm |

## Tyres

Method: [calculations.md](calculations.md#tyre-clearance).

- Use the real tyre width. Changing from 26 to 30 mm moves the inner face by 2 mm.
- The method turns the tyre about a vertical axis. With caster the lower front edge of the tyre moves further, so keep
  1 to 2 mm of reserve.
- Check the inside of the rim as well when a suspension part changes. Two parts of the T410R project passed the overlap
  check of the assembly, which had no wheels in it, and then rubbed on the rims in the car: a rear wishbone, and a front
  wishbone after the caster had been increased to 10 degrees.

## Steering and suspension

Straight ahead at ride height is only one position. Check full lock in both directions, and the lowest and the highest
position of the suspension. The steering must move freely by its own weight with the servo disconnected; a part that
just clears in the model can still bind with print tolerances.

## Screws

- Length: plate thickness plus thread. A thicker plate needs longer screws. At least 4.5 mm of M3 thread in printed
  nylon, 3 mm in aluminium.
- Blind holes: leave 1 mm between the end of the screw and the bottom of the hole, and at least 1 mm of material behind
  it.
- Countersinks: on the bottom face, M3 is approx. 6.2 mm wide with 90 degrees. In a 2 mm plate only 0.5 mm of the
  cylinder remains, so do not go thinner.
- A hex key must reach every screw in the assembled car, above all the grub screw of the pinion.

## What these checks do not cover

Strength, stiffness, fatigue, crash loads and aerodynamics. Say this when the part is loaded (knuckles, hub carriers,
motor mounts), and propose a test at low speed first.
