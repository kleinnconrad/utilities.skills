# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["cadquery>=2.8"]
# ///
"""Template: generate a part from its parameter file, in the coordinates of the car.

The example is a bar on the chassis plate with threads for screws from below. Replace build() and checks().

Usage:
    uv run generate_part.py cad/bracket/bracket_parameters.json --out cad/bracket/bracket
"""
import argparse
import json
import sys
from pathlib import Path

import cadquery as cq


def load(path):
    """Values of the parameter file as a dict; a missing value stops the script with the name of the parameter."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))["parameters"]
    empty = [k for k, v in data.items() if v["value"] is None]
    if empty:
        sys.exit(f"no value yet, measure first: {', '.join(empty)}")
    return {k: v["value"] for k, v in data.items()}


def build(p):
    xs, ys = zip(*p["screw_holes"])
    x0, x1 = min(xs) - p["end_wall"], max(xs) + p["end_wall"]
    y, z = sum(ys) / len(ys), p["plate_top_z"]
    body = cq.Workplane("XY", origin=((x0 + x1) / 2, y, z)).box(x1 - x0, p["width"], p["height"],
                                                                centered=(True, True, False))
    # the bottom edges stay sharp: contact face on the chassis plate
    body = body.edges("|Z or >Z").chamfer(p["edge_chamfer"])
    for x, yh in p["screw_holes"]:
        # the tool starts 1 mm below the contact face, so that both solids share no face
        tool = cq.Solid.makeCylinder(p["tap_d"] / 2, p["thread_depth"] + 1, cq.Vector(x, yh, z - 1))
        body = body.cut(cq.Workplane(tool))
    return body.val()


def checks(solid, p):
    """Function of the part itself. Fit in the car: check_fit.py."""
    bad = []
    if not solid.isValid() or len(solid.Solids()) != 1:
        bad.append("not exactly one valid solid")
    if p["thread_depth"] > p["height"] - 1:
        bad.append("less than 1 mm of material above the threads")
    if p["end_wall"] < p["tap_d"] / 2 + 1.5:
        bad.append("wall beside the outer thread below 1.5 mm")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parameters")
    ap.add_argument("--out", required=True, help="output path without extension")
    args = ap.parse_args()
    p = load(args.parameters)
    solid = build(p)
    if bad := checks(solid, p):
        sys.exit("FAIL " + "\nFAIL ".join(bad))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    cq.Assembly(solid, name=Path(args.out).name).export(args.out + ".step")    # with a part name for check_fit.py
    cq.exporters.export(cq.Workplane(solid), args.out + ".stl", tolerance=0.01, angularTolerance=0.1)
    s = cq.importers.importStep(args.out + ".step").val()
    b = s.BoundingBox()
    print(f"wrote {args.out}.step and .stl: {b.xlen:.2f} x {b.ylen:.2f} x {b.zlen:.2f} mm, {s.Volume() / 1000:.2f} cm3")


if __name__ == "__main__":
    main()
