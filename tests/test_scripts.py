# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Run the scripts of the skills and compare them with known values: the T410R project, textbooks, data with a known answer.

Usage (from the root directory of the repository): uv run tests/test_scripts.py
"""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RC, STATS = ROOT / "plugins/rc-cars/skills", ROOT / "plugins/statistical-modeling/skills"
DESIGN, SETUP = RC / "designing-rc-car-parts", RC / "setting-up-rc-speedruns"
MODEL, SAMPLE = STATS / "building-logistic-regression-models", STATS / "drawing-samples-for-modeling"
CHURN = ROOT / "plugins/statistical-modeling/evals/churn-model-with-leak/files/churn.csv"     # invented, with a planted leak
TMP = Path(tempfile.mkdtemp())

BAD_PLATE = {"thickness": 2, "hole_d": 3.2, "csk_d": 6.2, "outline": {"rect": [-50, 0, 50, 200]},
             "cutouts": {"window": {"rect": [10, 50, 40, 100]}},
             "holes": [{"id": "A", "x": 25, "y": 70}, {"id": "B", "x": 48, "y": 10}]}
SHEET = """properties:
  g: {spring_preload_mm: {front_left: %s, front_right: 5}, tire_diameter_mm: 64}
  d: {pinion_gear_t: 43, spur_gear_t: 72, internal_gear_ratio: 2.47, lipo_cells: 3, motor_kv: 3700}
"""

# name, script, arguments, exit code, text that must be in the output
CASES = [
    ("gearing: 43T/68T on 3S", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 43 --internal 2.47 --tyre 64", 0, ["3.91", "25.6 %", "144.0"]),
    ("gearing: 130 km/h at 11.1 V from 45T", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 41-46 --internal 2.47 --tyre 64 --target 130", 0, ["11.1 V: from 45T"]),
    ("critical speed: one support at mid-span", DESIGN / "scripts/critical_speed.py",
     "--span 168 --diameter 6 --support 84 --stiffness 50,85,inf", 0, ["25321", "32063", "37412", "101285"]),
    ("critical speed: too low fails", DESIGN / "scripts/critical_speed.py",
     "--span 168 --diameter 6 --shaft-rpm 29250", 1, ["TOO LOW"]),
    ("plate: stock plate of the T410R", DESIGN / "scripts/plate.py",
     f"{DESIGN / 'assets/carten-t410r/chassis_plate_geometry.json'} --out {TMP / 'stock'}", 0,
     ["36 holes", "99.98 x 325.61 x 2.00"]),
    ("plate: holes in the window and at the edge fail", DESIGN / "scripts/plate.py",
     f"{TMP / 'bad.json'} --check-only", 1, ["hole A lies in the cutout window", "hole B: wall of 0.40 mm"]),
    ("template: part and parameters", DESIGN / "assets/generate_part.py",
     f"{DESIGN / 'assets/part_parameters.json'} --out {TMP / 'bracket'}", 0, ["48.00 x 10.00 x 12.00"]),
    ("parameters: draft is accepted", DESIGN / "scripts/check_parameters.py",
     f"{DESIGN / 'assets/part_parameters.json'}", 0, ["MEASURE screw_holes"]),
    ("parameters: release with an assumed interface fails", DESIGN / "scripts/check_parameters.py",
     f"{DESIGN / 'assets/part_parameters.json'} --release", 1, ["FAIL    screw_holes"]),
    ("setup sheet: bench test of March 2026", SETUP / "scripts/setup_sheet.py",
     f"{TMP / 'good.yaml'} --axle-rpm 11200 --volts 12.6", 0, ["99% of the theory"]),
    ("setup sheet: unequal preload fails", SETUP / "scripts/setup_sheet.py", f"{TMP / 'bad.yaml'}", 1, ["left 3, right 5"]),
    ("sample size: Cochran", SAMPLE / "scripts/sample_size.py", "proportion --error 0.05", 0, ["385 rows"]),
    ("sample size: finite population", SAMPLE / "scripts/sample_size.py",
     "proportion --error 0.05 --population 1000", 0, ["278 rows"]),
    ("sample size: published example of Riley et al.", SAMPLE / "scripts/sample_size.py",
     "model --event-rate 0.174 --parameters 24 --r2 0.288", 0, ["623 rows", "662 rows", "221 rows"]),
    ("sample size: two groups", SAMPLE / "scripts/sample_size.py", "compare --base 0.10 --other 0.12", 0, ["3841 rows per group"]),
    ("sample size: confidence as a share fails", SAMPLE / "scripts/sample_size.py",
     "proportion --error 0.05 --confidence 0.95", 2, ["percentage between 50 and 100"]),
    ("sample: exact size", SAMPLE / "scripts/draw_sample.py", f"{CHURN} --n 385 --out {TMP / 'srs.csv'}", 0, ["385 of 6076 rows"]),
    ("sample: all events and the intercept", SAMPLE / "scripts/draw_sample.py",
     f"{CHURN} --keep-events churned_90d --ratio 4 --out {TMP / 'cc.csv'}", 0, ["412 events and 1648 of 5664", "-1.2346"]),
    ("sample: one quarter per customer, then all events", SAMPLE / "scripts/draw_sample.py",
     f"{CHURN} --one-row-per customer_id --time snapshot_date --keep-events churned_90d --ratio 4 --out {TMP / 'one.csv'}", 0,
     ["one random snapshot_date of 11 per customer_id", "non-events"]),
    ("sample: entities", SAMPLE / "scripts/draw_sample.py",
     f"{CHURN} --n 100 --group customer_id --out {TMP / 'ent.csv'}", 0, ["random customer_id"]),
    ("audit: the planted leak fails", MODEL / "scripts/audit_data.py",
     f"{CHURN} --target churned_90d --features all --time snapshot_date --horizon 90 --group customer_id", 1,
     ["FAIL retention_offer_sent"]),
    ("validation: honest churn model passes, with chart", MODEL / "scripts/validate_logit.py",
     f"{CHURN} --target churned_90d --features plan,tenure_months,usage_gb,support_calls_90d --time snapshot_date "
     f"--horizon 90 --group customer_id --block Q --test-blocks 6 --boot 300 --out {TMP / 'model'}", 0,
     ["PASSED (gate on auc)", "wrote uplift_chart.png"]),
    ("validation: a variable without information does not pass", MODEL / "scripts/validate_logit.py",
     f"{CHURN} --target churned_90d --features region --time snapshot_date --horizon 90 --group customer_id --block Q "
     "--test-blocks 6 --boot 300", 1, ["NOT PASSED"]),
    ("setup sheet: template", SETUP / "scripts/setup_sheet.py", f"{SETUP / 'assets/setup_sheet.yaml'}", 0, ["not filled in"]),
]
# need the parts of the first group
FIT = [
    ("fit: a part on its own plate, contact allowed", DESIGN / "scripts/check_fit.py",
     f"{TMP / 'bracket.step'} --assembly {TMP / 'stock.step'} --contact stock --max-overlap 0.001", 0, ["contact"]),
    ("fit: contact not allowed fails", DESIGN / "scripts/check_fit.py",
     f"{TMP / 'bracket.step'} --assembly {TMP / 'stock.step'}", 1, ["FAIL 0.00 mm"]),
    ("tyre: clear at full lock", DESIGN / "scripts/tyre_clearance.py",
     f"{TMP / 'stock.step'} --centre 80.5,284.9,23.9 --diameter 64 --width 30 --kingpin 65.6,284.9 --steer 30", 0, ["ok"]),
    ("tyre: too close fails", DESIGN / "scripts/tyre_clearance.py",
     f"{TMP / 'stock.step'} --centre 50,284.9,23.9 --diameter 64 --width 30", 1, ["FAIL"]),
]


def run(case):
    name, script, args, code, texts = case
    r = subprocess.run(["uv", "run", "-q", str(script), *args.split()], capture_output=True, text=True, encoding="utf-8")
    out = r.stdout + r.stderr
    missing = [t for t in texts if t not in out]
    ok = r.returncode == code and not missing
    return ok, name, "" if ok else f"exit {r.returncode} (expected {code}), missing {missing}\n{out[-800:]}"


def documents():
    """Links between the files of the skills, and the copy of gearing.py."""
    bad = []
    if (DESIGN / "scripts/gearing.py").read_bytes() != (SETUP / "scripts/gearing.py").read_bytes():
        bad.append("gearing.py differs between the two skills: copy the changed one")
    for skill in (DESIGN, SETUP, MODEL, SAMPLE):
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        head = text.split("---")[1]
        for key, limit in (("name", 64), ("description", 1024)):
            value = re.search(rf"^{key}: (.+)$", head, re.M).group(1)
            if len(value) > limit:
                bad.append(f"{skill.name}: {key} has {len(value)} characters (limit {limit})")
        for md in [skill / "SKILL.md", *(skill / "references").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", md.read_text(encoding="utf-8")):
                if not (md.parent / link).exists():
                    bad.append(f"{md.relative_to(ROOT)}: link to {link} leads nowhere")
        for path in re.findall(r"`((?:assets|scripts|references)/[\w./-]+)`", text):
            if not (skill / path).exists():
                bad.append(f"{skill.name}/SKILL.md: {path} does not exist")
        for ref in (skill / "references").glob("*.md"):
            if f"references/{ref.name}" not in text:
                bad.append(f"{skill.name}: {ref.name} is not linked from SKILL.md")
    return bad


def main():
    if " " in str(TMP) or " " in str(ROOT):
        sys.exit("the test needs paths without spaces")
    (TMP / "bad.json").write_text(json.dumps(BAD_PLATE), encoding="utf-8")
    (TMP / "good.yaml").write_text(SHEET % 5, encoding="utf-8")
    (TMP / "bad.yaml").write_text(SHEET % 3, encoding="utf-8")
    failed = documents()
    for b in failed:
        print("FAIL", b)
    with ThreadPoolExecutor(4) as pool:
        for group in (CASES, FIT):
            for ok, name, why in pool.map(run, group):
                print("ok  " if ok else "FAIL", name, why)
                failed += [] if ok else [name]
    print(f"{len(CASES) + len(FIT)} script tests, {len(failed)} problems")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
