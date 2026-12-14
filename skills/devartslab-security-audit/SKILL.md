---
name: devartslab-security-audit
description: Full-repo security audit via the Cloudflare security-audit skill. Use for scheduled audits, pre-release reviews of high-stakes repos, or when the user asks for a full security audit or pen test. Not a pre-push gate; devartslab-review owns that.
allowed-tools:
  - read
  - grep
  - glob
  - exec
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-08 | last_updated: 2026-12-08 -->

# DevArts Lab security audit

Thin wrapper over the `security-audit` skill (Cloudflare security-audit-skill
plugin). Invoke `security-audit` first and follow its six-phase workflow; this
skill only pins lab conventions.

Requires the plugin installed:

```text
npx skills add cloudflare/security-audit-skill -a universal -y
```

## Division of labor

- `devartslab-review`: every push, PR, shared commit. Diff-scoped gate.
- `devartslab-security-audit`: periodic full-repo audits, pre-release reviews,
  audits on request. Whole-source, multi-agent.

Never wire this as a git hook or pre-push step: it is a budgeted multi-agent
run, not a gate.

## Lab conventions

- Profile: `quick` for re-runs and small repos, `standard` for pre-release,
  `deep` only for public-facing or credential-handling targets.
- Scope: prefer scoped runs (named paths, one subsystem, or diff between two
  refs) over whole-repo passes.
- Budget: set an explicit max agent-invocation budget in `run-metadata.json`
  before reconnaissance; propose one when the user does not.
- Output dir: outside the target repo, default
  `~/security-audit-skill/<repo-name>/run-<N>`. Never write audit artifacts to
  tracked project files.
- Findings: `confirmed` records with severity get Linear issues (Track: Build
  or Ops, Domain: Security); `needs_validation` records go in one Linear
  comment, not separate issues.
- Evidence: record run ID, source ref, profile, and output dir path in the
  Linear issue `## Evidence` block.

## Verification

- `node validate-findings.cjs findings.json` and
  `node validate-coverage-ledger.cjs coverage-ledger.json` from the skill
  directory must pass before reporting.
- Terminal states only: all Phase 6 artifacts written and validators pass, or
  `run_status: "incomplete"` with the exact reason disclosed.
