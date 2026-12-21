{{badge}}

# {{title}}

{{description}}

## Table of Contents
- [Folder Structure](#folder-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Configuration](#configuration)
- [Continuous Integration](#continuous-integration)
- [License](#license)

## Folder Structure

- `src/`: Core logic of the application.
  - `main.py`: Entry point.
- `tests/`: Offline tests (pytest).
- `.github/workflows/`: GitHub Actions workflows ({{workflow_list}}).
- `.github/dependabot.yml`: Weekly updates of the Python dependencies and the GitHub Actions.
- `.claude/`: Settings of Claude Code for this repository.
- `CLAUDE.md`: Repository guidelines for developers and AI agents.
- `pyproject.toml`, `uv.lock`: Dependencies, declared and locked.

## Setup

Requirements: [uv](https://docs.astral.sh/uv/) and git.

```bash
uv sync
```

## Usage

```bash
uv run python src/main.py
```

## Configuration

Secrets are read from a `.env` file in the repository root, which is listed in `.gitignore`. In GitHub Actions they are repository secrets.

| Variable | Purpose |
|---|---|
| none | The project needs no secrets yet. |

## Continuous Integration

The `CI` workflow (`.github/workflows/ci.yml`) runs on every pull request and on pushes to `main`. Development tools (pytest, ruff) are in the `dev` dependency group of `pyproject.toml`.

| Job | Checks |
|---|---|
| `Lint` | `uv.lock` matches `pyproject.toml`; `ruff check`; `actionlint` (including `shellcheck`) on the workflow files |
| `Tests` | The tests in `tests/` on Python {{python_list}}. They run offline and verify that every module in `src/` and `scripts/` imports with the locked dependencies. |
| `Conventional Commits` | Every commit of a pull request follows the Conventional Commits format{{release_commits}} (pull requests only) |
| `CI passed` | Succeeds only if all jobs above succeeded or were skipped; use it as the single required status check of `main` |

Dependabot proposes updates of the Python dependencies (`pyproject.toml` and `uv.lock`) and of the GitHub Actions once a week.
{{release_section}}

Run the checks locally before pushing:

```bash
uv lock --check
```

```bash
uv run ruff check .
```

```bash
uv run pytest
```

## License

{{license_text}}
