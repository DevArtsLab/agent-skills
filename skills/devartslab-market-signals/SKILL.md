---
name: devartslab-market-signals
description: Align DevArts Lab positioning, roadmaps, resumes, pitches, and issue impact framing with verified market signals (hiring metrics, exec AI-ROI pain, growth keywords). Use when tailoring a resume or ledger bullets, writing JD-matched material, planning or prioritizing roadmap items, drafting positioning/pitch/partner material, or deciding what to build next.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-10-28 | last_updated: 2026-10-28 -->

# Market Signals

- Source of truth: `foundation/reference/market-signals.md` (contract, dated pointers) + `research/foundation/market-signals.md` (verified corpus).
- Living driver: Linear **DEV-125**.
- Mirror: Linear doc "Contribution Ledger: Conventions + Stats" -> Market signal lens section.

## Use this when

- Tailoring a resume, CV bullets, or Linear `## Impact` lines for a JD
- Drafting product positioning, pitch, partner, or business material
- Prioritizing or framing roadmap items
- Deciding whether a build compounds an in-demand signal or a decaying one

## Core rules

1. Read `foundation/reference/market-signals.md` (contract) and `research/foundation/market-signals.md` (corpus) first; treat facts older than 2 quarters as stale and flag for a DEV-125 rescan rather than quoting them.
2. Frame numbers in DORA/SPACE/Core 4 vocabulary first (deploy frequency, lead time, CFR, MTTR, time saved, cost basis), proprietary terms second.
3. Position the platform as SDLC-wide orchestration, never codegen-only.
4. Tag work with watchlist vocabulary on the way in (agentic AI, MCP, RAG, evals, guardrails, platform engineering, edge/serverless, FinOps).
5. Every impact claim needs a click-verifiable evidence link.

## Refresh

- Cadence: monthly while applications or partnerships are active, quarterly otherwise; DEV-125 drives each refresh.
- Scheduled monthly via Devin Cloud automation "Market signal scan (DEV-125)"; local launchd `com.devartslab.market-scan` is the fallback (devin CLI lacks entitlement).
- To run a scan pass: open DEV-125, follow its refinement protocol (3-6 web queries -> update findings in place -> mark decayed claims -> log decision
-> sync deltas to the corpus file and the Linear doc section).
