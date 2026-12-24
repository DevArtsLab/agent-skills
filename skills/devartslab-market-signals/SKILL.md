---
name: devartslab-market-signals
description: Align lab positioning, roadmaps, resumes, pitches, and issue impact framing with verified market signals (hiring metrics, exec AI-ROI pain, growth keywords). Use when tailoring a resume or ledger bullets, writing JD-matched material, planning or prioritizing roadmap items, drafting positioning/pitch/partner material, or deciding what to build next.
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-10-28 | last_updated: 2026-12-24 -->

# Market Signals

- Source of truth: `foundation/reference/market-signals.md` (contract, dated pointers) + `research/foundation-evidence/market-signals.md` (verified corpus).
- Living driver: the market-signal research ticket named in the lab identity manifest (`refs.market_signals_driver`); resolve with `python3 scripts/identity/resolve.py value refs.market_signals_driver --workspace <ws> --lab-name <slug>`.
- Mirror: Linear doc "Contribution Ledger: Conventions + Stats" -> Market signal lens section.

## Use this when

- Tailoring a resume, CV bullets, or Linear `## Impact` lines for a JD
- Drafting product positioning, pitch, partner, or business material
- Prioritizing or framing roadmap items
- Deciding whether a build compounds an in-demand signal or a decaying one

## Core rules

1. Read `foundation/reference/market-signals.md` (contract) and `research/foundation-evidence/market-signals.md` (corpus) first; treat facts older than 2 quarters as stale and flag for a driver-ticket rescan rather than quoting them.
2. Frame numbers in DORA/SPACE/Core 4 vocabulary first (deploy frequency, lead time, CFR, MTTR, time saved, cost basis), proprietary terms second.
3. Position the platform as SDLC-wide orchestration, never codegen-only.
4. Tag work with watchlist vocabulary on the way in (agentic AI, MCP, RAG, evals, guardrails, platform engineering, edge/serverless, FinOps).
5. Every impact claim needs a click-verifiable evidence link.

## Refresh

- Cadence: monthly while applications or partnerships are active, quarterly otherwise; the driver ticket drives each refresh.
- Scheduled monthly via Devin Cloud automation "Market signal scan (<driver ticket>)"; local launchd `com.<brand.slug>.market-scan` is the fallback (devin CLI lacks entitlement).
- To run a scan pass: open the driver ticket, follow its refinement protocol (3-6 web queries -> update findings in place -> mark decayed claims -> log decision
-> sync deltas to the corpus file and the Linear doc section).
