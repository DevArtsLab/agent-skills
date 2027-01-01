---
name: devartslab-github-fleet
description: Enforce lab GitHub repo hygiene across the org (default-branch protection rulesets). Use when creating GitHub repos, auditing branch protection, checking ruleset drift, or questions about repo governance (force-push, deletion, PR requirements).
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-06 | last_updated: 2027-01-01 -->

# GitHub Fleet Policy

- Every repo in the lab's GitHub org protects its default branch with a repository ruleset named `default-branch-protection`; the org resolves from the identity manifest (`github.org`).

## Standard ruleset

- `deletion`: default branch cannot be deleted
- `non_fast_forward`: force pushes to the default branch are rejected
- `pull_request`: `REQUIRED_APPROVING_REVIEW_COUNT` approving reviews required; unresolved review threads block merges; last-push and unattributed-change approvals follow `scripts/lab.conf`
- The ruleset count and the `REQUIRED_APPROVING_REVIEW_COUNT` org/repo variable read by `auto-merge-on-approve` are two copies of one policy: change them together, then rerun `apply` so ruleset and workflow gate stay in sync
- `required_status_checks`: the `test` check (blueprint `ci.yml`) must pass
- Bypass actors: `APP_ACTOR_ID` and `OWNER_ACTOR_ID` env values only, pull_request mode; unset values emit no actor IDs
- Targets `~DEFAULT_BRANCH`, so it follows whatever branch is default (main, master, v1, ...)
- `--strict` is accepted for compatibility; the standard already includes PR and check rules

- `apply` also sets `delete_branch_on_merge`, `allow_auto_merge`, `allow_merge_commit` and disables squash and rebase merges on the repo; merge commits preserve commit signatures, squash and rebase do not.

## Operations

`github-fleet.sh` is the single entry point (run from this skill dir):

```bash
./github-fleet.sh check                 # audit every repo in the org
./github-fleet.sh check session-voice   # audit specific repos
./github-fleet.sh apply                 # apply ruleset org-wide
./github-fleet.sh apply --strict repo   # stricter variant on one repo
./github-fleet.sh create my-repo        # gh repo create + protect
./github-fleet.sh sonar                 # audit SonarCloud config files
./github-fleet.sh prune feat-x y        # delete named merged branches here
```

- `ORG` env var overrides the target org (default: identity manifest `github.org` via `scripts/identity/resolve.py`).
- Org-wide enumeration skips fork and archived repos automatically; explicitly named repo arguments are never filtered. Repos exempt from PR automation (not governance) are excluded by the stub-seeder exclusion list in the tool-pr-automation hub, not here.

- `sonar` mode flags `sonar-project.properties` files - SonarCloud automatic analysis ignores them; the config filename for autoscan is `.sonarcloud.properties`.
- Repos with no sonar file report INFO (still analyzed with defaults; SonarCloud auto-provisions the project).

- `prune` deletes only branches named on the command line, in the repo of the current directory.
- Nothing is selected implicitly (merged branches may be deliberate snapshots or separate product lines):

- `./github-fleet.sh prune <branch> [<branch> ...]` : branch names required, glob patterns rejected
- a branch is deleted only when merged: tip is an ancestor of `origin/<default>`, or its tip SHA matches a merged PR head (squash / rebase merges); checked-out and default branches are always kept
- every deletion is gated by a fresh sudo auth (`sudo -k` then `sudo -v`): only a human at a terminal can type the password, so agents cannot self-authorize; on failure the branch is kept (`DENIED`) and the script exits non-zero
- sudo is the auth check only, git never runs as root
- agents: run only when the user names the branch

## Automation on strict repos

- Direct `git push` from Actions to a strict default branch is rejected (GH013); data-commit workflows ship changes via branch + PR instead and need `pull-requests: write` in permissions.
- `apply` rewrites the whole ruleset, so bypass actors added by hand are wiped on reconcile; actors survive only when `APP_ACTOR_ID` or `OWNER_ACTOR_ID` is set.

Standard write-back pattern (reference: tool-github-export `export.yml`):

1. `permissions`: `contents: write` + `pull-requests: write`
2. Commit to `some-prefix-${{ github.run_id }}`, push that branch
3. `gh pr create`, then `gh pr merge --auto --merge --delete-branch`

- `--auto` is required, not optional: plain `gh pr merge` lands instantly and skips review and checks.
- Auto-merge waits for the ruleset's required `test` check, which the blueprint `ci.yml` provides; `apply` enables the repo's Allow auto-merge setting.
- Approval-triggered merges must not queue native auto-merge: wait until the PR is mergeable, then run synchronous `gh pr merge --match-head-commit <approved sha>` so GitHub validates the head at merge time.
- PR creation also needs a token allowed to merge: the lab automation GitHub App via `actions/create-github-app-token` when `GITHUB_TOKEN` is insufficient.

- `check` audits this: on strict repos it warns when a workflow pushes to default without a PR (will fail GH013), queues auto-merge after an approval, merges instantly without `--match-head-commit`, merges with `--squash`/`--rebase` (rejected on merge-only repos), or merges PRs while the ruleset lacks `required_status_checks` (nothing to wait for).

## When to run

- **Repo creation**: use `github-fleet.sh create` instead of bare `gh repo create`, or run `apply` right after the first push.
- **Fleet audits**: `check` reports PASS/WARN/FAIL per repo; exit 1 on any FAIL (same convention as pnpm-fleet / shadcn-fleet).
- **Reconcile drift**: `apply` updates an existing ruleset in place (PUT by id), so re-running restores the standard after manual edits.

## Free-org constraints

- Org-level rulesets need a paid plan - per-repo rulesets are the mechanism.
- Rulesets only enforce on **public** repos on GitHub Free.
  - A ruleset on a private repo is stored but inactive; `check` still passes (it audits the ruleset's existence, enforcement flag, and pull_request parameters, not live enforcement).
- Some repos have nonstandard default branches (`master`, `v1`, `feat/attio-sync`, `2026-11-11`); `~DEFAULT_BRANCH` covers all of them.
