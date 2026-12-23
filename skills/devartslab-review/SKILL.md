---
name: devartslab-review
description: Pre-push review policy for the lab. The deterministic scans and deep review run automatically in the review-fix gate (tool-review-watch); this skill covers the gate architecture, manual fallback for ungated repos, leak response, and dependency alerts. Use before every git push or PR, when the user asks to review changes or check secrets, or mentions Dependabot, leaked secrets, or security bots.
allowed-tools:
  - read
  - grep
  - glob
  - exec
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-10-16 | last_updated: 2026-12-22 -->

# DevArts Lab pre-push review policy

## Architecture: where review lives

- Deep review runs locally in the review-fix gate (tool-review-watch): sync default branch, review diff with repo rules and skills, fix findings, re-review until clean, attest.
- The fleet pre-push hook enforces the attestation plus a final deterministic content scan; deploy once into the shared hooks directory with tool-review-watch `scripts/build_hook.py`, never per clone.
- Deterministic scanners (secrets, forbidden files, identifiers) live in exactly one place: `review_watch/pushscan.py` in tool-review-watch; reference or invoke that module.
- Cloud review is manual-only: automatic Devin Cloud review/security is disabled org-wide for cost. `/devin review` on public PRs stays free. Do not expect automatic cloud findings on PRs.
- The Cloudflare `security-audit` skill (via `devartslab-security-audit`) owns full-repo audits; do not reimplement its analysis.

## Manual fallback: repos without the gate

When the hook is not installed in a clone, run the scanner directly before pushing:

```
cd <repo> && uv run --project <tool-review-watch-checkout> python -m review_watch.pushscan
```

- Blockers stop the push; warnings are judgement calls.
- Scan configuration is lab/machine policy and never committed to reviewed repos: central policy lives in `~/.config/review-scan.json`, per-clone overrides in `<clone>/.git/review-scan.json`.
- Lab identifier patterns (org names, internal hostnames, service namespaces) belong in that central config as `block_patterns`; set `public` per clone.

## Judgement tier: what deterministic scans cannot decide

Agent or human judgement on every review; the scanner covers none of these:

- Large or generated blobs without clear provenance; dated report or log files; local caches.
- Logs or artifacts with embedded tokens that do not match known credential shapes.
- Threat models, endpoint inventories, attack-relevant detail: belongs in the private research vault; a public repo carries at most a controls summary.
- Webhook or integration IDs, vault paths, PII-adjacent locations.

## Leak response

- A live secret anywhere is a blocker: do not push.
- Remove it from files and history, rotate the credential, and tell the user.
- A secret already pushed to a remote is compromised: rotate it, then scrub history.

## Dependency alerts

Renovate owns dependency updates fleet-wide. When a manifest or lockfile changed and the user asks for a review:

- `pnpm audit` (or the repo's package manager equivalent); `pip-audit`, `cargo audit` as applicable.
- Open Dependabot alerts: `gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[] | select(.state=="open")'`
- Prefer minimal fixes on the current major version; never force a breaking upgrade without asking.

## Verdict

- Block on: live secrets, known-compromised creds, scanner blockers, or the user's explicit hold. Report exactly what and where.
- Warn, then proceed: fixable vulns with an available patch (offer the fix), dependency alerts, hygiene gaps.
- Summarize in a short table: severity, file:line, issue, fix.
