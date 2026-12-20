---
name: designing-rc-car-parts
description: Designs parts for an existing RC car kit as Python CAD code (CadQuery) and checks that they fit before money is spent. Covers chassis plates, top braces, battery trays, motor and servo mounts, splitters, shock towers, bulkheads and shaft supports, plus conversions such as a longer motor, another battery or a second motor, and gearing and driveshaft speed. Use whenever someone wants to design, change, measure, 3D print, mill or order a part for an RC car, or mentions CadQuery, STEP, STL or DXF together with an RC car, even if they only say "make me a mount for my touring car". Includes measured data of the Carten T410R. Not for driving setup such as toe, camber, gyro or test runs (use setting-up-rc-speedruns).
license: MIT
compatibility: The scripts need Python 3.12 or newer with cadquery, ezdxf and numpy.
---

# Designing RC car parts

The task is almost never "design a car". Someone owns a kit, wants one part to be different, and will pay for a print
or a milled plate. The part is good if it fits the real car the first time. So the work is mostly about knowing which
numbers are measured, and about checks, and less about modelling.

The method comes from one car (Carten T410R, two variants). It is written to carry over to other kits, but it is only
proven there. Say so if the user has another car.

## Principles

**Never invent a dimension that has to fit something.** A made-up hole spacing looks exactly like a measured one in the
finished file, and the user finds out after paying. If an interface dimension is missing, ask for it and say how to
measure it. If you cannot ask, model it as a parameter with the source `assumption`, and state clearly that the part is
a draft and must not be ordered yet. Dimensions without a counterpart (wall thickness, a radius) are yours to choose.

**Every dimension has a source.** Dimensions live in a JSON file with value, source and note, not as numbers in the
code. This is what lets anyone see later whether 34.2 came from a caliper or from a guess.

**One coordinate system for the whole car.** x across the car, y along it, z up, with the origin on the chassis plate.
Model each part in its position in the car. Then an overlap check needs no placement step that can go wrong.

**Calculate, do not quote.** Run the scripts for speeds, ratios and clearances, also when the user's documents already
state a number. Web calculators and old notes differ; show the inputs with the result.

**Verified geometry is frozen.** Once an interface has been confirmed by a test print in the car, do not change it as a
side effect of another change. Ask first, and name what would need to be tested again.

## Workflow

```
- [ ] 1. Clarify: which car, which part, why, how will it be made
- [ ] 2. Collect the interfaces: what does the part touch, hold or pass close to
- [ ] 3. Write the parameter file; check_parameters.py lists what must be measured
- [ ] 4. Generate the part
- [ ] 5. Check the fit: overlap, clearance, tyres, drive line
- [ ] 6. Look at it: render or export a picture, compare with the request
- [ ] 7. Test print, then order
```

1. **Clarify.** Find out the car and its modifications, what is wrong with the present part, and the manufacturing
   route, because it decides the shape: flat plates are milled from a DXF, printed parts need walls and reamed bores.
   For a Carten T410R read [references/platform-carten-t410r.md](references/platform-carten-t410r.md) first.
2. **Collect the interfaces.** List the screw holes, contact faces, moving neighbours, cables and the tool access for
   each screw. Ask for all missing values in one message, each with the way to measure it
   ([references/measuring-a-kit.md](references/measuring-a-kit.md)).
3. **Parameter file.** Start from `assets/part_parameters.json`, or from `assets/plate_geometry.json` for a flat plate.
4. **Generate.** For a flat plate, `plate.py` does everything from the geometry file. For other parts start from
   `assets/generate_part.py`. Read [references/cadquery-notes.md](references/cadquery-notes.md) when a chamfer, fillet
   or boolean operation fails or gives a strange volume.
5. **Check.** Which check applies to which part, with limits that worked:
   [references/checks.md](references/checks.md). Without an assembly file of the car, say which checks were not possible
   instead of leaving them out silently.
6. **Look.** Numbers miss mirrored parts and countersinks on the wrong face. Check left and right, top and bottom, front
   and rear once against a picture.
7. **Test print, then order.** Read [references/manufacturing.md](references/manufacturing.md) before recommending a
   process or material. Run `check_parameters.py --release` before anything is ordered.

If the change touches the motor, pinion, spur gear, battery voltage or tyre size, also read
[references/drive-line.md](references/drive-line.md): a faster shaft can reach its critical speed.

## Scripts

They are in the folder `scripts` of this skill (`${CLAUDE_SKILL_DIR}/scripts`). Run them, there is no need to read them;
`--help` lists the options. They exit with code 1 when a check fails. Use the Python environment of the project if it has
one. If a package is missing, tell the user which one and point to the README of the plugin. Do not
install anything without asking.

| Script | Purpose |
|:---|:---|
| `check_parameters.py part_parameters.json [--release]` | Every dimension has a source; lists what must be measured |
| `plate.py geometry.json --out build/plate` | Checks holes and walls of a flat plate, writes STEP, STL and DXF |
| `check_fit.py part.step --assembly car.step` | Overlap and clearance to every part of the car; `--list` shows the part names |
| `tyre_clearance.py part.step --centre x,y,z ...` | Clearance to a tyre over steering angle and suspension travel |
| `gearing.py --kv --cells --pinion --spur --internal --tyre` | Final drive, shaft speed, theoretical top speed |
| `critical_speed.py --span --diameter [--support]` | Speed at which a driveshaft starts to whip |

Example: `python "${CLAUDE_SKILL_DIR}/scripts/plate.py" cad/plate/plate_geometry.json --out build/plate --density 1.6`

## Project layout

If the user has a project, follow its layout. For a new one, one folder per part keeps the source of a part next to its
result:

```
cad/<part>/<part>_parameters.json   dimensions with sources (edited by hand)
cad/<part>/<part>.step .stl .dxf    generated, never edited by hand
cad/assembly/car.step               all parts in the coordinates of the car
scripts/generate_<part>.py          reads the parameters, writes the files, runs the checks
pyproject.toml                      Python 3.12 or newer, cadquery, ezdxf, numpy
```

## Reporting a part

Finish with these points, short and with numbers:

- **Status:** one of `draft` (an interface rests on a photo or an assumption), `designed` (all interfaces measured, checks passed), `test printed`,
  `verified in the car`. Only the user can confirm the last two.
- **Result:** files, size, mass, material and process.
- **Checks:** which ran, the smallest clearance and to which part, and which did not run and why.
- **Measure before ordering:** the open values, each with how to measure it.
