---
name: devartslab-pr-automation
description: Lab PR automation policy. The fleet consumes reusable workflows hosted in the DevArtsLab/tool-pr-automation hub repo via thin caller stubs; the hub also owns the stub-seeder control plane. Use when touching PR automation, workflow secrets, or the seeder.
allowed-tools:
  - read
  - grep
  - glob
  - exec
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-14 | last_updated: 2026-12-31 -->

# Lab PR Automation

- Org policy: `GITHUB_TOKEN` cannot create or approve PRs in any lab org repo.
- PR creation and merging use the lab's PR-automation GitHub App (named `<brand.slug>-pr-automation`); conflict-watch label/comment sweeps use `GITHUB_TOKEN`.
- Fleet repos carry thin caller stubs under `.github/workflows/` that `uses:` the hub's reusable workflows pinned to `@v1` (canary cohort pins `@v1-canary`); each stub carries a `# stub-schema: N` marker the seeder uses to gate rewrites.
- The hub repo `DevArtsLab/tool-pr-automation` is the only place automation logic lives; never copy a repo's checked-in workflow files to another repo.
- `ci` is a composite action at `.github/actions/ci` (keeps the required `test` check name); `auto-pr`, `auto-merge-on-approve`, `conflict-watch` are reusable workflows.
- `classify-dep-pr.sh` lives in the hub and is fetched by the merge path pinned to the caller's ref (parsed from `job.workflow_ref`) with a blob-sha check; per-repo copies are deleted by the seeder.

## The app

- `<brand.slug>-pr-automation` (app id in `refs.pr_automation_app_actor_id` of the identity manifest): org-owned, installed on all repos.
- Permissions: contents write, pull_requests write.
- PR-mutating workflows mint a per-run token via the pinned `actions/create-github-app-token` ref in each workflow with `client-id` + `private-key`, downscoped via `permission-*` inputs; `github.token` never creates or merges PRs.

## Secrets and variables

- Org-level, all-repo visibility: secret `LAB_AUTOMATION_PRIVATE_KEY` (app private key), variables `LAB_AUTOMATION_CLIENT_ID` (the app's OAuth client ID, passed to the `client-id` input), `TRUSTED_APPROVERS` (JSON array of logins allowed to trigger auto-merge), and `REQUIRED_APPROVING_REVIEW_COUNT` (`0` merges clean same-repo PRs without a trusted approval).
- GitHub Free does not expose org secrets/variables to private repos; private repos need repo-level copies until they go public.
- Stubs pass exactly `LAB_AUTOMATION_PRIVATE_KEY` by name; `secrets: inherit` is banned (would forward every caller secret to the hub).
- Repo variable `AUTO_PR_SKIP_BRANCHES`: space-separated shell globs for branches whose owning automation opens PRs itself, for example `export-data-*`; matching branches skip `auto-pr` before the existing-PR lookup.
- Repo variable `AUTO_MERGE_DISMISS_REVIEWERS`: JSON array of bot logins (for example `["devin-ai-integration[bot]"]`) whose stale `CHANGES_REQUESTED` reviews `auto-merge-on-approve` may dismiss. A review is stale only when the same bot submitted a newer review that is not `CHANGES_REQUESTED`; a bot's latest blocking review is never dismissed. Leave unset or `[]` to disable.

## The chain (in order)

- `auto-pr` stub (push to feature branch): reusable `auto-pr` opens a PR via the app; skips renovate, dependabot, factory branches plus branches matching `AUTO_PR_SKIP_BRANCHES`; checks for an existing open PR before minting the app token, treats a missing branch as benign, then skips branches with no commits ahead through URL-encoded compare refs.
- `ci` stub: the composite action detects Node and Python ecosystems recursively, installs locked dependencies, and runs declared build/test scripts (the default npm placeholder test script is skipped); repos with no recognized ecosystem fail closed unless they carry an empty `.github/ci-allow-no-ecosystem` sentinel; a `[project]` pyproject without `uv.lock` fails unless the package dir carries an empty `.github/ci-allow-unlocked-pyproject` sentinel, which falls back to installing `requirements*.txt` only; a `package.json` without a lockfile fails until one is committed. Dependency lifecycle scripts are always skipped at install; requirements files install wheel-only. Node version follows `.nvmrc`/`.node-version`, else the root `engines.node` range resolved by `setup-node`.
- `auto-merge-on-approve` stub (`pull_request_review` submitted, `check_run` or `workflow_run` completed): the reusable file's resolve job runs for same-repo PRs when `TRUSTED_APPROVERS` is set or `REQUIRED_APPROVING_REVIEW_COUNT` is `0`; approval mode validates the JSON array, exact-matches the reviewer, resolves the latest trusted approval on check completion, refuses a missing or stale review commit, and requires `reviewDecision: APPROVED`; zero-approval mode uses the current head as the expected merge SHA. Both modes hold on `CHANGES_REQUESTED`. Both modes wait for a mergeable state, then a per-PR merge job revalidates the head and runs a synchronous merge with `gh pr merge --match-head-commit <sha>` plus `--delete-branch`, except when the head branch is long-lived (`$DEFAULT_BRANCH`, `main`, `master`, `develop`, `dev`, `stage`, `staging`, `production`, `gh-pages`, `release/*`), which the merge keeps; it never queues native auto-merge. Merge method is always `--merge`, preserving every commit; squash merges are not used. Both jobs classify dependency PRs through the hub's `classify-dep-pr.sh`; major updates and updates not provably non-major (single-version or version-less titles without minor/patch metadata) hold for a human merge.
- `conflict-watch` stub (push to default branch, same-repo PR lifecycle events, daily cron, manual): labels and comments on open PRs that conflict with the default branch via `GITHUB_TOKEN`; removes the `merge-conflict` label once mergeable again; retries once when `mergeable` reports UNKNOWN.
- Reusable `uses:` jobs report checks as `<caller> / <called>` (`watch / watch`, `open-pr / open-pr`); that is cosmetic and acceptable for non-required checks.

## Releases

- Two moving tags: `v1-canary` moves on every hub merge to `main`; `v1` promotes only after the canary bake (one green end-to-end cycle per canary repo or 7 days clean).
- The canary cohort is `.github/canary-repos.txt` in the hub; members must pin `@v1-canary`, everyone else `@v1` - the seeder audits wrong pins as DRIFT.
- Rollback: repoint `v1` to the previous sha; no per-repo PRs needed.

## Seeder (control plane)

- `.github/workflows/stub-seeder.yml` in the hub; `workflow_dispatch` (`apply` unchecked audits only; `repo` input scopes to one repo) plus a weekly schedule that applies.
- Per repo: installs missing stubs, upgrades stubs only when the `stub-schema` marker bumps (same-schema content drift is reported, never rewritten), replaces legacy full-copy workflows, deletes `fleet-sync.yml` and `.github/scripts/classify-dep-pr.sh`, provisions CODEOWNERS (`/.github/*allow-*` rule) and `ci-allow-*` sentinels, audits org-shadowing repo vars/secrets, and opens the rollout PR through the app.
- Fetched files that start with the git-crypt magic skip content vets with an explicit NOTE; ciphertext never reaches jq/grep parses.
- `.github/fleet-exclude.txt` in the hub lists repos out of scope; the hub skips itself.
- git-crypt repos must keep `.github/**` and any file the automation reads on the encryption allowlist; runners can never decrypt.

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

## Rollout to a new repo (in order)

- Preferred: repos generated from `project-blueprint`/`lab-blueprint` already ship the stubs; existing repos get them by running `stub-seeder` in the hub with `apply` checked (or `repo=<name>` to scope).
- Manual fallback: copy the four files from `stubs/` in the hub repo into `.github/workflows/`; stubs pin `@v1`.
- Repos with no recognized manifest need an empty `.github/ci-allow-no-ecosystem` file or the gate fails closed; a pyproject package without `uv.lock` needs `.github/ci-allow-unlocked-pyproject` in that package's `.github/` dir.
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
