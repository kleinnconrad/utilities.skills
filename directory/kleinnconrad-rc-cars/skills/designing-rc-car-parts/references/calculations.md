# Calculations

Each section gives the method, the limits and results that are known to be right. Test your own script against them before you use it.

## Contents
- [Sources of the dimensions](#sources-of-the-dimensions)
- [Flat plate](#flat-plate)
- [Overlap and clearance](#overlap-and-clearance)
- [Tyre clearance](#tyre-clearance)
- [Gearing](#gearing)
- [Critical speed of a driveshaft](#critical-speed-of-a-driveshaft)

## Sources of the dimensions

Format: the template `assets/part_parameters.json`. Every dimension has a value, a source and a note. `"interface": true` marks one that has to
fit another part.

| Source | Good enough for an interface |
|:---|:---|
| `caliper`, `test_print`, `spec`, `standard`, `user`, `derived`, `design` | Yes |
| `photo`, `assumption` | No |

- Bare numbers without a source are an error. `derived`, `photo` and `assumption` need a note. The geometry file of a plate has one source text
  for all contours: put the dimensions that you change into a parameter file of their own.
- List every `photo`, `assumption` and empty value as "to be measured", with the way to measure it.
- Before an order: no interface may rest on a photo, an assumption or an empty value.

Test: the template has one such interface (`screw_holes`, an assumption), so the gate before an order must refuse it.

## Flat plate

Format: the template `assets/plate_geometry.json`, seen from above, bottom face at z = 0. A contour is a rectangle `[x0, y0, x1, y1]` or a polygon,
each with one radius or one per corner, a circle `[x, y, r]`, or a list of lines and arcs (start, mid, end, center, r).

Checks, in this order:

1. Each contour is closed (gap at most 0.01 mm), and the cutouts lie inside the outline.
2. Each hole lies inside the outline and outside the cutouts. Each hole name is used once.
3. Wall between the edge of a through hole and the outline, a cutout or another hole: at least 1.5 mm.
4. A countersink may come close to an edge, but not cross it or another countersink.

Then extrude the outline, cut the cutouts, the holes and the countersinks on the bottom face. Let each cutting tool stick out of the plate by 1 mm;
the cone of a countersink gets wider below z = 0 at the same angle.
Export STEP and STL, and a DXF with the layers `OUTLINE`, `CUTOUT`, `HOLE_THROUGH` and `CSK_BOTTOM_INFO`. Lines and arcs or closed
polylines with arcs are both fine. DXF arcs always run counterclockwise: swap start and end of a clockwise arc. Read the STEP file again and report its size, its volume and that it is one valid solid.

Known result: `assets/carten-t410r/chassis_plate_geometry.json` passes all checks with 36 holes and 2 cutouts, 99.98 x 325.61 x 2.00 mm, 49.39 cm³
(79 g in carbon with 1.6 g/cm³).

## Overlap and clearance

Part and assembly are STEP files in the same coordinates.

1. Read the assembly with its part names (OpenCascade: `STEPCAFControl_Reader` with names, then walk through the XCAF tree and multiply the
   locations). Reading only the shapes loses the names.
2. Skip parts whose bounding box is farther away than the distance of interest. Without this, 200 parts take minutes instead of seconds.
3. Measure the distance. Only if it is 0, calculate the volume of the intersection.
4. Overlap above 0.001 mm³: failed. Distance below the required clearance: failed, except for parts that are meant to touch.
5. If a part name that the user gave matches nothing, stop. A typing error would otherwise look like a passed check.

Report the number of parts checked, the smallest clearances with the part names, and what is missing in the assembly.

Test: a part checked against an assembly that still contains the old version of itself must fail.

## Tyre clearance

The tyre is a cylinder with its axis across the car. Turn it about a vertical line through the kingpin, from full lock to full lock in steps of
5 degrees, and for each angle move it to the lowest, middle and highest position of the suspension (if not measured, assume 10 mm down and up, and say so). Take the smallest distance to the part, on both
sides of the car. Rear tyres do not turn.

Required: 3 mm, better 5 mm. Caster is neglected, so add 1 to 2 mm if it is large.

Known result: T410R stock plate, tyre 64 x 30 mm, centre at (80.5, 284.9, 23.9), kingpin at (65.6, 284.9), 30 degrees: smallest clearance 13.75 mm
without suspension travel, 9.93 mm with 10 mm down and up. With the
centre moved to x = 50 mm the check must fail.

## Gearing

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

## Critical speed of a driveshaft

Without a support bearing, for a solid or hollow round shaft between two joints:

```text
n = 60 / (2 pi) x (pi / L)^2 x sqrt(E x I / m)
I = pi / 64 x (D^4 - d^4)          m = density x pi / 4 x (D^2 - d^2)
aluminium: E = 69,000 N/mm2, density 2.70 g/cm3       steel: E = 210,000 N/mm2, density 7.85 g/cm3
```

Use consistent units: N, mm, s and tonnes (1 g/cm³ = 1e-9 t/mm³).

With support bearings: a beam model with Euler-Bernoulli elements (about 300), a spring with the stiffness of the support at each bearing and 2 g of
rotating mass there. The smallest eigenvalue gives the critical speed. Round the node positions before you remove duplicates: a support that lies a
billionth of a millimetre beside a node creates a tiny element, and the result becomes meaningless.

Known results for aluminium, 6 mm, 168 mm between the joints:

| Support | Critical speed |
|:---|---:|
| None | 25,321 rpm |
| At mid-span, 50 N/mm | 32,063 rpm |
| At mid-span, 85 N/mm (printed support, bearing in an O-ring, estimate) | 37,412 rpm |
| At mid-span, rigid | 101,285 rpm |
| Two supports at 41.5 and 88.5 mm, 85 N/mm each | approx. 40,640 rpm |

Required: at least 1.2 times the highest shaft speed. The stiffness of a printed support is uncertain, so calculate with a low and a high value.
