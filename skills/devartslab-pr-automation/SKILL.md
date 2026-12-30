---
name: devartslab-pr-automation
description: Lab PR automation chain - push opens a PR via the lab GitHub App, CI runs, a trusted approval auto-merges. Use when wiring PR automation into a repo, rolling the pattern to new repos, debugging merge/approval gates, or questions about the automation app, trusted approvers, ruleset bypass actors, or git-sync/git-sweep.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-13 | last_updated: 2026-12-29 -->

# Lab PR Automation

- Org policy: `GITHUB_TOKEN` cannot create or approve PRs in any lab org repo.
- PR creation and merging use the lab's PR-automation GitHub App (named `<brand.slug>-pr-automation`); conflict-watch label/comment sweeps use `GITHUB_TOKEN`.
- Copy automation files only from `workflows/` and `scripts/` in this skill: `auto-pr.yml`, `auto-merge-on-approve.yml`, `ci.yml`, `conflict-watch.yml`, `scripts/classify-dep-pr.sh`; never copy a repo's checked-in files. `classify-dep-pr.sh` lands at `.github/scripts/classify-dep-pr.sh` and is the single source of the dependency-update classification used by both auto-merge jobs. `fleet-sync.yml` runs only in agent-skills as the control plane; it is never copied to another repo; the rollout list gains `workflows/fleet-sync.yml` for the control-plane repo only, so the installed copy cannot drift from this skill copy.

## The app

- `<brand.slug>-pr-automation` (app id in `refs.pr_automation_app_actor_id` of the identity manifest): org-owned, installed on all repos.
- Permissions: contents write, pull_requests write.
- PR-mutating workflows mint a per-run token via the pinned `actions/create-github-app-token` ref in each workflow with `client-id` + `private-key`, downscoped via `permission-*` inputs; `github.token` never creates or merges PRs.

## Secrets and variables

- Org-level, all-repo visibility: secret `LAB_AUTOMATION_PRIVATE_KEY` (app private key), variables `LAB_AUTOMATION_CLIENT_ID` (the app's OAuth client ID, passed to the `client-id` input), `TRUSTED_APPROVERS` (JSON array of logins allowed to trigger auto-merge), and `REQUIRED_APPROVING_REVIEW_COUNT` (`0` merges clean same-repo PRs without a trusted approval).
- GitHub Free does not expose org secrets/variables to private repos; private repos need repo-level copies until they go public.
- Repo variable `AUTO_PR_SKIP_BRANCHES`: space-separated shell globs for branches whose owning automation opens PRs itself, for example `export-data-*`; matching branches skip `auto-pr` before the existing-PR lookup.
- Repo variable `AUTO_MERGE_DISMISS_REVIEWERS`: JSON array of bot logins (for example `["devin-ai-integration[bot]"]`) whose stale `CHANGES_REQUESTED` reviews `auto-merge-on-approve` may dismiss. A review is stale only when the same bot submitted a newer review that is not `CHANGES_REQUESTED`; a bot's latest blocking review is never dismissed. Leave unset or `[]` to disable.

## The chain (in order)

- `auto-pr.yml` (push to feature branch): opens a PR via the app; skips renovate, dependabot, factory branches plus branches matching `AUTO_PR_SKIP_BRANCHES`; checks for an existing open PR before minting the app token, treats a missing branch as benign, then skips branches with no commits ahead through URL-encoded compare refs.
- `ci.yml`: detects Node and Python ecosystems recursively, installs locked dependencies, and runs declared build/test scripts (the default npm placeholder test script is skipped); repos with no recognized ecosystem fail closed unless they carry an empty `.github/ci-allow-no-ecosystem` sentinel; a `[project]` pyproject without `uv.lock` fails unless the repo root or package dir carries an empty `.github/ci-allow-unlocked-pyproject` sentinel, which falls back to installing `requirements*.txt` only; a `package.json` without a lockfile fails until one is committed. Dependency lifecycle scripts are always skipped at install; requirements files install wheel-only. Node version follows `.nvmrc`/`.node-version`, else the root `engines.node` range resolved by `setup-node`.
- `auto-merge-on-approve.yml` (pull_request_review submitted, check_run or workflow_run completed): job runs for same-repo PRs when `TRUSTED_APPROVERS` is set or `REQUIRED_APPROVING_REVIEW_COUNT` is `0`; approval mode validates the JSON array, exact-matches the reviewer, resolves the latest trusted approval on check completion, refuses a missing or stale review commit, and requires `reviewDecision: APPROVED`; zero-approval mode uses the current head as the expected merge SHA. Both modes hold on `CHANGES_REQUESTED`. Both modes wait for a mergeable state, then a per-PR merge job revalidates the head and runs a synchronous merge with `gh pr merge --match-head-commit <sha>`; it never queues native auto-merge. The merge deletes the head branch except for long-lived branches (the default branch, `dev`, `stage`, `staging`, `production`, `gh-pages`, `release/*`), which are kept. Merge method is always `--merge`, preserving every commit; squash merges are not used. Both jobs classify dependency PRs through `.github/scripts/classify-dep-pr.sh` fetched from the default branch via the contents API with a blob-sha check; major updates and updates not provably non-major (single-version or version-less titles without minor/patch metadata) hold for a human merge.
- `conflict-watch.yml` (push to default branch, same-repo PR lifecycle events, daily cron, manual): labels and comments on open PRs that conflict with the default branch via `GITHUB_TOKEN`; removes the `merge-conflict` label once mergeable again; retries once when `mergeable` reports UNKNOWN.

## Ruleset

- `default-branch-protection` per repo (fleet skill owns it): `pull_request` with centralized approval-count/thread-resolution policy + required status check.
- Bypass actors use `bypass_mode: pull_request` only.
- Integration = the app actor id (`refs.pr_automation_app_actor_id`): lets data PRs merge without approval, still respects status checks.
- User = the owner actor id (`refs.pr_automation_owner_actor_id`): keeps self-authored PRs mergeable (GitHub ignores self-approvals).

## Local cleanup

- Required final step of the merge chain: after any PR merges, automated or manual, run `git sync` in the local checkout; the chain is not complete until local default is fast-forwarded and stale branches swept.
- `git sync`: checkout default branch, pull `--ff-only`, list open PRs with mergeable state (flags CONFLICTING), then sweep.
  - Refuses on dirty tree.
- `git sweep`: lists stale branches (remote gone or merged), y/N confirm per branch.
- Source of truth: the workspace `scripts/git-sync/` and `scripts/git-sweep/` dirs; installed copies in `~/.local/bin/`.

## Fleet sync (control plane)

- `fleet-sync.yml` runs in agent-skills via workflow_dispatch; `apply` unchecked audits only. Enumeration: org repos minus forks, archives, and `.github/fleet-exclude.txt` entries. The audit pre-vets ci hard gates from a recursive tree scan: it provisions `.github/ci-allow-no-ecosystem` and `.github/ci-allow-unlocked-pyproject` sentinels where the gates require them, and warns on lockfile-less package.json files, declared lifecycle scripts or postinstall deps, and requirements/pyproject sources that cannot resolve to wheels.
- Apply mode: per repo missing files, creates branch `fleet-sync/<run>`, commits the skill's workflow copies plus a generated `.github/CODEOWNERS` (`/.github/workflows/ @<FLEET_OWNER>`), and opens a PR through the app; existing CODEOWNERS files gain a `/.github/allow-* @<FLEET_OWNER>` rule when absent; human review and merge stay in the loop.
- Apply mode also sets `AUTO_MERGE_DISMISS_REVIEWERS` on each private repo (public repos read it from org config); needs the app granted Variables write, otherwise it warns and the variable is set manually.
- `FLEET_OWNER` repo variable on the control plane: owner login written into generated CODEOWNERS files.

## Rollout to a new repo (in order)

- Preferred: run `fleet-sync` with `apply` checked; it opens a PR carrying the current skill copies. Manual fallback: copy `workflows/auto-pr.yml`, `auto-merge-on-approve.yml`, `ci.yml`, and `conflict-watch.yml` into the repo's `.github/workflows/` and `scripts/classify-dep-pr.sh` into `.github/scripts/`; the pinned app-token SHA is already in place. Repos with no recognized manifest need an empty `.github/ci-allow-no-ecosystem` file or the gate fails closed.
- Extend `ci.yml` only when the repo needs checks beyond install plus declared build/test scripts; whatever runs must emit the ruleset's required `test` check.
- Secrets/variables come from the org level; repo-level copies only while the repo is private.
- Set `AUTO_PR_SKIP_BRANCHES` when automation-managed branches open their own PRs; leave unset when none.
- Set `AUTO_MERGE_DISMISS_REVIEWERS` to `["devin-ai-integration[bot]"]` when Devin Review is used; leave unset otherwise.
- From the installed github-fleet skill directory, run `ORG=<github_org> APP_ACTOR_ID=<app actor id> OWNER_ACTOR_ID=<owner actor id> ./github-fleet.sh apply <repo>` with both actor ids resolved from the identity manifest `refs`; the repo argument scopes reconciliation and the env vars install the app + owner bypass actors.
  - Verify the ruleset after apply.
- Skip the approval rule only for repos that must stay fully automatic.

## Gotchas

- Fork PRs never emit the required `test` check: the gate triggers on same-repo pull_request events only, so fork contributions need a maintainer-pushed branch; merge them by pushing the fork head to a same-repo branch.
- Stale bot reviews: when the review decision is not `APPROVED`, the resolver dismisses `CHANGES_REQUESTED` reviews from `AUTO_MERGE_DISMISS_REVIEWERS` logins that a newer same-bot review already superseded (Devin Review only comments or requests changes, so a fixed PR would deadlock on its old request otherwise). Dismissal uses the app token, needs `pull-requests: write`, and never touches a bot's latest `CHANGES_REQUESTED` or any human review.
- Automation data branches (e.g. `export-data-*`): owning workflow creates and merges without approval because the app is a ruleset bypass actor; list their branch globs in `AUTO_PR_SKIP_BRANCHES` so `auto-pr` does not race them.
- `gh pr` needs `-R "$REPO"` or a checkout in PR-triggered jobs; runners have no git remote otherwise.
- Devin Review posts COMMENTED reviews, not approvals; Autoapprover (Settings > Review > Autoapprover, beta) is what submits real approvals.
- `pull_request_review` workflows run from the base branch, so a new workflow only takes effect after its own merge.
