# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["cadquery>=2.8"]
# ///
"""Check a new part against an assembly of the car: overlaps and clearances.

Both files are STEP files in the same coordinates. The part names come from the assembly file.

Usage:
    uv run check_fit.py build/battery_tray.step --assembly car.step
    uv run check_fit.py build/tray.step --assembly car.step --replaces "old_tray" --contact chassis_plate --clearance 0.5

    --replaces   parts that the new part takes the place of: left out
    --contact    parts that the new part is meant to touch: no clearance required, overlaps still fail
    --list       print the part names of the assembly and stop

Names match without regard to case, "_" equals a space, and a fragment is enough ("sway bar" matches all sway bars).
Exit code 1 if a part overlaps or is too close.
"""
import argparse
import sys


def norm(name):
    return name.lower().replace("_", " ").strip()


def matches(name, patterns):
    return any(norm(p) in norm(name) for p in patterns)


def read_assembly(path):
    """Parts of an assembly STEP file in their positions: list of (name, shape)."""
    import cadquery as cq
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label, TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool

    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if reader.ReadFile(str(path)) != IFSelect_RetDone or not reader.Transfer(doc):
        sys.exit(f"cannot read {path}")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def name_of(label):
        a = TDataStd_Name()
        return a.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), a) else ""

    out = []

    def walk(label, loc, fallback):
        here = loc.Multiplied(tool.GetLocation_s(label))
        ref = TDF_Label()
        target = ref if tool.GetReferredShape_s(label, ref) else label
        name = name_of(label) or name_of(target) or fallback
        if tool.IsAssembly_s(target):
            parts = TDF_LabelSequence()
            tool.GetComponents_s(target, parts)
            for i in range(1, parts.Length() + 1):
                walk(parts.Value(i), here, name)
            return
        out.append((name, cq.Shape.cast(tool.GetShape_s(target).Moved(here))))

    roots = TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    for i in range(1, roots.Length() + 1):
        walk(roots.Value(i), TopLoc_Location(), "part")
    return out


def main():
    ap = argparse.ArgumentParser(description="Overlaps and clearances of a part in an assembly.")
    ap.add_argument("part", nargs="?", help="STEP file of the new part, in the coordinates of the assembly")
    ap.add_argument("--assembly", required=True, help="STEP file of the car")
    ap.add_argument("--replaces", action="append", default=[], metavar="NAME")
    ap.add_argument("--contact", action="append", default=[], metavar="NAME")
    ap.add_argument("--clearance", type=float, default=0.5, help="required clearance in mm (default 0.5)")
    ap.add_argument("--max-overlap", type=float, default=0.001, help="largest accepted overlap in mm3 (default 0.001)")
    ap.add_argument("--report", type=float, default=5.0, help="list parts nearer than this in mm (default 5)")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    parts = read_assembly(args.assembly)
    if args.list:
        for name, s in parts:
            b = s.BoundingBox()
            print(f"{name}: x {b.xmin:.1f} to {b.xmax:.1f}, y {b.ymin:.1f} to {b.ymax:.1f}, z {b.zmin:.1f} to {b.zmax:.1f}")
        return
    if not args.part:
        ap.error("the STEP file of the part is missing")
    for opt in ("replaces", "contact"):
        for p in getattr(args, opt):
            if not any(matches(n, [p]) for n, _ in parts):
                sys.exit(f'--{opt} "{p}" matches no part of the assembly; --list shows the names')

    import cadquery as cq
    solids = cq.importers.importStep(args.part).solids().vals()
    if not solids:
        sys.exit(f"{args.part} has no solid")
    if not all(s.isValid() for s in solids):
        sys.exit(f"{args.part} has an invalid solid")
    new = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)
    nb, reach = new.BoundingBox(), max(args.report, args.clearance)

    def apart(b):
        """Distance of the bounding boxes: never larger than the distance of the parts."""
        gaps = [max(getattr(b, a + "min") - getattr(nb, a + "max"), getattr(nb, a + "min") - getattr(b, a + "max"), 0)
                for a in "xyz"]
        return sum(g * g for g in gaps) ** 0.5

    rows, failed, checked = [], 0, 0
    for name, s in parts:
        if matches(name, args.replaces):
            continue
        checked += 1
        if apart(s.BoundingBox()) > reach:
            continue
        dist = new.distance(s)
        if dist > reach:
            continue
        overlap = sum(v.Volume() for v in new.intersect(s).Solids()) if dist < 1e-6 else 0.0
        touch = matches(name, args.contact)
        if overlap > args.max_overlap:
            verdict, bad = f"FAIL overlap {overlap:.3f} mm3", True
        elif dist < args.clearance and not touch:
            verdict, bad = f"FAIL {dist:.2f} mm (required {args.clearance:g})", True
        else:
            verdict, bad = ("ok   contact" if dist < 1e-6 else f"ok   {dist:.2f} mm"), False
        failed += bad
        rows.append((not bad, dist, f"  {verdict:34} {name}"))
    for _, _, text in sorted(rows):
        print(text)
    if not checked:
        sys.exit("no part of the assembly was checked")
    print(f"{checked} parts checked, {failed} failed, {checked - len(rows)} farther than {reach:g} mm")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
