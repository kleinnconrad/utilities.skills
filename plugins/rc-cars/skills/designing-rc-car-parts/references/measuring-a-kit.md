# Measuring a kit

How to get dimensions from a real car that are good enough to order a part.

## What each source is worth

| Source in the parameter file | Typical accuracy | Enough for an interface |
|:---|:---|:---|
| `test_print` | Confirmed in the car | Yes, the best proof |
| `caliper` | approx. 0.05 to 0.1 mm | Yes |
| `spec` | As printed in the data sheet or manual | Yes, for purchased parts. Kit specifications can be wrong: one chassis plate was listed with 2.25 mm and measured 2.03 mm |
| `standard` | Exact for screws, bearings, O-rings | Yes |
| `photo` | approx. 0.5 mm, if scaled well | No: confirm with a caliper or a test print |
| `assumption` | Unknown | No |

A ruler is worse than it looks: a plate length read as 324 mm with a ruler was really 325.6 mm.

## Asking for measurements

Ask once, for everything, in a table the user can fill in next to the car: number, what to measure, how, value. Users
misread part names, so describe the feature and its neighbours instead of relying on a term. In one project "king pin
bore" turned out to mean the bore of the camber stud. If a description can mean two things, ask before modelling.

Say which values are critical and which only help, so that nobody measures 40 values for a battery tray.

## Techniques

- **Distance between two holes:** measure outer edge to outer edge and subtract one hole diameter, or inner edge to
  inner edge and add one. This is far more exact than aiming at the centres.
- **Position of a hole that the caliper cannot reach:** push a drill shank or pin of known diameter into the hole and
  measure to its far side, then subtract half the diameter.
- **Hole pattern of a plate:** remove the plate and scan it or photograph it from far away (zoom, not close up), square
  to the plate. Measure one long distance in x and one in y with a caliper and scale both directions separately. In the
  T410R project the corrections were 1.00522 in x and 1.00609 in y: 2 mm over the length of the plate.
- **Height of an axle or shaft above the plate:** measure from the plate to the top of the shaft and subtract half the
  shaft diameter.
- **Depth of a blind hole:** use the depth rod of the caliper, and note whether the thread goes to the bottom.
- **Battery, ESC, servo:** measure the real part, including the cables and where they leave the case. Data sheets leave
  the cables out.
- **Cross-check:** add up a chain of measurements and compare it with one long measurement. If the sum of the parts and
  the total differ by more than the caliper error, one of them is wrong. Keep the values that set a function, such as
  the position of a bearing, and note the conflict.
- **Symmetry:** check whether a part is the same on the left and the right. A part with built-in caster needs a left and
  a right file.

## Confirming with a test print

- Print the hole pattern as a thin plate (1 to 2 mm) before the real part. A plate that is longer than the print bed can
  be split in two halves with a dovetail.
- For a paper template, print a 100 mm bar in x and in y on the sheet and measure both bars first. PDF viewers scale
  without saying so (97 % is common).
- A test print of a gear or bearing housing should be assembled with the real gears and bearings. A cavity with 12.5 mm
  radius looked right in the model, the diff case touched it, and 13.5 mm was needed.
- When the print fits, set the source of the confirmed values to `test_print` and treat them as frozen.
