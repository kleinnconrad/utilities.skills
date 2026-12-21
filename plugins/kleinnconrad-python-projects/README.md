# Python projects

One skill that sets up a new Python repository the way my projects are set up, so that every repository starts with
the same tools, checks and rules. It is derived from about fifteen of my repositories: datasets, prediction models, CAD
scripts and Databricks demos.

## Contents
- [What a new repository gets](#what-a-new-repository-gets)
- [Install](#install)
- [Use](#use)
- [Requirements](#requirements)
- [License](#license)

## What a new repository gets

| File | Content |
|:---|:---|
| `pyproject.toml`, `uv.lock` | Dependencies with exact versions, managed with uv; pytest and ruff in the dev group |
| `.github/workflows/ci.yml` | Lock check, ruff, actionlint, tests on the lowest and the newest Python, Conventional Commits, and `CI passed` as the one required status |
| `.github/dependabot.yml` | Weekly updates of the Python packages and the GitHub Actions, one pull request each |
| `.github/workflows/release-please.yml` | Optional: versions, changelog and releases from the commit messages, with `uv.lock` kept in step |
| `CLAUDE.md` | Repository guidelines for developers and Claude: structure, dependencies, style, checks, security, commits |
| `README.md` | Skeleton with table of contents, folder structure, setup, configuration, CI and license |
| `.gitignore`, `.claude/settings.json` | Environments, caches and build output; no Claude attribution in commits |
| `src/main.py`, `tests/test_imports.py` | Entry point with logging; a test that every module imports with the locked packages |

The skill then fills in what is specific to the project, runs `uv lock`, ruff and pytest, and offers the
[token toolkit](../kleinnconrad-token-toolkit/README.md). It never overwrites a file: in an existing repository it adds
what is missing and proposes changes to the rest.

## Install

The plugin is available only from this repository's marketplace, not from the Claude plugin directory:

```
/plugin marketplace add kleinnconrad/utilities.skills
/plugin install kleinnconrad-python-projects@kleinnconrad
```

## Use

Ask in your own words, for example "Set up this repository as a Python project for a daily scraper" or "Bring this repo
to my Python standard". The skill asks only for what it cannot find out: the one-sentence description, the lowest
Python version, whether releases are wanted, and the license.

## Requirements

Python 3.11 or newer and git for the script, which uses only the standard library. [uv](https://docs.astral.sh/uv/) for
the new project; uv installs pytest and ruff there from the lock file. The GitHub CLI only if you want the skill to
change repository settings such as the required check.

## License

[MIT](LICENSE)
