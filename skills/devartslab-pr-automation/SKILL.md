---
name: devartslab-pr-automation
description: Lab PR automation chain - push opens a PR via the lab GitHub App, CI runs, a trusted approval auto-merges. Use when wiring PR automation into a repo, rolling the pattern to new repos, debugging merge/approval gates, or questions about the automation app, trusted approvers, ruleset bypass actors, or git-sync/git-sweep.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-13 | last_updated: 2026-12-14 -->

# Lab PR Automation

- Org policy: `GITHUB_TOKEN` cannot create or approve PRs in any lab org repo.
- All automation uses the lab's PR-automation GitHub App (named `<brand.slug>-pr-automation`).
- Reference implementation: `tool-github-export` in the lab's GitHub org.

## The app

- `<brand.slug>-pr-automation` (app id in `refs.pr_automation_app_actor_id` of the identity manifest): org-owned, installed on all repos.
- Permissions: contents write, pull_requests write.
- Workflows mint a per-run token via `actions/create-github-app-token@fee1f7d63c2ff003460e3d139729b119787bc349` (v2) with `app-id` + `private-key`; never use `github.token` for `gh pr` calls.

## Secrets and variables

- Org-level, all-repo visibility: secret `LAB_AUTOMATION_PRIVATE_KEY` (app private key), variables `LAB_AUTOMATION_APP_ID` (the app id from `refs.pr_automation_app_actor_id`) and `TRUSTED_APPROVERS` (JSON array of logins allowed to trigger auto-merge).
- GitHub Free does not expose org secrets/variables to private repos; private repos need repo-level copies until they go public.

## The chain (in order)

- `auto-pr.yml` (push to feature branch): opens a PR via the app; skips export-data, renovate, dependabot, factory branches.
- `ci.yml`: a repo-appropriate check emits the required `test` status on the PR; repos without a project test command use a minimal successful `test` job.
- `auto-merge-on-approve.yml` (pull_request_review submitted): job runs only when `TRUSTED_APPROVERS` is set; a step validates the JSON array and exact-matches the reviewer, then queues a squash merge with `gh pr merge --squash --auto --delete-branch` so required checks can finish after approval.
- Automation data branches (e.g. `export-data-*`): same create + merge, no approval, because the app is a ruleset bypass actor.
- `conflict-watch.yml` (push to main + 6h cron): labels and comments on open PRs that conflict with main; removes the `merge-conflict` label once mergeable again.

## Ruleset

- `default-branch-protection` per repo (fleet skill owns it): `pull_request` with `required_approving_review_count: 1` + required status check.
- Bypass actors use `bypass_mode: pull_request` only.
- Integration = the app actor id (`refs.pr_automation_app_actor_id`): lets data PRs merge without approval, still respects status checks.
- User = the owner actor id (`refs.pr_automation_owner_actor_id`): keeps self-authored PRs mergeable (GitHub ignores self-approvals).

## Local cleanup

- `git sync`: checkout default branch, pull `--ff-only`, list open PRs with mergeable state (flags CONFLICTING), then sweep.
  - Refuses on dirty tree.
- `git sweep`: lists stale branches (remote gone or merged), y/N confirm per branch.
- Source of truth: the workspace `scripts/git-sync/` and `scripts/git-sweep/` dirs; installed copies in `~/.local/bin/`.

## Rollout to a new repo (in order)

- Copy `.github/workflows/auto-pr.yml` + `auto-merge-on-approve.yml` from tool-github-export, then replace every `actions/create-github-app-token@v2` with the pinned SHA above.
- Add a repo-appropriate `.github/workflows/ci.yml` that emits the ruleset's required `test` check; do not copy Python `uv sync` CI into repos without `pyproject.toml`.
- Secrets/variables come from the org level; repo-level copies only while the repo is private.
- From the installed github-fleet skill directory, run `ORG=<github_org> APP_ACTOR_ID=<app actor id> OWNER_ACTOR_ID=<owner actor id> ./github-fleet.sh apply <repo>` with both actor ids resolved from the identity manifest `refs`; the repo argument scopes reconciliation and the env vars install the app + owner bypass actors.
  - Verify the ruleset after apply.
- Skip the approval rule only for repos that must stay fully automatic.

## Gotchas

- `gh pr` needs `-R "$REPO"` or a checkout in PR-triggered jobs; runners have no git remote otherwise.
- Devin Review posts COMMENTED reviews, not approvals; Autoapprover (Settings > Review > Autoapprover, beta) is what submits real approvals.
- `pull_request_review` workflows run from the base branch, so a new workflow only takes effect after its own merge.
