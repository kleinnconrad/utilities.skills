# Skills for Claude

Skills derived from my own projects. A skill is a folder with instructions, reference data and scripts. Claude loads it by itself when your request fits.

## Table of contents
* [Skills](#skills)
* [How to use the skills](#how-to-use-the-skills)
* [Claude plugin directory](#claude-plugin-directory)
* [Update or remove](#update-or-remove)
* [For contributors](#for-contributors)
* [License](#license)

## Skills

| Plugin | Skill | What it provides |
|:---|:---|:---|
| `kleinnconrad-rc-cars` | [designing-rc-car-parts](plugins/kleinnconrad-rc-cars/skills/designing-rc-car-parts/SKILL.md) | Parts for RC cars as Python CAD code (CadQuery): asks for missing dimensions, checks fit, tyres and driveshaft speed, writes STEP, STL and DXF. With measured data of the Carten T410R |
| `kleinnconrad-rc-cars` | [setting-up-rc-speedruns](plugins/kleinnconrad-rc-cars/skills/setting-up-rc-speedruns/SKILL.md) | Setup values, fault finding, checklists, setup sheets and test reports for speedruns |
| `kleinnconrad-rc-cars` | [building-esp32-rc-telemetry](plugins/kleinnconrad-rc-cars/skills/building-esp32-rc-telemetry/SKILL.md) | Data logger with an ESP32: wiring, firmware and tests for temperature, rpm, GPS and microSD, and evaluation of the logs |
| `kleinnconrad-statistical-modeling` | [building-logistic-regression-models](plugins/kleinnconrad-statistical-modeling/skills/building-logistic-regression-models/SKILL.md) | Logistic regression that holds on new data: leakage audit, test on later periods, AUC with interval, uplift chart, calibration, cutoff, report |
| `kleinnconrad-statistical-modeling` | [drawing-samples-for-modeling](plugins/kleinnconrad-statistical-modeling/skills/drawing-samples-for-modeling/SKILL.md) | The right sample size for a share (Cochran), a model or a comparison, and reproducible random samples in pandas, Spark and SQL |
| `kleinnconrad-python-projects` | [setting-up-python-projects](plugins/kleinnconrad-python-projects/skills/setting-up-python-projects/SKILL.md) | Sets up a new Python repository like my others: uv with pinned versions, ruff and pytest, CI with one required status, Dependabot, optional release-please, CLAUDE.md, README and .gitignore, then the token toolkit. Never overwrites existing files |
| `kleinnconrad-token-toolkit` | [installing-token-toolkit](plugins/kleinnconrad-token-toolkit/skills/installing-token-toolkit/SKILL.md) | Puts a toolkit into a Python project that saves tokens in Claude Code: project map at the start, guards against needless reading, summarized builds and tests, cheap subagents, cost display. All details in its [README](plugins/kleinnconrad-token-toolkit/README.md) |

Sources: [prototyping.rc.speedrun](https://github.com/kleinnconrad/prototyping.rc.speedrun), [prototyping.rc.dualmotor](https://github.com/kleinnconrad/prototyping.rc.dualmotor), [embedded.rc.telemetry](https://github.com/kleinnconrad/embedded.rc.telemetry), [ml.prediction.stocks](https://github.com/kleinnconrad/ml.prediction.stocks), [analytics.demo.glmchecklist](https://github.com/kleinnconrad/analytics.demo.glmchecklist), [analytics.demo.cochran.bernoulli](https://github.com/kleinnconrad/analytics.demo.cochran.bernoulli), and for the Python setup also the dataset, prediction and demo repositories named in its [conventions](plugins/kleinnconrad-python-projects/skills/setting-up-python-projects/references/conventions.md#sources).

## How to use the skills

**1. Install.** Type in a [Claude Code](https://code.claude.com/docs) session, and install only the plugins you want:

```
/plugin marketplace add kleinnconrad/utilities.skills
/plugin install kleinnconrad-rc-cars@kleinnconrad
/plugin install kleinnconrad-statistical-modeling@kleinnconrad
/plugin install kleinnconrad-token-toolkit@kleinnconrad
/plugin install kleinnconrad-python-projects@kleinnconrad
```

The same works in a shell with `claude plugin marketplace add ...` and `claude plugin install ...`. Then run `/reload-plugins` or start a new session.

**2. Prepare Python.** The instructions work right away. The scripts need Python 3.12 or newer and a few packages. Install them once (the token toolkit and the Python projects plugin need only Python 3.11 or newer, no packages; the latter also [uv](https://docs.astral.sh/uv/) and git):

```bash
pip install cadquery ezdxf matplotlib numpy pandas pyyaml            # RC cars
pip install matplotlib numpy pandas pyarrow scikit-learn             # statistical modeling
```

**3. Ask.** Describe your task in your own words, the fitting skill is loaded automatically:

* "Make the motor window in my T410R plate longer for a 3660 motor and give me the DXF."
* "My car is stuck at 87 km/h on every run and the motor stays cold. Why?"
* "I want to log motor temperature, rpm and GPS speed with an ESP32. Give me the wiring and the code."
* "Predict churn from this table. Is the model any good?"
* "How many rows do I need for this model, and how do I draw them from a Delta table?"
* "Install the token toolkit in this project."
* "Set up this new repository as a Python project for a daily scraper."

To call a skill directly, type `/` and its name, for example `/kleinnconrad-rc-cars:designing-rc-car-parts`.

**Without the marketplace:** copy a skill folder from `plugins/<plugin>/skills/` to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project). This does not work for the token toolkit, whose skill needs the rest of the plugin. The Python projects plugin is meant to be installed from the marketplace only.

**Please note:** the RC data comes from one measured car. Make a test print before you order a part, and run fast cars only on a closed area.

## Claude plugin directory

The RC and the statistics plugin are also live in the Claude plugin directory, the catalog of plugins that Anthropic checks before they are listed. A plugin packs several skills into one unit, so you get all of them with a few clicks, without this repository and without a terminal. Open [kleinnconrad-rc-cars](https://claude.ai/customize/plugins/id/71100c31-d55a-46a9-bb7c-1cf6bd40be3f%40anthropic-plugin-directory?via=directory) or [kleinnconrad-statistical-modeling](https://claude.ai/customize/plugins/id/6b5ce2f2-50b6-41e7-9982-7ba6ff302286%40anthropic-plugin-directory?via=directory), sign in with your Claude account and select **Add**. The skills are then available in the chat, in Cowork and in Claude Code with the same account (start a new session there, then run `/reload-plugins`).

Each of these two plugins has two editions with the same skills:

| | Full edition | Text edition |
|:---|:---|:---|
| Where | This repository, folder [plugins](plugins) | Claude plugin directory, folder [directory](directory) |
| Contains | Instructions, reference data, tested Python scripts, ready-made ESP32 firmware | Instructions, reference data, formulas with known results. No program files |
| Calculations | Claude runs the scripts | Claude writes the code for your case and tests it against the known results first |
| Choose it if | You want results that are the same every time | You want to install it with a few clicks |

The directory accepts program files only from verified organizations, hence the text edition. Install only one of the two, because they have the same name.

The token toolkit and the Python projects plugin consist of programs and are available only from this repository's marketplace.

**For the full edition:** install from this repository as described above. On the plugins page of claude.ai this works with **Add > Add marketplace** and `kleinnconrad/utilities.skills`.

## Update or remove

```bash
claude plugin update kleinnconrad-rc-cars@kleinnconrad
claude plugin uninstall kleinnconrad-rc-cars@kleinnconrad
```

Automatic updates are off by default. Turn them on with `/plugin`, tab "Marketplaces".

## For contributors

```
.claude-plugin/marketplace.json     list of the plugins
plugins/<plugin>/
  .claude-plugin/plugin.json        name, version and description of the plugin
  README.md, LICENSE                shown in the plugin directory
  skills/<skill>/SKILL.md           instructions, with references/, scripts/ and assets/
  evals/                            test prompts with the expected result
plugins/kleinnconrad-token-toolkit/ as above, plus token_toolkit/ with the files that are copied into projects
plugins/kleinnconrad-python-projects/ as above; its assets/ hold the templates that are written into new projects
directory/<plugin>/                 text edition for the Claude plugin directory, without scripts and evals
tests/test_scripts.py               tests of the scripts and of the text edition
tests/toolkit/                      tests of the token toolkit, run by GitHub Actions on Linux and Windows
pyproject.toml, uv.lock             locked Python packages for the tests, updated weekly by Dependabot
```

* New skill: add a folder below `skills/`. New plugin: add a folder below `plugins/` and an entry in `marketplace.json`.
* The token toolkit and the Python projects plugin have no text edition: do not add them to `directory/`.
* Change both editions of the RC and the statistics plugin. The tests report files that should be the same, links that lead nowhere, and program files in `directory/`.
* Check with `uv run tests/test_scripts.py`, `uv run pytest` (token toolkit) and `claude plugin validate .` The tests use the locked packages and also check rules of the Claude plugin directory.
* New Python package: add it to `pyproject.toml`, run `uv lock`, and name it in the README of the plugin.
* Raise `version` in `plugin.json` with every release. Without that, installed plugins are not updated.
* Compare answers with and without a plugin: `claude plugin eval plugins/<plugin> --scaffold --allow-tools Write Edit Bash` (real model runs, they count toward your usage).

## License

[MIT](LICENSE). Not affiliated with the manufacturers named here.
