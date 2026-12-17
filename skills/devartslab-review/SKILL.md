---
name: devartslab-review
description: Thin pre-push gate. Run before every git push, pull request, or commit to a shared repo, and whenever the user asks to review changes, check secrets, or mentions Dependabot, leaked secrets, or security bots. Deep review is delegated to provider tools (Devin Cloud review/security on PRs, the Cloudflare security-audit skill for full audits).
allowed-tools:
  - read
  - grep
  - glob
  - exec
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-10-16 | last_updated: 2026-12-08 -->

# DevArts Lab pre-push gate

- Thin local gate before `git push` or PR creation (`/review` maps here).
- Runs only fast deterministic checks.
- Deep review is delegated to provider tools: Devin Cloud review and security tools run on every PR; the Cloudflare `security-audit` skill (via `devartslab-security-audit`) owns full-repo audits.
- Do not reimplement their analysis locally.

## 1. Scope

- `git status` plus `git diff` against the push target (`git log origin/HEAD..HEAD -p` when commits exist).
- Include untracked files that will be committed.

## 2. Secret scan (hard gate)

Scan the staged diff and unpushed history for credential patterns:

- Cloud/SCM tokens: `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`,
  `glpat-`, `AKIA[0-9A-Z]{16}`, `xox[baprs]-`
- Provider keys: `sk_live_`, `rk_live_`, `sk_test_`, `rk_test_`, `sk-ant-`,
  `sk-proj-`, `AIza[0-9A-Za-z_-]{35}`, `-----BEGIN [A-Z ]*PRIVATE KEY-----`
- Generic: `password|secret|token|api[_-]?key` assigned to a quoted literal (exclude placeholders like `"..."`, `"<...>"`, `"YOUR_..."`, env lookups)

- A live secret anywhere is a **blocker**: do not push.
- Remove it from files and history, rotate the credential, and tell the user.
- If a secret was already pushed to a remote, treat it as compromised and rotate it.

## 3. File gate

- Flag files that must not be committed: `.env*`, `*.pem`, `*.key`, credentials, logs with tokens, OS-generated files (`.DS_Store`, `Thumbs.db`, `desktop.ini`), local caches, large or generated blobs without clear provenance, dated report/log files.

## 3a. Identifier scan (public-remote gate)

When the repo has or may get a public remote, scan the diff for lab identifiers that must not ship:

- Org/lab/company/partner names and service namespaces (e.g. the Keychain `<org>-<scope>` service prefix rendered literally)
- Internal hostnames and URLs (`*.devartslab.*`, `*.internal`, `*.local` hosts, tunnel endpoints)
- Absolute local paths: `/Users/`, `$HOME/projects/...` written literally
- Webhook/integration IDs, vault paths, PII-adjacent locations
- Threat models, endpoint inventories, attack-relevant detail (belongs in the private research vault; a public repo carries at most a controls summary)

- Placeholder forms (`<org>`, `<scope>`, `keychain://` refs, "the lab", "private records") are the compliant substitutes.
- Any hit is a blocker on public remotes, warn on private ones.

## 4. Dependency alerts

When a manifest or lockfile changed:

- `pnpm audit` (or the repo's package manager equivalent); `pip-audit`, `cargo audit` as applicable.
- Open Dependabot alerts before pushing to GitHub:
  `gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[] | select(.state=="open")'`
- Prefer minimal fixes on the current major version; never force a breaking upgrade without asking.

## 5. Verdict

- **Block** on: live secrets, known-compromised creds, or the user's explicit hold.
  - Report exactly what and where.
- **Warn, then proceed**: fixable vulns with an available patch (offer the fix), dependency alerts, hygiene gaps.
- Summarize in a short table: severity, file:line, issue, fix.
- After PR creation, note that Devin Cloud review/security findings land on the PR; do not duplicate their analysis here.
