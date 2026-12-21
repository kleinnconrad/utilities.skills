"""Run the scripts of the skills and compare them with known values: the T410R project, textbooks, data with a known answer.

Also checks the rules of the Claude plugin directory that can be checked here.

Usage (from the root directory of the repository): uv run tests/test_scripts.py
"""
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ROOT / "plugins"
RC, STATS = PLUGINS / "kleinnconrad-rc-cars/skills", PLUGINS / "kleinnconrad-statistical-modeling/skills"
DESIGN, SETUP, TELE = RC / "designing-rc-car-parts", RC / "setting-up-rc-speedruns", RC / "building-esp32-rc-telemetry"
TOOLKIT = PLUGINS / "kleinnconrad-token-toolkit/skills/installing-token-toolkit"         # its program: tests/toolkit
PYPROJECT = PLUGINS / "kleinnconrad-python-projects/skills/setting-up-python-projects"
MODEL, SAMPLE = STATS / "building-logistic-regression-models", STATS / "drawing-samples-for-modeling"
CHURN = STATS.parent / "evals/churn-with-leak/files/churn.csv"     # invented, with a planted leak
TMP = Path(tempfile.mkdtemp())

BAD_PLATE = {"thickness": 2, "hole_d": 3.2, "csk_d": 6.2, "outline": {"rect": [-50, 0, 50, 200]},
             "cutouts": {"window": {"rect": [10, 50, 40, 100]}},
             "holes": [{"id": "A", "x": 25, "y": 70}, {"id": "B", "x": 48, "y": 10}]}
SHEET = """properties:
  g: {spring_preload_mm: {front_left: %s, front_right: 5}, tire_diameter_mm: 64}
  d: {pinion_gear_t: 43, spur_gear_t: 72, internal_gear_ratio: 2.47, lipo_cells: 3, motor_kv: 3700}
"""



def logs():
    """Telemetry logs with a known answer: 0 to 100 km/h in 5 s, held for 2 s, rpm 3 % above the GPS speed."""
    def speed(t):
        t %= 40
        return 0 if t < 5 else (t - 5) * 20 if t < 10 else 100 if t < 12 else max(0, 100 - (t - 12) * 25)

    def rpm(v):
        return v * 1e6 / 60 / (math.pi * 64) * 2.47
    new, old = [], []
    for i in range(400):
        v = speed(i * 0.2)
        new.append({"ts": i * 200, "rpm": round(rpm(v * 1.03)), "t_m": 40.0, "t_e": 30.0, "lat": 52.5, "lng": 13.4, "spd": v, "sat": 9, "hdop": 1.1})
    new[77]["rpm"], new[150]["spd"], new[100]["t_m"] = 90000, 240.0, None          # interference, a jump, no answer
    for i in range(240):                                                           # original firmware: zeros, 1 Hz GPS, 2 sessions
        t = i % 120 * 0.5
        fix = i % 120 >= 10
        v = speed(math.floor(t)) if fix else 0
        old.append({"ts": int(t * 1000), "rpm": round(rpm(speed(t))), "t_m": -127.0 if i == 30 else 41.5, "t_e": 85.0 if i == 0 else 28.0,
                    "lat": 52.5 if fix else 0, "lng": 13.4 if fix else 0, "spd": v})
    fast = [{**new[0], "ts": i * 100, "rpm": round(rpm(speed(i * 0.1) * 1.03)), "spd": speed(i * 0.1)} for i in range(400)]
    fast[200]["rpm"] = fast[201]["rpm"] = 45000                                     # one burst raises two records of the firmware
    (TMP / "fast.jsonl").write_text("\n".join(map(json.dumps, fast)), encoding="utf-8")
    (TMP / "new.jsonl").write_text("\n".join(map(json.dumps, new)) + '\n{"ts":80', encoding="utf-8")
    (TMP / "old.csv").write_text("\n".join(map(json.dumps, old)), encoding="utf-8")


# name, script, arguments, exit code, text that must be in the output
CASES = [
    ("gearing: 43T/68T on 3S", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 43 --internal 2.47 --tyre 64", 0, ["3.91", "25.6 %", "144.0"]),
    ("gearing: 130 km/h at 11.1 V from 45T", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 41-46 --internal 2.47 --tyre 64 --target 130", 0, ["11.1 V: from 45T"]),
    ("gearing: says when the range starts too high", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 41-46 --internal 2.47 --tyre 64 --target 130", 0, ["12.6 V: already with 41T"]),
    ("gearing: 130 km/h at 12.6 V from 39T", DESIGN / "scripts/gearing.py",
     "--kv 3700 --cells 3 --spur 68 --pinion 35-46 --internal 2.47 --tyre 64 --target 130", 0, ["12.6 V: from 39T"]),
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
    ("telemetry: design of the original project", TELE / "scripts/telemetry_calc.py",
     "--max-rpm 30000 --interval-ms 500 --rpm-window 1 --gps-hz 1 --sentences all --top-speed 130", 0, ["steps of 120", "36.1 m", "3.9 N"]),
    ("telemetry: 10 Hz GPS at 9600 baud fails", TELE / "scripts/telemetry_calc.py", "--max-rpm 30000 --gps-hz 10 --module NEO-6M", 1,
     ["FAIL GPS needs", "at most 5 positions"]),
    ("telemetry: log with errors", TELE / "scripts/analyze_log.py",
     f"{TMP / 'new.jsonl'} --internal 2.47 --tyre 64 --out {TMP / 'log'}", 0,
     ["1 broken lines", "short spike", "jump that no car can drive", "TOP SPEED (GPS, held for a second): 100.0 km/h", "single GPS value 100.0 km/h\n", "held for a second 103.0", "GPS speed 1.03 as expected", "seconds 0 to 100 5.0"]),
    ("telemetry: one burst raises two records", TELE / "scripts/analyze_log.py", f"{TMP / 'fast.jsonl'} --internal 2.47 --tyre 64", 0,
     ["2  rpm: short spike", "from the rpm 103.0 km/h", "max rpm 21089"]),
    ("telemetry: log of the original firmware", TELE / "scripts/analyze_log.py", f"{TMP / 'old.csv'} --internal 2.47 --tyre 64", 0,
     ["(-127)", "(85)", "no GPS fix", "session 2", "TOP SPEED (GPS, held for a second): 100.0 km/h", "single GPS value 100.0 km/h\n", "only 1.0 values per second"]),
    ("sample size: Cochran", SAMPLE / "scripts/sample_size.py", "proportion --error 0.05", 0, ["385 rows"]),
    ("sample size: finite population", SAMPLE / "scripts/sample_size.py",
     "proportion --error 0.05 --population 1000", 0, ["278 rows"]),
    ("sample size: published example of Riley et al.", SAMPLE / "scripts/sample_size.py",
     "model --event-rate 0.174 --parameters 24 --r2 0.288", 0, ["623 rows", "662 rows", "221 rows"]),
    ("sample size: expected AUC, rare events", SAMPLE / "scripts/sample_size.py",
     "model --event-rate 0.05 --parameters 12 --auc 0.70", 0, ["0.0254", "4190 rows"]),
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
    # the script parses each rendered TOML, JSON and Python file and fails on a placeholder that is left
    ("python project: dry run of a new repository", PYPROJECT / "scripts/scaffold.py",
     f"{TMP / 'new_repo'} --description Demo --dry-run", 0,
     ["add   pyproject.toml", "add   .github/workflows/ci.yml", "add   src/main.py", "nothing written", "name new-repo"]),
    ("python project: release-please and MIT license", PYPROJECT / "scripts/scaffold.py",
     f"{TMP / 'release_repo'} --description Demo --release --license mit --owner Jane<jane@example.com>", 0,
     ["add   .github/workflows/release-please.yml", "add   LICENSE", "11 added, 0 kept"]),
    ("python project: existing files are kept", PYPROJECT / "scripts/scaffold.py", f"{TMP / 'old_repo'} --description Demo", 0,
     ["keep  README.md", "skip  src/main.py", "7 added, 1 kept, 1 skipped"]),
    ("python project: MIT license without owner fails", PYPROJECT / "scripts/scaffold.py",
     f"{TMP / 'new_repo'} --description Demo --license mit", 2, ["needs --owner"]),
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
    r = subprocess.run([sys.executable, str(script), *args.split()], capture_output=True, text=True, encoding="utf-8")
    out = r.stdout + r.stderr
    missing = [t for t in texts if t not in out]
    if "FutureWarning" in r.stderr or "DeprecationWarning" in r.stderr:      # a package will drop something the script uses
        missing.append("a run without warnings about outdated functions")
    ok = r.returncode == code and not missing
    return ok, name, "" if ok else f"exit {r.returncode} (expected {code}), missing {missing}\n{out[-800:]}"


def documents():
    """Links between the files of the skills, and the copy of gearing.py."""
    bad = []
    if (DESIGN / "scripts/gearing.py").read_bytes() != (SETUP / "scripts/gearing.py").read_bytes():
        bad.append("gearing.py differs between the two skills: copy the changed one")
    for skill in (DESIGN, SETUP, TELE, MODEL, SAMPLE, TOOLKIT, PYPROJECT):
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


def text_edition():
    """The folder directory/ is submitted to the Claude plugin directory. From accounts without Verified status it accepts only
    text, Markdown, JSON, YAML and images, and no text may start a file of the plugin as a program."""
    bad = []
    changed = {"README.md", ".claude-plugin/plugin.json"}          # these differ from the full edition on purpose
    for plugin in sorted(p for p in (ROOT / "directory").iterdir() if p.is_dir()):
        full = PLUGINS / plugin.name
        files = {f.relative_to(plugin).as_posix(): f for f in plugin.rglob("*") if f.is_file()}

        def fail(text):
            bad.append(f"directory/{plugin.name}: {text}")
        icon = files.get(".claude-plugin/icon.png")
        data = icon.read_bytes() if icon else b""
        size = (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) if data[:4] == b"\x89PNG" else (0, 0)
        if not 512 <= size[0] == size[1] <= 2048 or len(data) > 2_000_000:
            fail(f"icon.png must be a square PNG of 512 to 2048 px below 2 MB, it has {size}")
        for where, f in files.items():
            if where != "LICENSE" and f.suffix not in {".md", ".txt", ".json", ".yaml", ".yml", ".png"}:
                fail(f"{where}: file type is refused")
            if f.suffix == ".png":
                continue
            text = f.read_text(encoding="utf-8")
            if text.startswith("#!") or re.search(r"(?<!driver/)\b[\w-]+\.(py|ino|sh|h|js)\b|CLAUDE_SKILL_DIR|\b(uv run|uvx|npx|pip install)\b", text):
                fail(f"{where}: names a program file or starts one")
            if re.search(r"!\[|\.(png|jpe?g|gif|webp|ico|svg|bmp|tiff?|woff2?|ttf|otf)\b|\bicon\b", text, re.I):
                fail(f"{where}: names a picture or font. The review then refuses the icon of the plugin")
            for link in re.findall(r"(?<!!)\[[^\]]*\]\(([^)#:]+)(?:#[^)]*)?\)", text) if f.suffix == ".md" else []:      # not pictures of a template
                if not (f.parent / link).exists():
                    fail(f"{where}: link to {link} leads nowhere")
            for path in re.findall(r"`((?:assets|references)/[\w./-]+)`", text):
                if f.name == "SKILL.md" and not (f.parent / path).exists():
                    fail(f"{where}: {path} does not exist")
            for head, anchor in re.findall(r"\]\(([^)#:]*)#([^)]+)\)", text) if f.suffix == ".md" else []:
                target = (f.parent / head if head else f).read_text(encoding="utf-8")
                slugs = {re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", target, re.M)}
                if anchor not in slugs:
                    fail(f"{where}: anchor {head}#{anchor} does not exist")
        for where in (f.relative_to(full).as_posix() for f in full.rglob("*") if f.is_file()):
            allowed = not where.startswith("evals/") and (where == "LICENSE" or Path(where).suffix in {".md", ".json", ".yaml", ".png"})
            if allowed and where not in files:
                fail(f"{where} of the full edition is missing")
        a, b = (json.loads((p / ".claude-plugin/plugin.json").read_text(encoding="utf-8")) for p in (plugin, full))
        if (a["name"], a["version"]) != (b["name"], b["version"]):
            fail("name or version differ from the full edition")
        for where, f in files.items():                             # files without any mention of scripts stay identical
            other = full / where
            if where in changed or not other.exists() or f.suffix == ".png":
                continue
            text = other.read_text(encoding="utf-8")
            if text != f.read_text(encoding="utf-8") and not re.search(r"\b\w+\.(py|ino|h)\b|`--|sample_size|Cochran", text):
                fail(f"{where}: differs from the full edition. Change both")
    return bad


def directory_rules():
    """Good practice for the full plugins, from https://claude.com/docs/plugins/pre-submission-checklist."""
    bad = []
    names = {"yaml": "pyyaml", "sklearn": "scikit-learn", "cv2": "opencv-python"}
    for plugin in sorted(p for p in PLUGINS.iterdir() if p.is_dir()):
        def fail(text):
            bad.append(f"{plugin.name}: {text}")
        manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        if manifest["name"] != plugin.name or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}[a-z0-9]", manifest["name"]):
            fail("name in plugin.json differs from the folder or has forbidden characters")
        for key in ("version", "description", "author", "license"):
            if key not in manifest:
                fail(f"plugin.json without {key}")
        if not (plugin / "LICENSE").exists():
            fail("no LICENSE")
        readme = (plugin / "README.md").read_text(encoding="utf-8") if (plugin / "README.md").exists() else ""
        if len(re.sub(r"```.*?```", "", readme, flags=re.S).split()) < 40:
            fail("README missing or shorter than 40 words")
        files = [f for f in plugin.rglob("*") if f.is_file() and "results" not in f.parts]
        if len(files) > 512:
            fail(f"{len(files)} files (limit 512)")
        for f in files:
            where = f.relative_to(plugin).as_posix()
            if len(f.relative_to(ROOT).as_posix()) > 120:
                fail(f"{where}: path too long, cloning can fail on Windows (limit 260 with the folder of the user)")
            if f.suffix == ".png":
                continue
            if f.stat().st_size >= 256 * 1024:
                fail(f"{where}: 256 KiB or more")
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                fail(f"{where}: not a text file")
                continue
            in_directory = (ROOT / "directory" / plugin.name).exists()          # the toolkit is only in our own marketplace
            if in_directory and re.search(r"\b(uv run|uvx|npx|bunx|pipx run)\b|# /// script", text):
                fail(f"{where}: starts a package launcher")
            if "/skills/" in f.as_posix() and re.search(r"\b(pip|npm|brew|arduino-cli (core|lib)) install\b|git clone", text):
                fail(f"{where}: installs packages, only the README may ask for that")
            if f.suffix == ".py":
                used = set(re.findall(r"^ *(?:import|from) (\w+)", text, re.M)) - sys.stdlib_module_names - {"OCP", "pyspark", "cq"}
                for module in used:
                    if names.get(module, module) not in readme:
                        fail(f"{where}: package {module} is not named in the README")
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    if {p["name"] for p in market["plugins"]} != {p.name for p in PLUGINS.iterdir() if p.is_dir()}:
        bad.append("marketplace.json does not list exactly the plugins in plugins/")
    return bad


def main():
    if " " in str(TMP) or " " in str(ROOT):
        sys.exit("the test needs paths without spaces")
    (TMP / "bad.json").write_text(json.dumps(BAD_PLATE), encoding="utf-8")
    (TMP / "good.yaml").write_text(SHEET % 5, encoding="utf-8")
    (TMP / "bad.yaml").write_text(SHEET % 3, encoding="utf-8")
    for repo in ("new_repo", "release_repo", "old_repo/src"):
        (TMP / repo).mkdir(parents=True)
    (TMP / "old_repo/README.md").write_text("# Old\n", encoding="utf-8")
    (TMP / "old_repo/src/app.py").write_text("import json\n", encoding="utf-8")
    logs()
    failed = documents() + directory_rules() + text_edition()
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
