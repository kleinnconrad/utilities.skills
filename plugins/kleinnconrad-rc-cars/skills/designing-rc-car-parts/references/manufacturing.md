# Manufacturing

## Choosing the process

| Process | Good for | Experience from the T410R project |
|:---|:---|:---|
| FDM print (PETG) at home | Test prints, shaft supports, trays | A PETG shaft support runs in the car at full throttle |
| MJF print (nylon PA12), ordered | Final 3D parts: bulkheads, wishbones, C-hubs, hub carriers, trays | Fitted and worked. Default recommendation |
| 2D milling, carbon plate | Top braces, shock towers, splitters, chassis plates | Ordered from the DXF file, fitted. A carbon chassis plate is designed but was not ordered yet |
| 2D milling or CNC, aluminium 6082 | Chassis plates | Ordered, works in the car; a plate weighs 2.70 / 1.6 = 1.7 times a carbon plate of the same thickness |
| CNC, aluminium 7075 | Motor mounts, pinions | Only after a test print has confirmed every fit |
| Metal print (sintered) | Steering knuckles | Recommended after a nylon knuckle broke |

**Why print first, even if the final part is metal:** a printed part that does not fit costs a few euros, is corrected
and printed again. Nylon also gives a little in a tight fit, aluminium does not. With dimensions taken from an original
part the risk of a first miss is high.

**A part that broke:** the steering arm of an MJF nylon steering knuckle broke off the bearing tube in the test car.
Bearing seats fitted, the overlap check passed. Small, highly loaded suspension parts need metal.

## Tolerances

- MJF: approx. 0.3 mm. FDM: depends on the printer, measure a test piece.
- Printed bores come out too small. Design them to size and ream them after printing. Do not press a pin in: pins that
  were pressed into a tight print are hard to remove and can split the part. Wishbone bores for a 3.0 mm pin ended at
  3.2 mm.
- Bearing seats in a test print: add 0.2 mm to the diameter (15.2 mm for a 15 mm bearing). For a vibrating shaft, a
  groove with an O-ring around the bearing takes up the tolerance and damps.
- Threads: in printed parts cut M3 into a 2.5 mm hole, or use 2.7 mm for self-tapping screws in test prints.
- Chamfer outer edges by 0.3 mm. Leave bearing seats, contact faces and thread entries sharp in the model.

## Flat plates

- The DXF is the order document. `plate.py` writes the layers `OUTLINE`, `CUTOUT`, `HOLE_THROUGH` and
  `CSK_BOTTOM_INFO`. 2D milling usually does not include countersinks: ask the supplier, and say which face they are on.
- Inner corners get the radius of the cutter. Use at least 1.5 mm, better 3 mm.
- The supplier's sheet decides the real thickness. Nominal 2.0 mm can be 2.03 mm or 2.25 mm. Ask, if a stack depends on it.
- Carbon conducts electricity. Keep it away from bare contacts, and insulate battery plates and edges that cables cross.
- Carbon shields radio signals. Do not put a GPS module or a receiver antenna below a carbon plate.
- Sanding or drilling carbon makes harmful dust: work wet, with a mask.
- If a plate becomes thicker, keep the top face where it was and let it grow downward. Then every part on it keeps its
  height, and only the ride height and the screw lengths change.

## Before the order

```
- [ ] check_parameters.py --release passes: no interface rests on a photo or an assumption
- [ ] All checks for this part ran with the files that will be sent, not with an older version
- [ ] A test print was mounted in the car, with the neighbouring parts
- [ ] Left and right: one file used twice, or two files, or "mirror it" in the order
- [ ] Units are mm; the supplier's preview shows the expected overall size
- [ ] Material, thickness, countersinks, threads and quantity are in the order text
```

The order itself is placed by the user.
