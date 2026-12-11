---
name: devartslab-publish-gate
description: Compliance gate for repo content on any remote host, public or private. Enforces encryption coverage, third-party licensing, and secret/PII rules before commit and on published repos. Use before pushing, before making a repo public, or when adding reference or third-party material to a repo.
allowed-tools:
  - read
  - grep
  - glob
  - exec
---

<!-- author: Amir Olyaei | DevArts Lab | created: 2026-12-10 | last_updated: 2026-12-10 -->

# Publish gate

Non-compliant content does not get committed. Applies to every repo and
every remote host, public or private: visibility changes exposure, not
legality.

This skill carries lab policy and routing only. Detection runs through
the named tool per check; the agent adjudicates only what tools cannot
decide.

## Policy

1. git-crypt paths contain only ciphertext blobs.
2. Third-party content enters the repo only under a license or permission
   covering redistribution. Compliant forms: link to the source, original
   summary in our own words, brief attributed quotes. Format conversion
   (pdf -> md) and git-crypt encryption do not create permission.
3. No secrets, lab identifiers, or PII per `devartslab-review` rules.
4. Licensed material keeps its terms: attribution, notices, share-alike
   where required.

## Routing

| Check | Tool | Failure class |
| -- | -- | -- |
| Encryption coverage | `git-crypt status` (warning on unencrypted staged/committed blobs) | blob committed before attribute rule took effect |
| Secrets | `devartslab-review` gate; GitHub secret scanning (`gh api repos/{owner}/{repo}/secret-scanning/alerts`); `gitleaks detect` when installed | live credentials |
| License detection | `licensee detect` or `scancode` on vendored deps and license files; upstream license via `gh api repos/{owner}/{repo}/license` | missing or conflicting terms |
| Copyright judgment | agent adjudicates: verbatim extract vs. original summary | unlicensed verbatim redistribution |
| Doc claims vs. state | read the claim, verify the blob or setting it names | false protection claims |
| Deep audit | `devartslab-security-audit` | scheduled or pre-release review |

## Verdict

- Block the commit on any policy violation. For already-committed
  content, removal or remediation is the fix; a later commit does not
  excuse a blocker.
- Report table: file | violated policy | tool that caught it | fix.
- History/tag/branch exposure outlives a new commit; a history scrub or
  ref deletion requires explicit user approval.
