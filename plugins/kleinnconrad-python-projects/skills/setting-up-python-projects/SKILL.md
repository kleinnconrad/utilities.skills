---
name: setting-up-python-projects
description: Sets up a new Python repository the way the author's projects are set up - uv with pyproject.toml and uv.lock and exact versions, src/ and tests/, ruff and pytest, a CI workflow (lock check, ruff, actionlint, tests on the lowest and the newest Python, Conventional Commits, one required status), weekly Dependabot updates, optional release-please, a CLAUDE.md with the repository guidelines, a README skeleton, .gitignore and Claude Code settings, then the token toolkit. Use whenever someone creates, initializes, bootstraps or scaffolds a repository or project that is written in Python, even if they only say "new repo for a scraper" or "start a data pipeline", and when an existing Python repository should be brought to the same standard. Not for JavaScript or TypeScript apps, and not for adding one dependency to a project that is already set up.
license: MIT
compatibility: Claude Code with Python 3.11 or newer, uv and git. The GitHub CLI only for the repository settings at the end.
---

# Setting up Python projects

A script writes the standard files from templates; you then fill in what is specific to the project, lock, check, and
hand over. The conventions and their reasons are in [references/conventions.md](references/conventions.md).

**Never overwrite.** The script only adds missing files and lists the others as kept. In a repository that already has
files, show the dry run first and propose changes to kept files instead of replacing them.

**Follow the Git rules of the user** and of the CLAUDE.md you are about to write: Conventional Commits, no Claude
attribution, commits only with approval unless the user has approved them for the session.

## 1. Settle the facts

Take them from the request, the repository (name, remote, existing files) and the user's other repositories; ask in one
message only for what is left open. Never invent a description.

| Fact | Option | Default |
|:---|:---|:---|
| What the project does, one sentence | `--description` | ask |
| Package name, README title | `--name`, `--title` | from the folder name |
| Kind: data pipeline, prediction or model, CAD scripts, Databricks bundle, tool | (decides the variant) | from the request |
| Lowest Python version: the one of the place where the code runs (runner, Docker image, Databricks runtime) | `--python` | 3.12 |
| Versions and a changelog for others to follow | `--release` | yes for applications and models, no for datasets and demos |
| License | `--license none` or `mit` | none, all rights reserved |
| Owner as commit author and license holder, `"Name <noreply email>"` | `--owner` | from the CLAUDE.md of another repository of the user, or ask |

The newest Python in CI defaults to 3.14 (`--newest-python`); raise it when `uv python list` shows a newer stable release.

## 2. Write the standard files

```
python "${CLAUDE_SKILL_DIR}/scripts/scaffold.py" PROJECT --description "..." [options] --dry-run
python "${CLAUDE_SKILL_DIR}/scripts/scaffold.py" PROJECT --description "..." [options]
```

Use `python3` if `python` does not exist. It writes:

| File | Template | Content |
|:---|:---|:---|
| `pyproject.toml` | `assets/pyproject.toml` | Version 0.1.0, `requires-python`, no dependencies yet, dev group with pinned pytest and ruff, `pythonpath = ["src"]`, fixed ruff rules, `package = false` |
| `.github/workflows/ci.yml` | `assets/ci.yml` | Jobs Lint, Tests (matrix lowest and newest Python), Conventional Commits, CI passed |
| `.github/dependabot.yml` | `assets/dependabot.yml` | uv and GitHub Actions, weekly, grouped, prefix `build(deps)` |
| `.github/workflows/release-please.yml` | `assets/release-please.yml` | Only with `--release`: release pull requests, and `uv lock` on their branch |
| `CLAUDE.md` | `assets/claude-md.md` | Repository Guidelines, sections 1 to 9 |
| `README.md` | `assets/project-readme.md` | Badge, intro, table of contents, folder structure, setup, usage, configuration, CI, license |
| `.gitignore`, `.claude/settings.json` | `assets/gitignore`, `assets/settings.json` | Environments, caches, build output; Claude attribution off |
| `src/main.py`, `tests/test_imports.py` | `assets/main.py`, `assets/test_imports.py` | Entry point with argparse and logging; smoke test that every module imports. `main.py` only if `src/` has no Python files |
| `LICENSE` | `assets/LICENSE-MIT` | Only with `--license mit` |

## 3. Make it this project

- **Dependencies:** `uv add "package==X.Y.Z"` with the newest release, never a range; tools for development with
  `--dev`. The import test catches a missing one.
- **Code:** core logic in `src/`, modules import each other as top-level modules (`from config import load`); helper
  scripts in `scripts/`, settings in `config/` (TOML or YAML). Type hints, Google-style docstrings, `logging`.
- **Tests:** offline, in `tests/`. External services are replaced by recorded responses or fakes.
- **README:** replace the intro with two or three sober sentences, keep the folder structure true, list every secret by
  name in the configuration table. No emojis, no superlatives.
- **CLAUDE.md:** add the rules of the kind as sections before "Error Handling" and renumber the table of contents.
- **The variant** of the kind (scheduled pipeline, `.env.example`, Databricks bundle, CAD limits) from
  [references/conventions.md](references/conventions.md#variants-by-kind).

## 4. Lock and check

```
uv lock
uv sync
uv run ruff check .
uv run pytest
```

If Docker runs, also the actionlint command of `ci.yml`. All must pass before you hand over; `uv.lock` is committed.

## 5. Token toolkit

The user's Python repositories carry the token toolkit. If the skill `installing-token-toolkit` (plugin
`kleinnconrad-token-toolkit`) is available, follow it with the profile of the kind: `data` for pipelines and datasets,
`data` and `ml` for models, `cad` for CAD scripts, none for tools. It asks before it writes. If the plugin is missing,
name the command `/plugin install kleinnconrad-token-toolkit@kleinnconrad` instead.

## 6. Commit and hand over

1. Where the git user is `Claude`, set the author as the new CLAUDE.md says, then commit, for example
   `build: set up the Python project`.
2. Report what was written, what was kept, and the results of step 4.
3. Name the repository settings that only the user can decide, from
   [references/github-settings.md](references/github-settings.md): `CI passed` as the required check, the permission
   for release pull requests, secrets. Change them only on request.

## Bringing an existing repository to the standard

Run the dry run, add the missing files, then compare each kept file with its template and propose the differences, one
file at a time. Typical gaps: `requirements.txt` or Conda instructions instead of uv, version ranges, no `uv.lock`, no
`CI passed` job, workflows without `--locked`, a README without folder structure.
