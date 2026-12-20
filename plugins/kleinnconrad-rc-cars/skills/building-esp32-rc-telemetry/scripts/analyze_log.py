"""Clean and evaluate telemetry logs (JSON lines of the logger, or the CSV file of log_to_csv.py).

Needs Python 3.12 or newer with pandas, numpy, matplotlib.

Usage:
    python analyze_log.py log_0001.jsonl
    python analyze_log.py log.csv --internal 2.47 --tyre 64 --out results

    --internal, --tyre   speed from the rpm of the centre shaft: ratio of shaft to wheel, tyre diameter in mm
    --out                telemetry.png, telemetry.csv, summary.json. The positions are left out of the CSV file, because
                         they show where you live and drive; --position keeps them

Invalid values are removed and counted, never used: -127 and 85 C of the DS18B20, position 0/0, GPS with few satellites,
jumps that no car can drive. Exit code 1 if nothing usable is left.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MAX_G = 2.5              # larger changes of the GPS speed are errors
FIELDS = ["ts", "rpm", "t_m", "t_e", "lat", "lng", "spd", "sat", "hdop", "utc"]


def read(path):
    """Records of a log and the number of broken lines."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    first = text.lstrip()[:1]
    if first and first != "{":
        return pd.read_csv(path), 0
    rows, broken = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            r["ts"] = int(r["ts"])
            rows.append(r)
        except (ValueError, KeyError, TypeError):
            broken += 1                       # cut off when the power went off
    return pd.DataFrame(rows), broken


def gps_period(g):
    """Seconds between two new GPS values, estimated while the speed changes. The log repeats the last value until then."""
    s = g["spd"].dropna()
    new = s[s.ne(s.shift())]
    new = new[new > 10]
    dt = g.loc[new.index, "t"].diff()
    return float(dt[dt < 3].median()) if (dt < 3).sum() >= 3 else 1.0


def clean(d, max_rpm):
    """Replace impossible values by missing ones. Returns the table and what was removed."""
    removed = {}

    def drop(column, mask, why):
        mask = mask & d[column].notna()
        if mask.any():
            removed[f"{column}: {why}"] = int(mask.sum())
            d.loc[mask, column] = np.nan
    for c in ("t_m", "t_e"):
        drop(c, d[c] <= -126, "sensor did not answer (-127)")
        drop(c, d[c] == 85, "start value of the sensor (85)")
    nowhere = (d["lat"] == 0) & (d["lng"] == 0)
    weak = (d["sat"] < 5) | (d["hdop"] > 4)
    for c in ("spd", "lat", "lng"):
        drop(c, nowhere, "no GPS fix")
        drop(c, weak, "fewer than 5 satellites or HDOP above 4")
    drop("rpm", d["rpm"] < 0, "negative")
    if max_rpm:
        drop("rpm", d["rpm"] > max_rpm, f"above {max_rpm:g}")
    for _, g in d.groupby("session"):
        r = g["rpm"]
        # the firmware takes the rpm over two records of 100 ms, so one burst of interference raises two of them
        n = 2 if g["t"].diff().median() <= 0.15 else 1
        near = pd.concat([pd.concat([r.shift(sign * i) for i in range(1, n + 1)], axis=1).min(axis=1) for sign in (1, -1)], axis=1).max(axis=1)
        drop("rpm", pd.Series(d.index.isin(g.index[(r > 1.5 * near) & (r - near > 3000)]), index=d.index), "short spike")
        s = g["spd"].dropna()
        run = s.ne(s.shift()).cumsum()        # the same value repeated until the next one counts once
        v = s.groupby(run).first()
        above = v - pd.concat([v.shift(1), v.shift(-1)], axis=1).max(axis=1)
        peak = above > MAX_G * 9.81 * 3.6 * gps_period(g)
        drop("spd", pd.Series(d.index.isin(s.index[run.map(peak)]), index=d.index), "jump that no car can drive")
    return removed


def sprint(t, v, target):
    """Shortest time from standing (below 2 km/h, the GPS is never quite still) to the target speed."""
    best, start = None, None
    for ti, vi in zip(t, v):
        if math.isnan(vi):
            continue
        if vi < 2:
            start = ti
        elif vi >= target and start is not None:
            best = ti - start if best is None else min(best, ti - start)
            start = None
    return best


def evaluate(g, args):
    s = {"records": len(g), "seconds": round(float(g["t"].iloc[-1] - g["t"].iloc[0]), 1)}
    step = g["t"].diff().median()
    s["records_per_second"] = round(1 / step, 1) if step and step > 0 else None
    s["gaps"] = int((g["t"].diff() > 3 * step).sum()) if step else 0
    s["gps_share"] = round(float(g["spd"].notna().mean()), 3)
    if step and step > 0:
        # the highest speed that was held for a second: the lowest record in that time. The window holds at least two GPS
        # values, so a single wrong one cannot raise it
        for c, name in (("spd", "gps"), ("v_rpm", "rpm")):
            seconds = max(1.0, 2 * gps_period(g)) if name == "gps" else 1.0
            held = g[c].rolling(max(2, math.ceil(seconds / step - 1e-6))).min().max() if c in g else math.nan
            if not math.isnan(held):
                s[f"top_speed_{name}_held"] = round(float(held), 1)
    v = g["spd"].dropna()
    if len(v):
        s["top_speed_gps"] = round(float(v.max()), 1)
        # a single value far above the speed that was held is a short peak or an error: the log cannot tell which
        s["top_speed_gps_confirmed"] = bool(v.max() <= 1.03 * s.get("top_speed_gps_held", 0) + 1)
        s["gps_values_per_second"] = round(1 / gps_period(g), 1) if (v > 10).sum() > 5 else None
        for k in (50, 100):
            z = sprint(g["t"], g["spd"], k)
            if z:
                s[f"seconds_0_to_{k}"] = round(z, 1)
    if g["rpm"].notna().any():
        s["max_rpm"] = int(g["rpm"].max())
    if "v_rpm" in g:
        s["top_speed_rpm"] = round(float(g["v_rpm"].max()), 1)
        both = g[(g["spd"] > 20) & (g["v_rpm"] > 20)]
        steady = both[both["v_rpm"].diff().abs() < 5]
        if len(steady) >= 5:
            s["rpm_speed_over_gps"] = round(float((steady["v_rpm"] / steady["spd"]).median()), 3)
    for c, name in (("t_m", "motor"), ("t_e", "esc")):
        if g[c].notna().any():
            s[f"max_temp_{name}"] = float(g[c].max())
    return s


def draw(d, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, grey, grid, blue, orange = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230"
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": ink, "xtick.color": grey, "ytick.color": grey})
    g = d[d["session"] == d.groupby("session").size().idxmax()]
    panels = [("Speed in km/h", [("spd", "GPS", blue)] + ([("v_rpm", "from the rpm", orange)] if "v_rpm" in d else [])),
              ("Shaft speed in rpm", [("rpm", "rpm", blue)]),
              ("Temperature in °C", [("t_m", "motor", blue), ("t_e", "ESC", orange)])]
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), dpi=130, sharex=True)
    for ax, (title, lines) in zip(axes, panels):
        for c, label, colour in lines:
            if g[c].notna().any():
                ax.plot(g["t"], g[c], color=colour, lw=1.8, label=label)
        ax.set_title(title, loc="left", fontsize=11)
        if len(lines) > 1 and ax.lines:
            ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, 1.16), ncols=2, fontsize=9)
        if not ax.lines:
            ax.text(0.5, 0.5, "no data", transform=ax.transAxes, ha="center", color=grey)
        ax.grid(axis="y", color=grid, lw=1)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(length=0)
    axes[0].set_ylim(bottom=0)
    axes[1].set_ylim(bottom=0)
    axes[2].set_xlabel("seconds since the start", color=grey)
    fig.tight_layout(h_pad=2)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description="Clean and evaluate RC telemetry logs.")
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--internal", type=float, help="ratio of the centre shaft to the wheels, for example 2.47")
    ap.add_argument("--tyre", type=float, help="tyre diameter in mm")
    ap.add_argument("--max-rpm", type=float, help="largest possible shaft speed (gearing.py): higher values are errors")
    ap.add_argument("--out", help="folder for the chart, the table and the summary")
    ap.add_argument("--position", action="store_true", help="keep the positions in the table")
    args = ap.parse_args()
    if bool(args.internal) != bool(args.tyre):
        ap.error("--internal and --tyre belong together")

    parts, session = [], 0
    for path in args.logs:
        d, broken = read(path)
        if broken:
            print(f"{path}: {broken} broken lines skipped (power off while writing)")
        if d.empty or "ts" not in d:
            print(f"{path}: no records")
            continue
        d["session"] = session + 1 + (d["ts"].diff() < 0).cumsum()       # the clock starts at 0 with every start
        session = int(d["session"].max())
        parts.append(d)
    if not parts:
        sys.exit(1)
    d = pd.concat(parts, ignore_index=True)
    for c in FIELDS:
        if c not in d:
            d[c] = np.nan
        elif c != "utc":
            d[c] = pd.to_numeric(d[c], errors="coerce").astype(float)
    d["t"] = d["ts"] / 1000
    removed = clean(d, args.max_rpm)
    if args.internal:
        d["v_rpm"] = d["rpm"] / args.internal * math.pi * args.tyre * 60 / 1e6

    for why, n in removed.items():
        print(f"removed {n:5d}  {why}")
    summary = {"removed": removed, "sessions": {}}
    for k, g in d.groupby("session"):
        s = summary["sessions"][int(k)] = evaluate(g, args)
        print(f"\nsession {k}: {s['seconds']} s, {s['records']} records, {s['records_per_second']} per second, {s['gaps']} gaps, "
              f"GPS valid in {s['gps_share']:.0%}")
        if "top_speed_gps_held" in s:
            print(f"  TOP SPEED (GPS, held for a second): {s['top_speed_gps_held']} km/h")
        if "top_speed_gps" in s:
            note = "" if s["top_speed_gps_confirmed"] else " (not held: a short peak or an error, do not report it as top speed)"
            print(f"  highest single GPS value {s['top_speed_gps']} km/h{note}")
            rate = s.get("gps_values_per_second")
            if rate and rate < 3:
                print(f"  the GPS gives only {rate} values per second: a short peak is probably higher than this")
        if "top_speed_rpm" in s:
            held = f", held for a second {s['top_speed_rpm_held']}" if "top_speed_rpm_held" in s else ""
            print(f"  from the rpm {s['top_speed_rpm']} km/h{held} (speed of the wheels, includes wheelspin)")
        ratio = s.get("rpm_speed_over_gps")
        if ratio:
            print(f"  rpm speed / GPS speed {ratio}" + (" as expected" if 0.97 <= ratio <= 1.08 else
                  ": check tyre diameter, internal ratio and pulses per revolution; above 1.08 also wheelspin"))
        print("  " + ", ".join(f"{name.replace('_', ' ')} {s[name]}" for name in
                               ("max_rpm", "seconds_0_to_50", "seconds_0_to_100", "max_temp_motor", "max_temp_esc") if name in s))
        if s.get("max_temp_motor", 0) > 80:
            print("  the motor was above 80 C: let it cool down, shorter gearing")
    if not (d["rpm"].notna().any() or d["spd"].notna().any() or d["t_m"].notna().any()):
        sys.exit("no usable values")
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        keep = ["session", "t", *[c for c in FIELDS[1:] if args.position or c not in ("lat", "lng")]] + (["v_rpm"] if "v_rpm" in d else [])
        d[keep].to_csv(out / "telemetry.csv", index=False)
        draw(d, out / "telemetry.png")
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"\nwrote telemetry.png, telemetry.csv{'' if args.position else ' (without positions)'} and summary.json to {out}")


if __name__ == "__main__":
    main()
