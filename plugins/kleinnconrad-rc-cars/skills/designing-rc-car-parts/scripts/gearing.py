"""Gearing of an RC car: final drive, speeds of the motor, centre shaft and axle, theoretical top speed.

All speeds are without load: the motor turns at KV x voltage. The car is slower on the road.

    final drive = spur / pinion x internal ratio
    shaft rpm   = KV x V x pinion / spur            (a centre shaft that turns with the spur gear)
    axle rpm    = KV x V / final drive
    km/h        = axle rpm x pi x tyre diameter x 60 / 1e6

Needs Python 3.12 or newer, no packages.

Usage:
    python gearing.py --kv 3700 --cells 3 --spur 68 --pinion 43 --internal 2.47 --tyre 64
    python gearing.py --kv 3700 --cells 3 --spur 68 --pinion 38-46 --internal 2.47 --tyre 64 --target 130
"""
import argparse
import math
import sys

NOMINAL, FULL = 3.7, 4.2       # V per LiPo cell


def teeth(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def positive(text):
    v = float(text)
    if not v > 0:
        raise argparse.ArgumentTypeError(f"{text} is not greater than 0")
    return v


def gearing(kv, volts, pinion, spur, internal, tyre):
    fdr = spur / pinion * internal
    motor = kv * volts
    axle = motor / fdr
    return {"fdr": fdr, "motor": motor, "shaft": motor * pinion / spur, "axle": axle,
            "kmh": axle * math.pi * tyre * 60 / 1e6}


def main():
    ap = argparse.ArgumentParser(description="Gearing and theoretical top speed without load.")
    ap.add_argument("--kv", type=positive, required=True, help="motor KV in rpm per volt")
    v = ap.add_mutually_exclusive_group(required=True)
    v.add_argument("--cells", type=int, help="LiPo cells: calculates at 3.7 V and 4.2 V per cell")
    v.add_argument("--volts", type=positive, help="one voltage")
    ap.add_argument("--pinion", type=teeth, required=True, help="teeth, for example 43 or 38-46 or 41,43,45")
    ap.add_argument("--spur", type=int, required=True, help="teeth of the spur gear")
    ap.add_argument("--internal", type=positive, required=True, help="internal ratio of the car")
    ap.add_argument("--tyre", type=positive, required=True, help="tyre diameter in mm")
    ap.add_argument("--target", type=positive, help="target speed in km/h: names the smallest pinion that reaches it")
    args = ap.parse_args()

    volts = [args.volts] if args.volts else [args.cells * NOMINAL, args.cells * FULL]
    print(f"KV {args.kv:g}, spur {args.spur}T, internal ratio {args.internal:g}, tyre {args.tyre:g} mm, without load\n")
    print("pinion  final drive  1/FDR      volts  motor rpm  shaft rpm   axle rpm     km/h")
    reached = {}
    for p in args.pinion:
        for u in volts:
            r = gearing(args.kv, u, p, args.spur, args.internal, args.tyre)
            print(f"{p:5d}T  {r['fdr']:11.2f}  {100 / r['fdr']:4.1f} %  {u:7.1f} V  {r['motor']:9.0f}  {r['shaft']:9.0f}  "
                  f"{r['axle']:9.0f}  {r['kmh']:7.1f}")
            if args.target and r["kmh"] >= args.target:
                reached.setdefault(u, p)
    if args.target:
        print()
        for u in volts:
            p = reached.get(u)
            smallest = p == min(args.pinion) and len(args.pinion) > 1
            print(f"{args.target:g} km/h at {u:.1f} V: " + ("not reached with these pinions" if not p else
                  f"already with {p}T, the smallest one tested: start lower to find the limit" if smallest else f"from {p}T"))
        if not reached:
            sys.exit(1)


if __name__ == "__main__":
    main()
