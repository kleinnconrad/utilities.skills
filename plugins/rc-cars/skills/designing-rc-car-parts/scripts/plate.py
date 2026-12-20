# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["cadquery>=2.8", "ezdxf>=1.4", "numpy>=2.0"]
# ///
"""Check a flat plate (chassis plate, top brace, splitter) and write it as STEP, STL and DXF.

Input: a geometry JSON file in millimetres, seen from above, bottom face at z = 0.

    {"thickness": 2.0, "hole_d": 3.2, "csk_d": 6.2, "csk_angle": 90,
     "outline": <contour>, "cutouts": {"motor_window": <contour>},
     "holes": [{"id": "H01", "x": 15.9, "y": 5.0}]}

A contour is one of:
    {"rect": [x0, y0, x1, y1], "radius": 3}
    {"polygon": [[x, y], ...], "radius": 3}      radius: one value, or one per corner (0 = sharp)
    {"circle": [x, y, r]}
    [{"type": "line", "start": [x, y], "end": [x, y]},
     {"type": "arc", "start": ..., "mid": ..., "end": ..., "center": ..., "r": ...}, ...]

A hole may override hole_d and csk_d with its own "d" and "csk_d". Countersinks are on the bottom face.

Usage:
    uv run plate.py geometry.json --out build/chassis_plate
    uv run plate.py geometry.json --check-only

Exit code 1 if a check fails; no files are written then.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

EPS = 1e-6
CLOSED_TOL = 0.01          # mm, largest gap between two neighbouring primitives


# ---------------------------------------------------------------- contours
def line(a, b):
    return {"type": "line", "start": list(map(float, a)), "end": list(map(float, b))}


def arc(a, mid, b, centre, r):
    return {"type": "arc", "start": list(map(float, a)), "mid": list(map(float, mid)), "end": list(map(float, b)),
            "center": list(map(float, centre)), "r": float(r)}


def rounded_polygon(points, radii):
    """Closed contour through the points with a fillet at each corner."""
    pts = [np.array(p, float) for p in points]
    n = len(pts)
    if n < 3:
        raise ValueError("a polygon needs at least 3 points")
    radii = [float(radii)] * n if np.isscalar(radii) else [float(r) for r in radii]
    if len(radii) != n:
        raise ValueError(f"{len(radii)} radii for {n} corners")
    corners, used = [], []
    for i, (v, r) in enumerate(zip(pts, radii)):
        a, b = pts[i - 1], pts[(i + 1) % n]
        u1, u2 = (a - v) / np.linalg.norm(a - v), (b - v) / np.linalg.norm(b - v)
        half = math.acos(float(np.clip(u1 @ u2, -1, 1))) / 2
        if r <= 0 or abs(half - math.pi / 2) < 1e-9:
            corners.append((v, None, v))
            used.append(0.0)
            continue
        t = r / math.tan(half)
        centre = v + (u1 + u2) / np.linalg.norm(u1 + u2) * r / math.sin(half)
        mid = centre + (v - centre) / np.linalg.norm(v - centre) * r
        corners.append((v + u1 * t, (mid, centre, r), v + u2 * t))
        used.append(t)
    prims = []
    for i in range(n):
        j = (i + 1) % n
        side = np.linalg.norm(pts[j] - pts[i])
        if used[i] + used[j] > side + EPS:
            raise ValueError(f"the radii at corners {i + 1} and {j + 1} do not fit on the side of {side:.2f} mm")
        start, curve, end = corners[i]
        if curve:
            prims.append(arc(start, curve[0], end, curve[1], curve[2]))
        if np.linalg.norm(corners[j][0] - end) > EPS:
            prims.append(line(end, corners[j][0]))
    return prims


def expand(contour):
    """Any accepted contour form as a list of line and arc primitives."""
    if isinstance(contour, list):
        return contour
    if "rect" in contour:
        x0, y0, x1, y1 = contour["rect"]
        return rounded_polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], contour.get("radius", 0))
    if "polygon" in contour:
        return rounded_polygon(contour["polygon"], contour.get("radius", 0))
    if "circle" in contour:
        x, y, r = contour["circle"]
        c = (x, y)
        return [arc((x + r, y), (x, y + r), (x - r, y), c, r), arc((x - r, y), (x, y - r), (x + r, y), c, r)]
    raise ValueError("a contour needs rect, polygon, circle or a list of primitives")


def polyline(prims, arc_steps=48):
    """Closed polyline of a contour: lines exact, arcs sampled."""
    pts = []
    for p in prims:
        if p["type"] == "line":
            pts.append(p["start"])
            continue
        c = np.array(p["center"], float)
        a0, am, a1 = (math.atan2(p[k][1] - c[1], p[k][0] - c[0]) for k in ("start", "mid", "end"))
        sm, se = (am - a0) % (2 * math.pi), (a1 - a0) % (2 * math.pi)
        sweep = se if sm < se else se - 2 * math.pi
        pts += [(c + p["r"] * np.array([math.cos(a0 + sweep * k / arc_steps), math.sin(a0 + sweep * k / arc_steps)])).tolist()
                for k in range(arc_steps)]
    return np.array(pts, float)


def inside(poly, q):
    """Ray casting: is the point q inside the closed polyline."""
    x, y = q
    a, b = poly, np.roll(poly, -1, axis=0)
    cross = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return bool(np.count_nonzero(cross & (x < xi)) % 2)


def distance(poly, q):
    """Smallest distance of the point q to the closed polyline."""
    a, b, q = poly, np.roll(poly, -1, axis=0), np.array(q, float)
    ab = b - a
    t = np.clip(((q - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
    return float(np.linalg.norm(a + ab * t[:, None] - q, axis=1).min())


# ---------------------------------------------------------------- checks
def load(path):
    g = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = [k for k in ("thickness", "outline") if k not in g]
    if missing:
        raise ValueError(f"missing in {path}: {', '.join(missing)}")
    g["outline"] = expand(g["outline"])
    g["cutouts"] = {k: expand(c) for k, c in (g.get("cutouts") or {}).items()}
    g.setdefault("holes", [])
    if g["holes"] and "hole_d" not in g and any("d" not in h for h in g["holes"]):
        raise ValueError('hole_d is missing and not every hole has its own "d"')
    return g


def hole_size(g, h):
    return float(h.get("d", g.get("hole_d", 0))), float(h.get("csk_d", g.get("csk_d", 0)) or 0)


def check(g, min_wall):
    """List of problems: open contours, holes outside the material, thin walls beside a through hole, countersinks
    that break out. A countersink may come close to an edge (kit plates do that), but not cross it."""
    bad = []
    for name, prims in [("outline", g["outline"])] + list(g["cutouts"].items()):
        for p, q in zip(prims, prims[1:] + prims[:1]):
            gap = math.dist(p["end"], q["start"])
            if gap > CLOSED_TOL:
                bad.append(f"{name}: gap of {gap:.3f} mm at ({p['end'][0]:.2f}, {p['end'][1]:.2f})")
    outline = polyline(g["outline"])
    cuts = {k: polyline(c) for k, c in g["cutouts"].items()}
    for name, c in cuts.items():
        if not all(inside(outline, q) for q in c[::4]):
            bad.append(f"cutout {name} leaves the outline")
    ids = [h.get("id", f"#{i + 1}") for i, h in enumerate(g["holes"])]
    for name in sorted({i for i in ids if ids.count(i) > 1}):
        bad.append(f"hole id {name} is used more than once")
    for i, (hid, h) in enumerate(zip(ids, g["holes"])):
        q, (d, csk) = (h["x"], h["y"]), hole_size(g, h)
        if not inside(outline, q):
            bad.append(f"hole {hid} lies outside the outline")
            continue
        where = next((k for k, c in cuts.items() if inside(c, q)), None)
        if where:
            bad.append(f"hole {hid} lies in the cutout {where}")
            continue
        for name, c in [("the outline", outline)] + [(f"the cutout {k}", c) for k, c in cuts.items()]:
            edge = distance(c, q)
            if edge - d / 2 < min_wall:
                bad.append(f"hole {hid}: wall of {edge - d / 2:.2f} mm to {name} (required {min_wall:g} mm)")
            elif edge < csk / 2:
                bad.append(f"hole {hid}: the countersink crosses {name} by {csk / 2 - edge:.2f} mm")
        for hid2, h2 in list(zip(ids, g["holes"]))[i + 1:]:
            (d2, csk2), apart = hole_size(g, h2), math.dist(q, (h2["x"], h2["y"]))
            if apart - (d + d2) / 2 < min_wall:
                bad.append(f"holes {hid} and {hid2}: wall of {apart - (d + d2) / 2:.2f} mm (required {min_wall:g} mm)")
            elif apart < (csk + csk2) / 2:
                bad.append(f"holes {hid} and {hid2}: the countersinks overlap by {(csk + csk2) / 2 - apart:.2f} mm")
    return bad


# ---------------------------------------------------------------- files
def solid(g):
    import cadquery as cq

    def wire(prims, z):
        wp = cq.Workplane("XY").workplane(offset=z).moveTo(*prims[0]["start"])
        for p in prims:
            if p["type"] == "line":
                if math.dist(p["start"], p["end"]) > EPS:
                    wp = wp.lineTo(*p["end"])
            else:
                wp = wp.threePointArc(tuple(p["mid"]), tuple(p["end"]))
        return wp.close()

    t = float(g["thickness"])
    body = wire(g["outline"], 0).extrude(t)
    for c in g["cutouts"].values():
        body = body.cut(wire(c, -1).extrude(t + 2))
    k = math.tan(math.radians(g.get("csk_angle", 90) / 2))
    s = body.val()
    for h in g["holes"]:
        d, csk = hole_size(g, h)
        r, rc = d / 2, csk / 2
        s = s.cut(cq.Solid.makeCylinder(r, t + 2, cq.Vector(h["x"], h["y"], -1)))
        if rc > r:
            # the cone starts 0.5 mm below the face, so that the cut has no face in common with the plate
            s = s.cut(cq.Solid.makeCone(rc + 0.5 * k, r, (rc - r) / k + 0.5, cq.Vector(h["x"], h["y"], -0.5),
                                        cq.Vector(0, 0, 1)))
    return s


def dxf(g, path):
    """DXF for 2D milling. Layers OUTLINE, CUTOUT, HOLE_THROUGH; CSK_BOTTOM_INFO is information only."""
    import ezdxf
    from ezdxf import units

    doc = ezdxf.new("R2010", setup=True)
    doc.units = units.MM
    doc.header["$MEASUREMENT"] = 1
    for name, colour in (("OUTLINE", 7), ("CUTOUT", 7), ("HOLE_THROUGH", 1), ("CSK_BOTTOM_INFO", 3)):
        doc.layers.add(name, color=colour)
    msp = doc.modelspace()

    def add(prims, layer):
        for p in prims:
            if p["type"] == "line":
                if math.dist(p["start"], p["end"]) > EPS:
                    msp.add_line(p["start"], p["end"], dxfattribs={"layer": layer})
                continue
            c = p["center"]
            a0, am, a1 = (math.degrees(math.atan2(p[k][1] - c[1], p[k][0] - c[0])) for k in ("start", "mid", "end"))
            if not (am - a0) % 360 < (a1 - a0) % 360:          # DXF arcs run counterclockwise
                a0, a1 = a1, a0
            msp.add_arc(c, p["r"], a0, a1, dxfattribs={"layer": layer})

    add(g["outline"], "OUTLINE")
    for c in g["cutouts"].values():
        add(c, "CUTOUT")
    for h in g["holes"]:
        d, csk = hole_size(g, h)
        msp.add_circle((h["x"], h["y"]), d / 2, dxfattribs={"layer": "HOLE_THROUGH"})
        if csk > d:
            msp.add_circle((h["x"], h["y"]), csk / 2, dxfattribs={"layer": "CSK_BOTTOM_INFO"})
    doc.saveas(path)


def main():
    ap = argparse.ArgumentParser(description="Check a flat plate and write it as STEP, STL and DXF.")
    ap.add_argument("geometry", help="geometry JSON file")
    ap.add_argument("--out", help="output path without extension")
    ap.add_argument("--min-wall", type=float, default=1.5,
                    help="smallest wall beside a through hole in mm (default 1.5)")
    ap.add_argument("--density", type=float, help="density in g/cm3 for the mass (carbon 1.6, 6082 2.70, 7075 2.81)")
    ap.add_argument("--check-only", action="store_true", help="run the checks, write nothing")
    args = ap.parse_args()
    if not args.check_only and not args.out:
        ap.error("--out is required (or use --check-only)")

    try:
        g = load(args.geometry)
        bad = check(g, args.min_wall)
    except (ValueError, KeyError, json.JSONDecodeError, FileNotFoundError) as e:
        sys.exit(f"cannot read the geometry: {type(e).__name__}: {e}")
    for b in bad:
        print("FAIL", b)
    if bad:
        sys.exit(1)
    print(f"checks passed: {len(g['holes'])} holes, {len(g['cutouts'])} cutouts, walls of at least {args.min_wall:g} mm")
    if args.check_only:
        return

    import cadquery as cq
    s = solid(g)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    step, stl = str(out) + ".step", str(out) + ".stl"
    cq.Assembly(s, name=out.name).export(step)          # with a part name, which check_fit.py reports
    cq.exporters.export(cq.Workplane(s), stl, tolerance=0.01, angularTolerance=0.1)
    dxf(g, str(out) + ".dxf")
    # read the STEP file back: the report describes what was written, not what was meant
    solids = cq.importers.importStep(step).solids().vals()
    if len(solids) != 1 or not solids[0].isValid():
        sys.exit(f"FAIL the STEP file has {len(solids)} solids or is not valid")
    bb, vol = solids[0].BoundingBox(), solids[0].Volume() / 1000
    mass = f", {vol * args.density:.0f} g" if args.density else ""
    print(f"wrote {step}, .stl, .dxf: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm, {vol:.2f} cm3{mass}")


if __name__ == "__main__":
    main()
