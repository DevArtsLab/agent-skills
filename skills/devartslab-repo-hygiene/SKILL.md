---
name: devartslab-repo-hygiene
description: "Fleet-wide read-only audit of lab file/rules conventions across every git repo under a root: tracked files in runtime dirs, skills-lock provenance, foreign lockfiles, secret-shaped strings, unignored .agents dirs, absolute local paths in tracked files. Use to audit repo hygiene, sweep the workspace for rule drift, or verify conventions before publishing a repo."
---

# Repo hygiene audit

<!-- author: Amir Olyaei | DevArts Lab | created: 2026-12-11 | last updated: 2026-12-11 -->

`scripts/audit_repos.py <scan_root> [--verbose]` walks every child dir containing `.git` (plus the root itself), audits tracked files only, prints `FAIL`/`WARN`/`ok` per repo, exits 1 on any fail. Read-only; it reports, never fixes.

## Checks

- **fail** — tracked files inside `notes/`, `data/`, `transcripts/` (runtime dirs must stay gitignored).
- **fail** — `skills-lock.json` entries with `sourceType: "local"` (provenance/drift tracking broken; reinstall from the GitHub source).
- **fail** — `package-lock.json`/`yarn.lock` tracked beside `pnpm-lock.yaml` or `packageManager=pnpm` (foreign package manager; see the lab's pnpm fleet tooling).
- **fail** — secret-shaped strings in tracked files: `AKIA…`, `sk-…`, `xox[baprs]-…`, private-key blocks.
- **warn** — secret-shaped strings that look like fixtures (repeated/sequential digits, `your-`, `example`, `placeholder` markers) or live under `test|fixture|example|docs` paths.
- **warn** — `.agents/` on disk but not covered by `.gitignore` (a vendored skill install would become committable); tracked files under `.agents/` are also warned.
- **warn** — `skills-lock.json` entry with no installed `.agents/skills/` copy (stale lock).
- **warn** — absolute `/Users/…` or `/home/…` paths in tracked files (public-repo rule).

## Reading results

- `--verbose` also lists repos with no findings (default prints only WARN/FAIL).
- Secret findings list file names, not token values — never print matched secrets.
- Warns are informational; fails are policy violations. A fail does not mean a real leaked secret — it means a secret-shaped string needs a human look.
- Untracked/ignored files are invisible to the audit by design (it checks committed state, matching the "committed reality" rule).

## Pitfalls

- [ ] `sk-` needs a non-word lookbehind — slugs like `risk-specific` and repo names like `sk-python-boilerplate` false-positive without it.
- [ ] grep -E lacks lookbehind; spot-check matches with Python `re`.
- [ ] Test/fixture paths get warn-tier, not silence — real keys do get pasted into test files.
