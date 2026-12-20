---
name: installing-token-toolkit
description: Installs, updates or removes tkit, a toolkit that saves tokens and cost when Claude Code works in a Python project. It adds a project map at session start, guards against reading large or unchanged files, summarized builds and tests, cheap subagents and a cost display, with profiles for CAD, data and machine learning projects. Use when someone wants to install, set up, update or remove the token toolkit or tkit, asks how Claude Code can use fewer tokens or cost less in a repository, or has several repositories with tkit to bring up to date. Not for questions about a subscription, usage limits or API prices.
license: MIT
compatibility: Claude Code and Python 3.11 or newer. On Windows also Git Bash. Nothing else has to be installed.
---

# Installing the token toolkit

The toolkit is copied into the project (`.claude/`, a block in CLAUDE.md, a line in `.gitignore`) and committed there. The
plugin itself changes nothing in a project until the installer runs.

**Ask before you write.** The installer adds hooks: from then on Claude Code runs `.claude/tkit/tkit.py` at each session start,
with each message and before each Read, Grep and Bash call, for everyone who opens the repository. Before a first installation,
show the user the dry run and wait for a yes. For an update, the request of the user is enough.

**Follow the Git rules of the user,** for example a new branch for each change. Do not commit unless they want it.

## The installer

```
python "${CLAUDE_SKILL_DIR}/../../token_toolkit/install.py" <command> PROJECT [options]
```

| Command | Use |
|:---|:---|
| `install PROJECT --profile NAME` | First installation. Repeat `--profile` to combine profiles |
| `update PROJECT` | New version. Keeps the profiles, `tkit.toml` and all files the user changed |
| `uninstall PROJECT` | Removes the toolkit. `--purge` also removes `tkit.toml` |
| `workspace DIR` | Hooks for a folder that holds several repositories with tkit |
| `profiles` | Lists the profiles |

`--dry-run` works with `install`, `update` and `uninstall`: its list says "added" and "updated", but nothing is written. `--no-statusline` leaves out the cost display. Use `python3` if
`python` does not exist; the version must be 3.11 or newer.

## Installing

1. Check that PROJECT is the root of a Git repository with Python code. If `.claude/tkit/manifest.json` exists, it is an update.
2. Choose the profile from the files, and say why:
   - `cad`: Python code that creates CAD files (CadQuery, build123d). A few STL or STEP files without such code are no reason
   - `data`: data files in the repository, pipelines, analytics
   - `ml`: models, training and evaluation. Together with `data`
   - none of them: leave `--profile` out, the core works for every Python project

   If the project is mostly in another language, say so: the map and the look-ups understand only Python and Markdown, so the
   benefit is small.
3. Run it with `--dry-run`, then say what will change and ask. Name at least: the number of new files, the hooks, the block in
   CLAUDE.md, the status line, the read-only `tkit` commands that run without approval, and Sonnet as the model of subagents that
   do not name one (section 8 of "How it works" in the README).
4. Run it. Read the output of `doctor` at the end and pass on what it flags.
5. Tell the user what to do next:
   - commit `.claude/`, `CLAUDE.md` and `.gitignore`;
   - start a new session in the project, because hooks load only at the start;
   - run `/tkit-tune` once there: it fills in the build and test commands. Run `/slim-claude-md` if `doctor` calls CLAUDE.md too long.

## Updating

Run `update PROJECT --dry-run`, then `update PROJECT`. Both print the old and the new version; what changed between them is in the
section "Versions" of the README. Afterwards the user commits `.claude/` and `CLAUDE.md` and starts a new session. For several repositories, do the dry run for all of them first and show
one table: repository, old version, files that change, files that are kept.

`kept ... (changed locally)` means that the user edited this file. Never use `--force` without asking: it overwrites the edit.

## Removing

`uninstall PROJECT` restores `settings.json` and CLAUDE.md to what they were without the toolkit. Files that the user changed stay
and are listed. The line `.claude/cache/` in `.gitignore` stays too.

## More

All commands of `tkit`, the configuration, the rules behind the guards, risks and limits are in the README of the plugin:
`${CLAUDE_SKILL_DIR}/../../README.md`. It is long, so search it for the heading you need. A complete configuration of a CAD project:
`${CLAUDE_SKILL_DIR}/../../examples/leanbuild/tkit.toml`.

The savings are estimates and depend on the project. Do not promise a figure; `tkit savings` shows after a session whether it paid off.
