# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=2.0"]
# ///
"""First bending critical speed of a centre driveshaft, with or without support bearings.

Near its critical speed a shaft whips. The shaft is an Euler-Bernoulli beam on two joints; each support bearing is
a spring at its position. Necks, joint play and damping are neglected, so treat the result as an estimate.

The stiffness of a printed support is the weak point of the calculation. A bearing held in an O-ring is soft
(50 to 150 N/mm is a usual estimate), so calculate a low and a high value rather than one number.

Usage:
    uv run critical_speed.py --span 168 --diameter 6 --shaft-rpm 29250
    uv run critical_speed.py --span 168 --diameter 6 --shaft-rpm 29250 --support 84 --stiffness 50,85,150
    uv run critical_speed.py --span 168 --diameter 6 --support 41.5 --support 88.5 --stiffness 85

Exit code 1 if --shaft-rpm is given and no result reaches the margin.
"""
import argparse
import math
import sys

import numpy as np

# modulus of elasticity in N/mm2, density in g/cm3
MATERIALS = {"aluminium": (69000.0, 2.70), "steel": (210000.0, 7.85), "titanium": (110000.0, 4.43)}


def critical_rpm(span, d, bore, e, rho, supports=(), k=None, mass=0.0, n=336):
    """Critical speed in rpm. supports: positions from one joint in mm; k: stiffness of each in N/mm (inf: rigid);
    mass: rotating mass at each support in g."""
    ei = e * math.pi * (d ** 4 - bore ** 4) / 64
    mu = rho * 1e-9 * math.pi * (d ** 2 - bore ** 2) / 4               # t/mm, with N, mm, s
    # nodes: evenly spaced, plus one exactly at each support
    x = np.unique(np.round(np.r_[np.linspace(0, span, n + 1), list(supports)], 9))
    nd = 2 * len(x)
    K, M = np.zeros((nd, nd)), np.zeros((nd, nd))
    for i, le in enumerate(np.diff(x)):
        s = slice(2 * i, 2 * i + 4)
        K[s, s] += ei / le ** 3 * np.array([[12, 6 * le, -12, 6 * le], [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2],
                                            [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]])
        M[s, s] += mu * le / 420 * np.array([[156, 22 * le, 54, -13 * le],
                                             [22 * le, 4 * le ** 2, 13 * le, -3 * le ** 2],
                                             [54, 13 * le, 156, -22 * le],
                                             [-13 * le, -3 * le ** 2, -22 * le, 4 * le ** 2]])
    fixed = {0, nd - 2}
    for p in supports:
        j = 2 * int(np.argmin(abs(x - p)))
        M[j, j] += mass * 1e-6
        if math.isinf(k):
            fixed.add(j)
        else:
            K[j, j] += k
    free = [i for i in range(nd) if i not in fixed]
    # symmetric form of the eigenvalue problem K v = w2 M v
    inv = np.linalg.inv(np.linalg.cholesky(M[np.ix_(free, free)]))
    w2 = np.linalg.eigvalsh(inv @ K[np.ix_(free, free)] @ inv.T)
    return math.sqrt(w2[w2 > 0].min()) * 60 / (2 * math.pi)


def main():
    ap = argparse.ArgumentParser(description="First bending critical speed of a driveshaft.")
    ap.add_argument("--span", type=float, required=True, help="distance between the two joints (pins) in mm")
    ap.add_argument("--diameter", type=float, required=True, help="outer diameter of the shaft in mm")
    ap.add_argument("--bore", type=float, default=0.0, help="inner diameter of a hollow shaft in mm")
    ap.add_argument("--material", choices=MATERIALS, default="aluminium")
    ap.add_argument("--support", type=float, action="append", default=[], help="position of a bearing from one joint in mm")
    ap.add_argument("--stiffness", default="50,85,150", help="stiffness of each support in N/mm, comma separated, or inf")
    ap.add_argument("--mass", type=float, default=2.0, help="rotating mass at each support in g (default 2)")
    ap.add_argument("--shaft-rpm", type=float, help="highest speed of the shaft (see gearing.py)")
    ap.add_argument("--margin", type=float, default=1.2, help="required ratio of critical speed to shaft speed (default 1.2)")
    args = ap.parse_args()
    if not 0 <= args.bore < args.diameter:
        ap.error("the bore must be smaller than the diameter")
    if any(not 0 < p < args.span for p in args.support):
        ap.error(f"a support must lie between 0 and {args.span:g} mm")

    e, rho = MATERIALS[args.material]
    cases = [("no support", (), None)]
    cases += [(f"{k.strip()} N/mm", args.support, float(k)) for k in args.stiffness.split(",")] if args.support else []
    print(f"{args.material} shaft {args.diameter:g} mm, {args.span:g} mm between the joints"
          + (f", supports at {', '.join(f'{p:g}' for p in args.support)} mm" if args.support else ""))
    passed = []
    for name, pos, k in cases:
        rpm = critical_rpm(args.span, args.diameter, args.bore, e, rho, pos, k, args.mass)
        note = ""
        if args.shaft_rpm:
            ratio = rpm / args.shaft_rpm
            ok = ratio >= args.margin
            passed.append(ok)
            note = f"  {ratio:.2f} x shaft speed  {'OK' if ok else 'TOO LOW'}"
        print(f"  {name:14} {rpm:8.0f} rpm{note}")
    if passed and not any(passed):
        sys.exit(1)


if __name__ == "__main__":
    main()
