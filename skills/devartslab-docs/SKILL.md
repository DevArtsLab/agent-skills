---
name: devartslab-docs
description: Authoring standard for repository documentation (README, AGENTS.md, docs/, changelogs) across DevArts Lab repos. Use when writing, restructuring, or auditing project docs, adding a README, deciding what belongs in a tracked doc vs an ignored runtime dir, or preparing docs for a public remote.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-08 | last_updated: 2026-12-24 -->

# Repository documentation standard

- Applies to every durable written surface: tracked markdown a repo ships (README, AGENTS.md, docs/, CHANGELOG.md) and Linear content (issue descriptions, comments, documents).
- Lab-wide operating rules live in the workspace AGENTS.md; this skill is the authoring contract.

## Structure

- Write prose as unordered bullets: one sentence per bullet.
- Use sub-bullets for items that enumerate parts of a parent (station lists, flag sets).
- Keep headings, tables, navigation lines, blockquotes, and code blocks in their native forms; do not force bullets into them.
- Command blocks carry no `#` comments; explanation goes in prose around the block.
- Documents state current truth only.
  - Removed or replaced behavior is omitted unless needed for migration, incident analysis, or audit.

## Scope

- A document's title and description bound its content; every section must serve them.
- Session narrative, chat-derived context, and writing-process meta never enter durable docs.
- Positioning brainstorms enter durable docs only as customer-facing market facts, offer boundaries, or qualification criteria; remove internal containment language such as "two customer sets only" or "X is not the business".
- Meta-material about the artifact itself (how to install or distribute the thing the doc describes) lives on the distribution surface (repo README, registry page), not inside the doc.

## Verified state

- Verify facts against the actual system (API, CLI, git state, config files) before writing them to any durable surface.
- Distinguish verified state from decisions, plans, and recommendations; label unapplied or unverified items ("planned", "proposed").
- A chat decision is not implemented reality; do not document it as current until applied and verified.
- Descriptive surfaces edited by hand that do not ship with code (GitHub About, repo descriptions, bios, directory blurbs) get identity-level text only: what it is, where it lives; no architecture, sources, config, or counts.

## Single source

- Each fact lives in exactly one file; other files reference it by path.
- Facts about a tool or project live in that repo's docs: docs ship with the code, so any install or checkout carries them.
  - Skills, agent files, and other repos reference those docs, never restate them.
- Methodology with no home repo lives fully inside its skill; such skills are self-contained.
- Pointer skills carry only the bootstrap: what the tool is, where it comes from, the install step.
  - Everything operational arrives with the install, so a missing repo is never a documentation gap: the tool is unusable without it anyway.
- Never invent structure or phrasing; extend existing conventions instead of re-creating them.
- Version numbers, pins, and requirements are never restated in docs when a manifest already declares them (package.json `engines`, lockfiles, config).
  - Docs explain why a requirement exists and point at the declaration.
- Internal tool files (CLAUDE.md etc.) are pointers (`@AGENTS.md`), not copies.

## Staleness budget

- Architecture docs describe structure and flows, not versions, counts, endpoints, or deployment specifics that drift.
- Per-release deltas go in the repo's CHANGELOG.md (Keep a Changelog style); release notes and migration detail do not accumulate in README or architecture docs.
- Facts that decay by nature (metrics, partner names, dates) carry an explicit date or live outside tracked docs.
- Frozen or variant docs are labeled in their heading (variant name + status) and referenced from the current doc, never silently left stale.

## Runtime vs tracked

- Agent-generated or machine-churned content (run logs, session notes, progress files) writes only to gitignored runtime dirs (e.g. `.factory/`, `notes/`, `data/`).
- Nothing volatile gets committed; if a file needs constant regeneration it is a script output, not a document.

## Public-repo safety

- Write every doc as if the remote is public, even on private repos.
- Never name private repo paths, absolute local paths, internal hostnames, webhook IDs, vault paths, or PII-adjacent locations.
  - Cite private material by description ("private lab records", "the org baseline").
- Substitute generic placeholders for identifying names: orgs, labs, companies, partners, entities, people.
  - Public docs say "the lab", "a partner org", "`<org>`"; real names live in private config only.
- Security analyses, threat models, and endpoint inventories live in the research/ vault or a private repo, not in the public project.
  - A public repo carries at most a controls summary with no live addresses.

## Agent files

- Project root `AGENTS.md` files carry only project-specific maps, verification entrypoints, safety boundaries, and non-obvious commands.
- Lab-wide operating rules are never copied into project agent files.
- Skills resolve by name from `$AGENT_CONFIG_HOME/skills/`; vendored copies only where a project ADR opts in.

## References

- Reference by repository-relative path or upstream URL; never absolute filesystem paths.
- Prefer stable identifiers: branch names, file paths, published URLs.
  - Avoid links and paths that change on renames, rehosts, or per-client installs; where one is unavoidable, it goes in config, not prose.

## Review checklist

- Run over any doc diff before commit:
  - [ ] every section serves the document's title and description; no session narrative, install, or distribution meta inside
  - [ ] every prose sentence carries one bullet; tables and structural elements stay native
  - [ ] no fact restated that a manifest or another file already declares
  - [ ] skills and agent files reference repo docs by path; no tool fact duplicated outside its home repo
  - [ ] no dates, versions, counts, endpoints that will rot
  - [ ] no private paths, hostnames, or internal identifiers
  - [ ] each referenced path exists in this checkout
  - [ ] read the target before editing or creating: duplicate templates, existing scripts, and prior conventions get extended, not re-created
  - [ ] changelog updated if the change is a release delta
