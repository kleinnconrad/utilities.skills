# Conventions of the Python repositories

Why the templates look as they do, and what changes with the kind of project.

## Contents
- [Sources](#sources)
- [Files and their reasons](#files-and-their-reasons)
- [Variants by kind](#variants-by-kind)
- [Keeping the templates current](#keeping-the-templates-current)

## Sources

The templates follow the repositories dataset.monitoring, dataset.technology, dataset.politics.germany,
dataset.economics.germany, dataset.sociodemographics.germany, dataset.popculture.germany, dataset.fashion,
ml.prediction.stocks, ml.prediction.etf, ml.prediction.depothedging, prototyping.rc.speedrun, prototyping.rc.dualmotor,
analytics.demo.levenshtein, analytics.demo.cochran.bernoulli and embedded.rc.telemetry, as of December 2026. Where they
differ, the templates follow the newest setup (dataset.monitoring, ml.prediction.stocks).

## Files and their reasons

**uv only.** `pyproject.toml` declares, `uv.lock` pins, `uv sync` installs, `uv run` executes. No `requirements.txt`,
no Conda or venv instructions: older repositories had them, the newer ones dropped them.

**Exact versions.** Every dependency with `==`, the dev tools too. Each run uses a tested set; Dependabot raises the
versions once a week in one pull request and CI tests it. Repositories that share modules (the dataset repositories)
keep the same versions.

**`package = false`.** The code is run, not installed, so there is no `[build-system]`. `pythonpath = ["src"]` lets
the tests import the modules as the application does, as top-level modules. Older repositories use `pythonpath = ["."]`
with `from src.module import ...`; do not mix the two in one repository.

**Fixed ruff rules.** `select = ["E4", "E7", "E9", "F"]` is written out because the default rule set changes between
ruff releases, and a Dependabot update of ruff would otherwise break CI.

**`requires-python`.** The lowest version of the place where the code runs: the scheduled workflow, the Docker image, the
Databricks runtime. CI tests that version and the newest one, nothing in between.

**CI workflow.** Runs on pull requests, pushes to `main` and by hand, with read permission only. A new push to a pull
request cancels its previous run; runs on `main` always complete. Every job has a timeout.

| Job | Why |
|:---|:---|
| Lint | `uv lock --check`: a workflow with `uv sync --frozen` would silently install the old versions. ruff with GitHub annotations. actionlint, pinned by digest, which also runs shellcheck on the `run:` scripts |
| Tests | Matrix of the lowest and the newest Python, `fail-fast: false`, `uv run --locked`, offline |
| Conventional Commits | Every commit of a pull request matches the format; release-please skips commits that do not |
| CI passed | One status for branch protection, so the required check does not change when jobs or matrix entries are added |

`actions/checkout` is pinned to its major tag, `astral-sh/setup-uv` to a commit with the version as a comment, and the
uv version itself is fixed. Dependabot updates the pinned actions.

**Dependabot.** uv and GitHub Actions, weekly, each grouped into one pull request. The prefix `build` with scope gives
`build(deps): ...`, which passes the Conventional Commits check and creates no release. The updates are merged once
`CI passed` succeeds, by hand or by an agent that requires it.

**release-please** (`--release`). `release-type: python` raises the version in `pyproject.toml`, writes `CHANGELOG.md`,
tags and publishes a GitHub release. `feat` raises the minor version, `fix` the patch version, `!` the major version.
Release Please does not touch `uv.lock`, which records the project's own version, so the workflow runs `uv lock` on the
release branch and pushes the result; one run at a time, so that runs do not rewrite the branch under each other. The
repository must allow GitHub Actions to create pull requests ([github-settings.md](github-settings.md)).

**CLAUDE.md.** Always the same nine sections: directory structure, dependencies, execution with `uv run`, code quality
(pathlib, logging, type hints, PEP 8), language and documentation style (sober, English, no emojis, table of contents,
Google-style docstrings), linting, security, error handling, version control. Rules of the kind go in as sections
before "Error Handling". The token toolkit appends its own block at the end.

**README.md.** CI badge, title, a short intro, table of contents (required for every Markdown file with more than one
paragraph), folder structure that is kept true, setup and usage with `uv`, configuration with every secret by name and
never with a value, the CI table, license.

**`.claude/settings.json`.** Turns off the attribution lines of Claude Code. The token toolkit adds its hooks to it.

**Tests.** Offline: no API key and no network. External services are replaced by recorded responses in
`tests/fixtures/` or by fakes in `tests/conftest.py`. `test_imports.py` imports every module of `src/` and `scripts/`, so
a missing dependency or a breaking update fails CI before it reaches a scheduled run.

## Variants by kind

**Data pipeline or dataset** (dataset.*). Sources and series in `config/*.toml`; the collected files in `data/`,
committed by a scheduled `pipeline.yml` (cron, `uv sync --locked`, commit `chore: add ... data`); a notify workflow
comments on the commit and mentions the owner. `requires-python = ">=3.11"`, CI on 3.11 and 3.14. CLAUDE.md gets "Data
Collection Rules" and "Long-Term Stability Rules" (series stay comparable over years, ids are permanent). The README
documents variables, data model and example records, and the license of the data separately from the code. Token
toolkit profile `data`.

**Prediction or model** (ml.prediction.*). Parameters in `config/settings.yaml`, never in the code. A scheduled run
workflow; results exported to a Gist or GitHub Pages. `--release`. Secrets in `.env` locally, a committed
`.env.example` with dummy values, repository secrets in Actions. Token toolkit profiles `data` and `ml`.

**CAD scripts** (prototyping.rc.*). `requires-python = ">=3.12,<3.14"` and `--newest-python 3.13`, because CadQuery
publishes wheels for a new Python late. The scripts in `scripts/` run directly. Releases: `version = "0.0.0"` as a
placeholder and release-please with `release-type: simple`. Token toolkit profile `cad`.

**Databricks bundle** (analytics.demo.*). `databricks.yml` and `resources/*.yml`, a deploy workflow with
`databricks/setup-cli`. `dependencies = []` when the runtime provides the packages; `pyspark` in the dev group with `~=`
to the Spark version of the runtime, and Dependabot leaves its minor and major versions alone:

```yaml
    ignore:
      # pyspark follows the Spark version of the Databricks runtime; update it by hand
      - dependency-name: "pyspark"
        update-types: ["version-update:semver-major", "version-update:semver-minor"]
```

Add `.databricks/`, `spark-warehouse/`, `metastore_db/` and `derby.log` to `.gitignore`.

**Static pages next to the Python code** (dataset.monitoring, ml.prediction.stocks). No JavaScript build step: browser
libraries from a CDN with an exact version, `node --check` of each script in the Lint job, data inserted as text
(`textContent`), deployment as a GitHub Pages artifact.

## Keeping the templates current

The templates hold pytest 9.2.0, ruff 0.17.8, uv 0.12.17, setup-uv 10.4.2, release-please-action 5.0.2 and actionlint
1.7.12. Dependabot raises the packages and the actions in its first weekly run. It does not raise the uv version in
`with: version:` or the actionlint image in the `run:` command; change those by hand, in all repositories at once. When
the repositories change their setup, change the templates here as well.
