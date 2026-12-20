---
name: devartslab-repo-hygiene
description: "Read-only audits of lab repo state: audit_repos.py sweeps every git repo under a root for convention violations (tracked runtime-dir files, skills-lock provenance, foreign lockfiles, secret-shaped strings, unignored .agents, local paths); env_doctor.py checks one repo's referenced env vars against env/.env*/Keychain resolution. Use for repo hygiene audits, rule drift sweeps, publish readiness, or env/secrets onboarding checks."
---

# Repo hygiene audit

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-11 | last_updated: 2026-12-14 -->

- `scripts/audit_repos.py <scan_root> [--verbose]` walks every child dir containing `.git` (plus the root itself), audits tracked files only, prints `FAIL`/`WARN`/`ok` per repo, exits 1 on any fail.
- Read-only; it reports, never fixes.

## Checks

- **fail** - tracked files inside `notes/`, `data/`, `transcripts/` (runtime dirs must stay gitignored).
- **fail** - `skills-lock.json` entries with `sourceType: "local"` (provenance/drift tracking broken; reinstall from the GitHub source).
- **fail** - `package-lock.json`/`yarn.lock` tracked beside `pnpm-lock.yaml` or `packageManager=pnpm` (foreign package manager; see the lab's pnpm fleet tooling).
- **fail** - secret-shaped strings in tracked files: `AKIA…`, `sk-…`, `xox[baprs]-…`, private-key blocks.
- **warn** - secret-shaped strings that look like fixtures (repeated/sequential digits, `your-`, `example`, `placeholder` markers) or live under `test|fixture|example|docs` paths.
- **warn** - `.agents/` on disk but not covered by `.gitignore` (a vendored skill install would become committable); tracked files under `.agents/` are also warned.
- **warn** - `skills-lock.json` entry with no installed `.agents/skills/` copy (stale lock).
- **warn** - absolute `/Users/…` or `/home/…` paths in tracked files (public-repo rule).

- Exceptions: a tracked `.repo-hygiene` file at the repo root lists `allow:<rule>:<target>` lines (rules: `runtime-dir`, `secret`, `local-path`, `agents`; `<target>` or `*`) - the repo documents its own sanctioned deviations, like the pnpm-fleet exceptions list.

## env_doctor.py

- `scripts/env_doctor.py <repo> [--verbose]` answers "can I run this repo now": scans code for env-var references (`os.environ[.get|.setdefault]`, `os.getenv`, `process.env`) plus `.env.example` keys, then resolves each var against process env, root `.env*` files, and Keychain (service = `<org>-<repo>`, then repo dir name, then `<org>`).
  - Complement, not duplicate: generated repos enforce their declared `project.json` contract via `scripts/check-env.sh` inside `make check`; env_doctor audits what the code actually references beyond that contract.

- Tiers: `ok` (resolved, shows source), `MISS` (required, unset), `opt` (has code default or a safe-read exists), `ci` (platform-injected: `GITHUB_`, `ACTIONS_`, `VERCEL*`, `NETLIFY_`, `PORT`, `CI`).
  - Exit 1 on any MISS.
- Skips hidden dirs (except `.github`), dependency/build dirs, universal vars (`PATH`, `HOME`, …), and files >1MB.
  - Never prints values.

## Reading results

- `--verbose` also lists repos with no findings (default prints only WARN/FAIL).
- Secret findings list file names, not token values - never print matched secrets.
- Warns are informational; fails are policy violations.
  - A fail does not mean a real leaked secret - it means a secret-shaped string needs a human look.
- Untracked/ignored files are invisible to the audit by design (it checks committed state, matching the "committed reality" rule).

## Pitfalls

- [ ] `sk-` needs a non-word lookbehind - slugs like `risk-specific` and repo names like `sk-python-boilerplate` false-positive without it.
- [ ] grep -E lacks lookbehind; spot-check matches with Python `re`.
- [ ] Test/fixture paths get warn-tier, not silence - real keys do get pasted into test files.
- [ ] `git check-ignore` on a nonexistent dir path misses dir-only patterns - probe a file under the dir (`.agents/skills/x`).
- [ ] env_doctor: a var is optional when ANY safe-read exists - guarded `os.environ["X"]` under `if os.environ.get("X")` is common.
