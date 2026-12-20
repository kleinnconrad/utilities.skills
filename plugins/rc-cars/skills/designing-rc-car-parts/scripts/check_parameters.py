# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check that every dimension of a part has a source, and list what must be measured before ordering.

A parameter file holds every dimension as {"value": ..., "source": ..., "note": ...}. Mark a dimension that has to
fit another part with "interface": true. See assets/part_parameters.json.

Usage:
    uv run check_parameters.py cad/battery_tray/battery_tray_parameters.json
    uv run check_parameters.py cad/*/*_parameters.json --release

--release is the gate before an order: it fails while an interface rests on a photo, an estimate or an assumption.
Exit code 1 if a check fails.
"""
import argparse
import glob
import json
import sys
from collections import Counter

# source: is it good enough for an interface?
SOURCES = {
    "caliper": True,        # measured on the real part
    "test_print": True,     # confirmed by a test print in the car
    "spec": True,           # data sheet or manual of the manufacturer
    "standard": True,       # standard part: screw, bearing, O-ring
    "user": True,           # given by the user without saying how
    "derived": True,        # calculated from other parameters: the note says from which
    "design": True,         # free choice of the designer
    "photo": False,         # read from a photo: about +-0.5 mm
    "assumption": False,    # typical value or guess
}


def walk(node, path=""):
    """All parameters below the key "parameters": (path, entry)."""
    if isinstance(node, dict) and "value" in node:
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    else:
        yield path, node


def check(path, release):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return [f"cannot read the file: {e}"], [], Counter()
    if not isinstance(data.get("parameters"), dict) or not data["parameters"]:
        return ['no "parameters" in the file'], [], Counter()
    own = data.get("source_codes", {})           # further sources that the file itself explains
    bad, todo, count = [], [], Counter()
    for name, p in walk(data["parameters"]):
        if not isinstance(p, dict):
            bad.append(f"{name}: a bare value; write it as value, source and note")
            continue
        src = p.get("source")
        count[src] += 1
        if src not in SOURCES and src not in own:
            bad.append(f"{name}: source {src!r} is not one of {', '.join(list(SOURCES) + list(own))}")
            continue
        if p["value"] is None:
            (bad if release else todo).append(f"{name}: no value yet. {p.get('note', '')}".strip())
            continue
        if src in ("derived", "assumption", "photo") and not p.get("note"):
            bad.append(f"{name}: the source {src} needs a note (from what, or why this value)")
        if not SOURCES.get(src, True):
            text = f"{name} = {p['value']} ({src}{', interface' if p.get('interface') else ''}). {p.get('note', '')}".strip()
            (bad if release and p.get("interface") else todo).append(text)
    return bad, todo, count


def main():
    ap = argparse.ArgumentParser(description="Check the sources of the dimensions of a part.")
    ap.add_argument("files", nargs="+", help="parameter files (JSON), wildcards allowed")
    ap.add_argument("--release", action="store_true", help="gate before an order: interfaces must be measured")
    args = ap.parse_args()
    files = [f for p in args.files for f in (sorted(glob.glob(p)) or [p])]
    failed = 0
    for path in files:
        bad, todo, count = check(path, args.release)
        failed += bool(bad)
        print(f"{path}: {sum(count.values())} dimensions ("
              + ", ".join(f"{n} {s}" for s, n in count.most_common()) + ")")
        for b in bad:
            print("  FAIL   ", b)
        for t in todo:
            print("  MEASURE", t)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
