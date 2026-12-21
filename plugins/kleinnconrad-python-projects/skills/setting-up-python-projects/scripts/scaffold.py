"""Write the standard files of a Python project into a repository.

The files come from the templates in assets/: pyproject.toml, .gitignore, the CI workflow, Dependabot,
optionally release-please and an MIT license, CLAUDE.md, README.md, .claude/settings.json, src/main.py and
tests/test_imports.py. Existing files are never changed: they are listed as kept, so that they can be
compared with their template. Only the standard library is used, so the script runs before the project
has an environment.

Usage:
    python scaffold.py PROJECT --description TEXT [--name NAME] [--title TITLE] [--python 3.12]
                       [--newest-python 3.14] [--release] [--license none|mit] [--owner "Name <email>"]
                       [--repo OWNER/NAME] [--dry-run]
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
VERSION = re.compile(r"3\.\d{1,2}")

# template in assets/, path in the project, condition (a key of the options below or None)
FILES = [
    ("pyproject.toml", "pyproject.toml", None),
    ("gitignore", ".gitignore", None),
    ("ci.yml", ".github/workflows/ci.yml", None),
    ("dependabot.yml", ".github/dependabot.yml", None),
    ("release-please.yml", ".github/workflows/release-please.yml", "release"),
    ("claude-md.md", "CLAUDE.md", None),
    ("project-readme.md", "README.md", None),
    ("settings.json", ".claude/settings.json", None),
    ("main.py", "src/main.py", "main"),
    ("test_imports.py", "tests/test_imports.py", None),
    ("LICENSE-MIT", "LICENSE", "mit"),
]

RELEASE_SECTION = """
Release Please opens a release pull request from the Conventional Commits on `main` and changes the version in \
`pyproject.toml`, but not in `uv.lock`. The `release-please` workflow (`.github/workflows/release-please.yml`) \
therefore runs `uv lock` on that branch and pushes the updated `uv.lock` as `chore: update uv.lock for the release`. \
This push uses the workflow's `GITHUB_TOKEN` and does not start the `CI` workflow; to run the checks on the release \
pull request before merging, close and reopen it."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse and check the command line.

    Args:
        argv (list[str] | None): Arguments without the program name; None reads sys.argv.

    Returns:
        argparse.Namespace: The arguments, with name, owner and repo filled in.
    """
    parser = argparse.ArgumentParser(description="Write the standard files of a Python project.")
    parser.add_argument("project", type=Path, help="root folder of the repository")
    parser.add_argument("--description", required=True, help="one sentence: what the project does")
    parser.add_argument("--name", help="package name in pyproject.toml (default: from the folder name)")
    parser.add_argument("--title", help="heading of the README (default: from the name)")
    parser.add_argument("--python", default="3.12", help="lowest supported Python version (default 3.12)")
    parser.add_argument("--newest-python", default="3.14", help="newest Python version tested in CI (default 3.14)")
    parser.add_argument("--release", action="store_true", help="versions and changelog with release-please")
    parser.add_argument("--license", choices=["none", "mit"], default="none", help="default none: all rights reserved")
    parser.add_argument("--owner", help='"Name <email>": author of the commits, holder of the MIT license')
    parser.add_argument("--repo", help="OWNER/NAME on GitHub for the CI badge (default: from the remote origin)")
    parser.add_argument("--dry-run", action="store_true", help="list the files, write nothing")
    args = parser.parse_args(argv)

    if not args.project.is_dir():
        parser.error(f"{args.project} is not a folder: create the repository first")
    for option in ("python", "newest_python"):
        if not VERSION.fullmatch(getattr(args, option)):
            parser.error(f"--{option.replace('_', '-')} must look like 3.12")
    if version_key(args.python) > version_key(args.newest_python):
        parser.error("--python is newer than --newest-python")
    if "\n" in args.description:
        parser.error("--description must be one line")

    args.name = normalize(args.name or args.project.resolve().name)
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", args.name):
        parser.error(f"{args.name!r} is no valid package name: use letters, digits and hyphens")
    args.title = args.title or args.name.replace("-", " ").capitalize()
    if args.owner:
        match = re.fullmatch(r"\s*(.+?)\s*<([^<>\s]+@[^<>\s]+)>\s*", args.owner)
        if not match:
            parser.error('--owner must look like "Name <email>"')
        args.owner = match.groups()
    elif args.license == "mit":
        parser.error("--license mit needs --owner as the holder of the copyright")
    args.repo = args.repo or github_repo(args.project)
    if args.repo and not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        parser.error("--repo must look like OWNER/NAME")
    return args


def version_key(version: str) -> tuple[int, ...]:
    """Turn a version such as 3.12 into a tuple that sorts by number."""
    return tuple(int(part) for part in version.split("."))


def normalize(name: str) -> str:
    """Normalize a package name as PEP 503 does: lower case, runs of '.', '_' and '-' become one '-'."""
    return re.sub(r"[-_.]+", "-", name).lower().strip("-")


def github_repo(project: Path) -> str | None:
    """Read OWNER/NAME from the remote origin of the repository, if it points to GitHub.

    Args:
        project (Path): Root folder of the repository.

    Returns:
        str | None: OWNER/NAME, or None without a GitHub remote.
    """
    try:
        result = subprocess.run(["git", "-C", str(project), "remote", "get-url", "origin"],
                                capture_output=True, text=True, check=False)
    except OSError:
        return None
    match = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", result.stdout.strip())
    return match.group(1) if match else None


def values(args: argparse.Namespace) -> dict[str, str]:
    """Collect the values of the placeholders. An empty value removes a line that holds only its placeholder.

    Args:
        args (argparse.Namespace): The checked arguments.

    Returns:
        dict[str, str]: Placeholder name to text.
    """
    versions = [args.python] if args.python == args.newest_python else [args.python, args.newest_python]
    release = args.release
    owner_name, owner_email = args.owner or ("", "")
    badge_url = f"https://github.com/{args.repo}/actions/workflows/ci.yml"
    return {
        "name": args.name,
        "title": args.title,
        "description": args.description,
        "description_escaped": json.dumps(args.description, ensure_ascii=False)[1:-1],
        "python": args.python,
        "python_matrix": json.dumps(versions),
        "python_list": " and ".join(versions),
        "version_comment": "# Set by release-please with each release (.github/workflows/release-please.yml)"
        if release else "",
        "commit_comment": "# Release Please derives the version bump and the changelog from these messages\n"
                          "# and silently skips commits that do not follow the convention"
        if release else "# Keeps the history in the Conventional Commits format used in this repository",
        "release_dependabot": "; release-please makes no release for it" if release else "",
        "release_rule": " Release Please derives the version and the changelog from them." if release else "",
        "release_commits": " required by Release Please" if release else "",
        "release_section": RELEASE_SECTION if release else "",
        "workflow_list": "pre-merge checks, Release Please" if release else "pre-merge checks",
        "license_rule": "" if args.license == "mit" else
        "- **License:** The repository has no license file and grants no license for its code. "
        "Do not add a license file or a license statement.",
        "license_text": "[MIT](LICENSE)" if args.license == "mit" else "No license is granted. All rights reserved.",
        "author_rule": "" if not args.owner else
        f"- Commits are authored by the repository owner. Where the git user is `Claude` (cloud sessions), run "
        f'`git config author.name "{owner_name}"` and `git config author.email "{owner_email}"` in the repository '
        "before the first commit. Do not change `user.name`, `user.email` or the committer: the commit signature "
        "depends on them.",
        "badge": f"[![CI]({badge_url}/badge.svg?branch=main)]({badge_url})" if args.repo else "",
        "year": str(datetime.date.today().year),
        "holder": owner_name,
    }


def render(template: str, data: dict[str, str]) -> str:
    """Fill in the placeholders of a template.

    A line that holds nothing but one placeholder takes a multi-line value, each line indented like the
    placeholder, and disappears if the value is empty.

    Args:
        template (str): Text with {{name}} placeholders.
        data (dict[str, str]): Placeholder values.

    Returns:
        str: The rendered text.

    Raises:
        KeyError: A placeholder has no value.
    """
    lines = []
    for line in template.splitlines():
        alone = PLACEHOLDER.fullmatch(line.strip())
        if alone:
            indent = line[: len(line) - len(line.lstrip())]
            value = data[alone.group(1)]
            lines.extend(indent + part if part else "" for part in value.split("\n") if value)
        else:
            lines.append(PLACEHOLDER.sub(lambda match: data[match.group(1)], line))
    return "\n".join(lines).lstrip("\n") + "\n"


def check(target: str, text: str) -> None:
    """Fail if a rendered file is broken, so that a faulty template is noticed before it is written.

    Args:
        target (str): Path of the file in the project.
        text (str): Rendered content.

    Raises:
        ValueError: The file does not parse or still holds a placeholder.
    """
    if PLACEHOLDER.search(text):
        raise ValueError(f"{target}: placeholder left: {PLACEHOLDER.search(text).group(0)}")
    try:
        if target.endswith(".toml"):
            tomllib.loads(text)
        elif target.endswith(".json"):
            json.loads(text)
        elif target.endswith(".py"):
            compile(text, target, "exec")
    except (tomllib.TOMLDecodeError, json.JSONDecodeError, SyntaxError) as error:
        raise ValueError(f"{target}: {error}") from error


def main(argv: list[str] | None = None) -> int:
    """Write the missing standard files and list what was added, kept and skipped.

    Args:
        argv (list[str] | None): Arguments without the program name; None reads sys.argv.

    Returns:
        int: Exit code, 0 on success, 1 if a template is broken.
    """
    args = parse_args(argv)
    data = values(args)
    src = args.project / "src"
    conditions = {"release": args.release, "mit": args.license == "mit",
                  "main": not (src.is_dir() and any(src.rglob("*.py")))}
    added = kept = skipped = 0
    for template, target, condition in FILES:
        if condition and not conditions[condition]:
            if condition == "main":
                print(f"skip  {target} (src/ already holds Python files)")
                skipped += 1
            continue
        path = args.project / target
        if path.exists():
            print(f"keep  {target} (exists; compare it with assets/{template})")
            kept += 1
            continue
        text = render((ASSETS / template).read_text(encoding="utf-8"), data)
        try:
            check(target, text)
        except ValueError as error:
            print(f"FAIL  {error}", file=sys.stderr)
            return 1
        print(f"add   {target}")
        added += 1
        if not args.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    print(f"\n{added} added, {kept} kept, {skipped} skipped" + (" (dry run, nothing written)" if args.dry_run else ""))
    print(f"name {args.name}, Python {data['python_list']}, release-please {'yes' if args.release else 'no'}, "
          f"license {args.license}, CI badge {args.repo or 'none (no GitHub remote)'}")
    if not (args.project / ".git").exists():
        print("note: the folder is no Git repository yet")
    if not args.dry_run and added:
        print("next: uv lock, uv sync, uv run ruff check ., uv run pytest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
