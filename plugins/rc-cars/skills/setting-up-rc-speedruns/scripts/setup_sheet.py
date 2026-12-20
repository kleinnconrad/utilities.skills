# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Check a setup sheet, compare it with the previous one, and compare measured speeds with the theory.

Usage:
    uv run setup_sheet.py setup_sheets/4_setup_sheet.yaml
    uv run setup_sheet.py new.yaml --previous old.yaml
    uv run setup_sheet.py sheet.yaml --axle-rpm 11200 --volts 12.6      bench test, wheels in the air
    uv run setup_sheet.py sheet.yaml --speed 87 --volts 12.6            speed on the track (GPS)

A value that differs between left and right is written as {left: .., right: ..} or as two keys ending in _left and
_right. Exit code 1 if a check fails.
"""
import argparse
import math
import sys

import yaml

BENCH_OK = 0.95        # wheels in the air: share of KV x volts that a calibrated drive reaches (measured: 0.99)
ROAD_LOW = 0.70        # on the track: below this share, look for a limit before changing the gearing


def flatten(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from flatten(v, path + (str(k),))
    else:
        yield path, node


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (OSError, yaml.YAMLError) as e:
        sys.exit(f"cannot read {path}: {e}")
    props = (data or {}).get("properties")
    if not isinstance(props, dict):
        sys.exit(f'{path} has no "properties"')
    return dict(flatten(props))


def value(sheet, name):
    return next((v for p, v in sheet.items() if p[-1] == name), None)


def label(path):
    return ".".join(path[1:] or path)


def sides(sheet):
    """Pairs of left and right values: (name, left, right)."""
    for path, v in sheet.items():
        last = path[-1]
        if last == "left":
            other, name = path[:-1] + ("right",), label(path[:-1])
        elif last.endswith("_left"):
            other, name = path[:-1] + (last[:-4] + "right",), label(path[:-1] + (last[:-5],))
        else:
            continue
        if other in sheet:
            yield name, v, sheet[other]


def main():
    ap = argparse.ArgumentParser(description="Check and compare setup sheets of an RC car.")
    ap.add_argument("sheet")
    ap.add_argument("--previous", help="the setup sheet before the change")
    ap.add_argument("--axle-rpm", type=float, help="measured axle speed with the wheels in the air, full throttle")
    ap.add_argument("--speed", type=float, help="measured top speed in km/h")
    ap.add_argument("--volts", type=float, help="battery voltage at the measurement (default: 4.2 V per cell)")
    ap.add_argument("--tyre", type=float, help="tyre diameter in mm, if it is not in the sheet (tire_diameter_mm)")
    args = ap.parse_args()
    s, bad = load(args.sheet), []

    # geometry
    for name, left, right in sides(s):
        if "trim" in name or left is None or right is None:
            continue                                   # a steering trim may differ
        if left != right:
            bad.append(f"{name}: left {left}, right {right}. Set both sides equal before a run")
    front, rear = value(s, "ride_height_front_mm"), value(s, "ride_height_rear_mm")
    if front and rear and front > rear:
        bad.append(f"ride height: front {front} mm is higher than rear {rear} mm")

    # gearing
    pinion, spur, internal, stated, kv, cells = (value(s, k) for k in (
        "pinion_gear_t", "spur_gear_t", "internal_gear_ratio", "final_drive_ratio", "motor_kv", "lipo_cells"))
    tyre = args.tyre or value(s, "tire_diameter_mm")
    fdr = spur / pinion * internal if pinion and spur and internal else None
    if fdr and stated and abs(fdr - stated) > 0.015:
        bad.append(f"final drive ratio: the sheet says {stated}, {spur}/{pinion} x {internal} is {fdr:.2f}")

    for b in bad:
        print("FAIL", b)
    empty = [label(p) for p, v in s.items() if v is None]
    if empty:
        print(f"not filled in: {', '.join(empty)}")

    # theory against measurement
    volts = args.volts or (cells * 4.2 if cells else None)
    if fdr and kv and volts:
        rpm = kv * volts / fdr
        text = f"without load at {volts:.1f} V: axle {rpm:.0f} rpm"
        kmh = rpm * math.pi * tyre * 60 / 1e6 if tyre else None
        print(text + (f", {kmh:.0f} km/h with {tyre:g} mm tyres" if kmh else " (no tyre diameter: no speed)"))
        if args.axle_rpm:
            share = args.axle_rpm / rpm
            if share < BENCH_OK:
                bad.append("bench")
                print(f"FAIL bench test: {share:.0%} of the theory. Calibrate the throttle range of the ESC, check the end "
                      "points, the battery and the binding of the drive line")
            else:
                print(f"bench test: {share:.0%} of the theory, the drive gets full throttle")
        if args.speed and kmh:
            share = args.speed / kmh
            print(f"track: {args.speed:g} km/h is {share:.0%} of the speed without load"
                  + (". This is low: look for a limit (throttle calibration, track too short, trigger not at the stop, "
                     "battery) before changing the gearing" if share < ROAD_LOW else ""))
        elif args.speed:
            sys.exit("--speed needs the tyre diameter: --tyre")
    elif args.axle_rpm or args.speed:
        sys.exit("the sheet needs motor_kv, lipo_cells, pinion_gear_t, spur_gear_t and internal_gear_ratio")

    # comparison
    if args.previous:
        old = load(args.previous)
        diff = [(p, old.get(p), s.get(p)) for p in dict.fromkeys([*old, *s]) if old.get(p) != s.get(p)]
        noted = [d for d in diff if d[1] is None]          # written down for the first time: not necessarily changed
        changed = [d for d in diff if d[1] is not None]
        print(f"\nchanged since {args.previous}: {len(changed)}")
        for p, a, b in changed:
            print(f"  {label(p)}: {a} -> {b}")
        if noted:
            print("first noted: " + ", ".join(f"{label(p)} = {b}" for p, _, b in noted))
        if len(changed) > 1:
            print("more than one change: if the car drives differently, you cannot tell which one did it")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
