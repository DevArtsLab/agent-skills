---
name: devartslab-python-blueprint
description: Lab standard for Python projects - uv-managed pyproject, lockfile, ruff, pytest, standard Makefile. Use when creating a Python project, migrating a repo to the lab Python layout, or answering "how do we structure Python here?" questions. Applies to every repo with Python code except upstream forks.
---

# Python project blueprint

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-09 | last_updated: 2026-12-09 -->

- The lab's one Python shape.
- `project-blueprint` renders it (`has_python: true`); this skill is the checklist for new repos, migrations, and reviews.

## Toolchain

- `uv` for everything: venv, install, run.
  - No pip, poetry, conda, or `requirements.txt`.
- `uv` installed via `mise` (fleet-pinned, same mechanism as pnpm).
- `.python-version` at repo root; `requires-python = ">=3.12"` in pyproject.

## Dependency files

- `pyproject.toml` is the single dep source.
  - No requirements.txt, setup.py, setup.cfg, Pipfile.
- Runtime deps → `[project].dependencies`; dev deps → `[dependency-groups] dev` (ruff, pytest).
- `uv.lock` committed.
  - `uv sync` installs; `uv lock --upgrade` bumps.
- Build backend: hatchling.
- `src/<pkg>/` layout for libraries and CLIs; flat layout allowed for app repos (opt-out).

## Quality gates

- Ruff configured in `[tool.ruff]` (lint + format + isort), not invoked ad hoc.
- pytest config in `[tool.pytest.ini_options]`; `tests/` shipped by the template.
- `Makefile` standard targets: `install` (`uv sync`), `check` (ruff + typecheck), `test` (pytest), `validate` (check + test).
  - `make check` is the agent entrypoint.
- Makefiles call `.venv/bin/<tool>` - versions live only in `uv.lock`, never pinned in commands.
  - Optional hardening: `[tool.ruff] required-version` to catch ad-hoc `uvx ruff` runs.
- Bumps come from Renovate (shared `renovate-config` preset: pep621/uv/pyenv managers + lockfile maintenance) or `uv lock --upgrade`, not hand edits.

## Hygiene

- `.gitignore`: `.venv/`, `__pycache__/`, `*.pyc`, `.ruff_cache/`, `.pytest_cache/`, `.mypy_cache/`, `dist/`, `*.egg-info/`, `.env*`.
- Agent runtime dirs gitignored: `notes/`, `data/`, `transcripts/` (write-boundary rule).
- Secrets: `secrets.env.tpl` + gitignored `.env.local` resolving `keychain://` refs via envrun.
  - Never literal secrets.
  - Launch via `make run CMD='...'` where the Makefile provides it.

## Migrating a repo

1. Move every requirements.txt entry into `pyproject.toml` dependencies; delete requirements.txt.
2. Add `.python-version` (match the ruff target), `[dependency-groups] dev` with ruff+pytest.
3. `uv lock && uv sync` - commit `uv.lock`, delete `venv/` or stale `.venv/` and recreate via `uv venv`.
4. Replace Makefile Python commands with `.venv/bin/python` calls; add `install`/`validate` if missing.
5. Extend the `.gitignore` python block; remove pip/poetry mentions from README and AGENTS.
