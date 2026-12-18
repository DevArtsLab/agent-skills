---
name: devartslab-review-lessons
description: Lab-wide lessons harvested from PR reviews (Devin, SonarCloud, humans). Load the matching domain file before writing shell, git, or workflow code; append new lessons after any review that reveals a repeatable bug class.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-14 | last_updated: 2026-12-18 -->

# Review Lessons

- Review findings become lab rules here, not in AGENTS.md.
- One file per domain; one rule per line; every rule cites its source PR.

## Domain files

| File                        | Load before                                                                                 |
| --------------------------- | ------------------------------------------------------------------------------------------- |
| `lessons/shell-git.md`      | writing or editing shell scripts and git tooling                                            |
| `lessons/github-actions.md` | writing or editing any `.github/workflows/` file                                            |
| `lessons/agent-context.md`  | writing hooks, prompts, or anything feeding agent context                                   |
| `lessons/code-patterns.md`  | writing data pipelines, dedupe logic, or API/GraphQL consumers                              |
| `lessons/security.md`       | writing local servers, workspace file tools, secret storage, or auth boundaries             |
| `lessons/configuration.md`  | writing environment templates, launcher configuration, path resolution, or service defaults |
| `lessons/frontend.md`       | writing frontend selection state, disclosures, or action controls                           |

## Harvest trigger

- Every merged PR gets a harvest pass: read its review threads, extract generalizable findings, append rules.
- The loop is the harness: new code loads the matching domain file before writing, so merged-PR lessons gate the next PR's quality.

## Adding a lesson

1. A review finding qualifies only when it generalizes beyond the one bug.
2. Write it as a positive, checkable rule.
3. Append a provenance tag: `(repo#PR)`.
4. File it under the matching domain; create a new domain file only when no existing one fits.
