---
name: devartslab-github-fleet
description: Enforce DevArts Lab GitHub repo hygiene across the org (default-branch protection rulesets). Use when creating GitHub repos, auditing branch protection, checking ruleset drift, or questions about repo governance (force-push, deletion, PR requirements).
---

# GitHub Fleet Policy

Every repo in the `DevArtsLab` org protects its default branch with a
repository ruleset named `default-branch-protection`.

## Standard ruleset

- `deletion`: default branch cannot be deleted
- `non_fast_forward`: force pushes to the default branch are rejected
- `--strict` adds `pull_request` (0 approvals): changes must come via PR
- Targets `~DEFAULT_BRANCH`, so it follows whatever branch is default
  (main, master, v1, ...)

## Operations

`github-fleet.sh` is the single entry point (run from this skill dir):

```bash
./github-fleet.sh check                 # audit every repo in the org
./github-fleet.sh check session-voice   # audit specific repos
./github-fleet.sh apply                 # apply ruleset org-wide
./github-fleet.sh apply --strict repo   # stricter variant on one repo
./github-fleet.sh create my-repo        # gh repo create + protect
./github-fleet.sh sonar                 # audit SonarCloud config files
./github-fleet.sh prune                 # prune current repo dir only
./github-fleet.sh prune /path/to/repo   # prune specific clones
# no fleet-wide prune: merged branches may be kept as snapshots or
# separate product lines; deletion only runs where the user points
```

`ORG` env var overrides the target org (default `DevArtsLab`).

`sonar` mode flags `sonar-project.properties` files — SonarCloud automatic
analysis ignores them; the config filename for autoscan is
`.sonarcloud.properties`. Repos with no sonar file report INFO (still
analyzed with defaults once imported into the SonarCloud org).

`prune` mode deletes local branches whose upstream is gone: `branch -d`
when the branch is an ancestor of the default branch (merge-commit PRs);
for squash/rebase merges it verifies a merged PR via `gh pr list` before
`branch -D`. Branches that are checked out or have no merged PR are kept
(SKIP/WARN). There is intentionally no fleet-wide prune: deletion only
runs on the repo(s) the user explicitly names — merged branches may still
be intentional snapshots or separate product/deployment lines.

## When to run

- **Repo creation**: use `github-fleet.sh create` instead of bare
  `gh repo create`, or run `apply` right after the first push.
- **Fleet audits**: `check` reports PASS/WARN/FAIL per repo; exit 1 on any
  FAIL (same convention as pnpm-fleet / shadcn-fleet).
- **Reconcile drift**: `apply` updates an existing ruleset in place (PUT
  by id), so re-running restores the standard after manual edits.

## Free-org constraints

- Org-level rulesets need a paid plan — per-repo rulesets are the mechanism.
- Rulesets only enforce on **public** repos on GitHub Free. A ruleset on a
  private repo is stored but inactive; `check` still passes (it audits the
  ruleset's existence + enforcement flag, not live enforcement).
- Some repos have nonstandard default branches (`master`, `v1`,
  `feat/attio-sync`, `2026-11-11`); `~DEFAULT_BRANCH` covers all of them.
