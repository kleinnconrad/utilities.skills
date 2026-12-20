# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["cadquery>=2.8"]
# ///
"""Clearance of a part to a tyre over the steering angle and the suspension travel.

An assembly shows the wheels straight ahead at ride height. A part that is clear there can still touch a turned tyre.
The tyre is a cylinder. It turns about a vertical kingpin axis (caster is neglected) and moves straight up and down
with the suspension, so keep some reserve in --clearance.

Coordinates: x across the car, y along the car, z up. Part and tyre use the same coordinates.

Usage (front tyre, turned 45 degrees both ways, 4 mm down and 6 mm up):
    uv run tyre_clearance.py build/splitter.step --centre 80.5,287.4,21.9 --diameter 64 --width 30 \\
        --kingpin 65.6,287.4 --steer 45 --travel=-4,6 --both-sides

Leave out --kingpin and --steer for a rear tyre. Exit code 1 if the clearance is too small.
"""
import argparse
import sys


def numbers(n):
    def parse(text):
        v = [float(q) for q in text.split(",")]
        if len(v) != n:
            raise argparse.ArgumentTypeError(f"{n} values separated by commas are required")
        return v
    return parse


def main():
    ap = argparse.ArgumentParser(description="Clearance of a part to a tyre.")
    ap.add_argument("part", help="STEP file")
    ap.add_argument("--centre", type=numbers(3), required=True, help="centre of the tyre x,y,z in mm")
    ap.add_argument("--diameter", type=float, required=True)
    ap.add_argument("--width", type=float, required=True)
    ap.add_argument("--kingpin", type=numbers(2), help="position of the kingpin axis x,y in mm")
    ap.add_argument("--steer", type=float, default=0.0, help="largest steering angle in degrees, both ways")
    ap.add_argument("--step", type=float, default=5.0, help="step of the steering angle in degrees (default 5)")
    ap.add_argument("--travel", type=numbers(2), default=[0.0, 0.0], help="travel of the wheel down,up in mm, for example -4,6")
    ap.add_argument("--both-sides", action="store_true", help="also check the tyre mirrored to -x")
    ap.add_argument("--clearance", type=float, default=3.0, help="required clearance in mm (default 3)")
    args = ap.parse_args()
    if args.steer and not args.kingpin:
        ap.error("--steer needs --kingpin")
    if args.step <= 0:
        ap.error("--step must be greater than 0")

    import cadquery as cq
    solids = cq.importers.importStep(args.part).solids().vals()
    if not solids:
        sys.exit(f"{args.part} has no solid")
    part = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)

    n = max(1, round(args.steer / args.step))
    angles = [args.steer * i / n for i in range(-n, n + 1)] if args.steer else [0.0]
    heights = sorted({args.travel[0], 0.0, args.travel[1]})
    worst = None
    for sx in (1, -1) if args.both_sides else (1,):
        x, y, z = sx * args.centre[0], args.centre[1], args.centre[2]
        tyre = cq.Solid.makeCylinder(args.diameter / 2, args.width, cq.Vector(x - args.width / 2, y, z), cq.Vector(1, 0, 0))
        for a in angles:
            t = tyre
            if a:
                kx, ky = sx * args.kingpin[0], args.kingpin[1]
                t = tyre.rotate(cq.Vector(kx, ky, 0), cq.Vector(kx, ky, 1), a)
            for dz in heights:
                d = part.distance(t.translate(cq.Vector(0, 0, dz)))
                if worst is None or d < worst[0]:
                    worst = (d, "right" if x > 0 else "left", a, dz)
    d, side, a, dz = worst
    ok = d >= args.clearance
    print(f"{'ok  ' if ok else 'FAIL'} smallest clearance {d:.2f} mm (required {args.clearance:g}) at the {side} tyre "
          f"(x {'>' if side == 'right' else '<'} 0), steering {a:+.0f} degrees, travel {dz:+g} mm")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
