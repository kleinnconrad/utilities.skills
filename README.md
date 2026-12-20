# Skills for Claude

Skills derived from my own projects. A skill is a folder with instructions, reference data and scripts. Claude loads it by itself when your request fits.

## Table of contents
* [Skills](#skills)
* [How to use the skills](#how-to-use-the-skills)
* [Update or remove](#update-or-remove)
* [For contributors](#for-contributors)
* [License](#license)

## Skills

| Plugin | Skill | What it provides |
|:---|:---|:---|
| `rc-cars` | [designing-rc-car-parts](plugins/rc-cars/skills/designing-rc-car-parts/SKILL.md) | Parts for RC cars as Python CAD code (CadQuery): asks for missing dimensions, checks fit, tyres and driveshaft speed, writes STEP, STL and DXF. With measured data of the Carten T410R |
| `rc-cars` | [setting-up-rc-speedruns](plugins/rc-cars/skills/setting-up-rc-speedruns/SKILL.md) | Setup values, fault finding, checklists, setup sheets and test reports for speedruns |
| `statistical-modeling` | [building-logistic-regression-models](plugins/statistical-modeling/skills/building-logistic-regression-models/SKILL.md) | Logistic regression that holds on new data: leakage audit, test on later periods, AUC with interval, uplift chart, calibration, cutoff, report |
| `statistical-modeling` | [drawing-samples-for-modeling](plugins/statistical-modeling/skills/drawing-samples-for-modeling/SKILL.md) | The right sample size for a share (Cochran), a model or a comparison, and reproducible random samples in pandas, Spark and SQL |

Sources: [prototyping.rc.speedrun](https://github.com/kleinnconrad/prototyping.rc.speedrun), [prototyping.rc.dualmotor](https://github.com/kleinnconrad/prototyping.rc.dualmotor), [ml.prediction.stocks](https://github.com/kleinnconrad/ml.prediction.stocks), [analytics.demo.glmchecklist](https://github.com/kleinnconrad/analytics.demo.glmchecklist), [analytics.demo.cochran.bernoulli](https://github.com/kleinnconrad/analytics.demo.cochran.bernoulli).

## How to use the skills

**1. Requirements:** [Claude Code](https://code.claude.com/docs) and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs the Python packages of the scripts on first use.

**2. Install.** Type in a Claude Code session, and install only the plugins you want:

```
/plugin marketplace add kleinnconrad/utilities.skills
/plugin install rc-cars@kleinnconrad
/plugin install statistical-modeling@kleinnconrad
```

The same works in a shell with `claude plugin marketplace add ...` and `claude plugin install ...`. Then run `/reload-plugins` or start a new session.

**3. Ask.** Describe your task in your own words, the fitting skill is loaded automatically:

* "Make the motor window in my T410R plate longer for a 3660 motor and give me the DXF."
* "My car is stuck at 87 km/h on every run and the motor stays cold. Why?"
* "Predict churn from this table. Is the model any good?"
* "How many rows do I need for this model, and how do I draw them from a Delta table?"

To call a skill directly, type `/` and its name, for example `/rc-cars:designing-rc-car-parts`.

**Without the marketplace:** copy a skill folder from `plugins/<plugin>/skills/` to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project).

**Please note:** the RC data comes from one measured car. Make a test print before you order a part, and run fast cars only on a closed area.

## Update or remove

```bash
claude plugin update rc-cars@kleinnconrad
claude plugin uninstall rc-cars@kleinnconrad
```

Automatic updates are off by default. Turn them on with `/plugin`, tab "Marketplaces".

## For contributors

```
.claude-plugin/marketplace.json     list of the plugins
plugins/<plugin>/
  .claude-plugin/plugin.json        name and description of the plugin
  skills/<skill>/SKILL.md           instructions, with references/, scripts/ and assets/
  evals/                            test prompts with the expected result
tests/test_scripts.py               tests of the scripts
```

* New skill: add a folder below `skills/`. New plugin: add a folder below `plugins/` and an entry in `marketplace.json`.
* Check with `uv run tests/test_scripts.py` and `claude plugin validate .`
* Compare answers with and without a plugin: `claude plugin eval plugins/<plugin> --scaffold --allow-tools Write Edit Bash` (real model runs, they count toward your usage).

## License

[MIT](LICENSE). Not affiliated with the manufacturers named here.
