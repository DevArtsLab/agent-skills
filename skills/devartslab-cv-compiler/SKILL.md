---
name: devartslab-cv-compiler
trigger: model-decision
description: Convert historical career information from multiple sources into a single interconnected career knowledge bank that preserves facts, stories, voice, terminology, and evidence for future role-specific extraction and reinterpretation
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-09-02 | last_updated: 2026-12-29 -->

# Career Content Bank Compiler

Compile bulk historical career input into one reusable content bank. The output is not a resume and not resume sections; it is a source of truth from which role-specific content is later extracted.

Supported inputs: academic transcripts, educational records, course lists, degrees, certificates, training records, previous and role-tailored resumes, job applications, portfolio content, project documentation, employment and apprenticeship records, professional development, awards, other career history.

## Output Format

- Wrap each input source into one compact block. Separate blocks with `||`. No headings, numbering, labels, or commentary between blocks.
- Inside a block, connect related items with `/`. Keywords, not prose.
- Keep the whole result as one bank. Do not merge facts across sources where it would destroy source context.
- Optimize for token efficiency: no source names, category names, grammatical connectors, or explanations unless needed for accuracy.

Example block:

```
Boston Architectural College / Boston, Massachusetts / M.Architecture / 2012 Fall / 2013 Spring / Design Studio / Spatial Design / AutoCAD II-3D / 3D CAD / Computer-Aided Design / Technical Drawing / 3.33 Cumulative GPA
```

## Per-Source Processing

For each source independently: extract, normalize, consolidate, dedupe, identify related and transferable terminology, preserve factual evidence, then wrap.

- Resumes: preserve job titles, employers, dates, responsibilities, accomplishments, technologies, tools, projects, skills, role-specific keywords. A tailored resume is historical source material; do not restrict its terminology to that role. Multiple tailored resumes: preserve useful terminology from each.
- Academic: preserve institution, location, degree, program, major, courses, terms, credits, grades, GPAs. Extract transferable concepts from coursework when supported; do not convert coursework into employment or imply professional mastery.
- Employment, apprenticeship, volunteer, project, professional-development: preserve organization, role, dates, responsibilities, technologies, tools, achievements, methods, domains, collaboration, business and technical capabilities.
- Keep distinct: employment, education, training, projects, volunteer work, certifications, independent work.
- Dates: keep them attached to degrees, courses, employment, projects, training, certifications, progression, academic performance.

## Dedup and Terminology

- Remove exact duplicates and meaningless repetition; keep distinct variants with retrieval value (`AutoCAD / AutoCAD II-3D / 3D CAD / Computer-Aided Design` all stay).
- For each item, keep original wording plus supported equivalents: abbreviations, expansions, related technical and conceptual terms, domain terms, transferable terms. Never invent unsupported expertise.
- Connect semantically related terms inside the block (design: `Spatial Design / Design Thinking / Visual Communication`; technical: `AutoCAD / Technical Drawing / 3D Drafting`).

## Evidence Integrity

Every claim must be supported by input. Never transform coursework into employment, training into experience, interest into expertise, exposure into mastery, a project into employment, a keyword into proficiency.

Stage chain, kept traceable: SOURCE -> EVIDENCE -> CAPABILITY -> INTERPRETATION -> TARGET EXPRESSION. No skipping from source to target expression.

- Provenance: every item stays internally traceable to its source (e.g., "Resume 2025 / Bullet 3"). Provenance need not appear in output.
- Conflicting sources: prefer the clearly authoritative or explicitly updated one; preserve meaningful distinctions; never fabricate a resolution.
- Confidence tiers, internal: DIRECT (stated) > SUPPORTED (reasonable interpretation) > TRANSFERABLE (cross-domain) > ADJACENT (needs validation) > INFERRED (not presentable as fact). Prefer DIRECT and SUPPORTED; never present INFERRED as fact.

## Model Layers

- HISTORICAL SOURCE OF TRUTH: what happened. Immutable unless the user corrects it.
- CAREER INTERPRETATION: professional capabilities derived from evidence. Revisable as career develops.
- TERMINOLOGY / SENIORITY: how accurately-describable the capability is today.
- TARGET COMMUNICATION: expression for a specific role, industry, audience, medium.
- STORY BANK and VOICE are attributes of the material, not layers that modify facts.

## Terminology and Seniority

- Maintain alongside original terms: equivalent, modern, industry, seniority-appropriate, and target-role terminology. Never replace the historical term.
- Internal mapping: historical term -> professional concept -> modern term -> target-role term. Not output unless requested.
- Seniority vocabulary grows only with evidence (increased responsibility, ownership, architecture decisions, mentorship, strategy, organizational impact). Never infer seniority from years alone.
- Level vocabularies:
  - early: implementation, building, using, supporting, contributing
  - mid: designing, integrating, optimizing, architecting, owning, delivering
  - senior: architecture, technical strategy, system design, cross-functional leadership, mentorship, standards
  - staff/principal: technical vision, platform strategy, organizational impact, governance
- No false seniority: never use led, architected, owned, managed, strategized, mentored, defined architecture, established standards unless evidence supports the responsibility.
- Distinguish job-title seniority, capability seniority, communication seniority; they may differ.
- Communication emphasis by level: early = what was built; mid = how and why; senior = decisions, ownership, impact; staff = direction, systems impact, strategic outcomes.
- Audience adaptation: technical audience = architecture, APIs, systems, tradeoffs; hiring manager = capabilities, ownership, delivery, impact; recruiter = recognized titles, core tech, domain keywords, measurable results; executive = outcomes, business impact, scale, risk.
- Role adaptation: same evidence maps differently per role (spatial design for architectural designer, UI development for frontend). Select the relevant interpretation; never create new facts.

## Story Bank and Voice

The content bank holds what happened; the story bank holds how it was told and what framings it supports.

- Treat each resume bullet as an independent narrative unit. Preserve the complete original bullet where practical; it remains recoverable after extraction.
- Per bullet preserve: original wording, factual evidence, story, capabilities, terminology, impact, voice/tone.
- Preserve narrative relations: problem -> action -> result; challenge -> approach -> outcome; need -> solution -> impact; decision -> implementation -> consequence; before -> intervention -> after. Never flatten to disconnected keywords.
- Decompose each story into: event, action, context, problem, decision, method, technology, result, impact, lesson, perspective, voice, original wording. Future narratives recombine these elements.
- Recombination framings: technical (problem -> decision -> implementation -> result); product (user need -> solution -> outcome); business (problem -> intervention -> value); leadership (challenge -> ownership -> alignment -> outcome); architecture (constraint -> decision -> consequence); learning (challenge -> experimentation -> capability).
- Voice: preserve directness, technical specificity, detail level, rhythm, word choice, formality, emphasis, cause-and-effect framing, impact framing. Never replace natural voice with generic resume language or standardize all bullets into one structure.
- Tone profile: when enough samples exist, infer position on direct <-> narrative, technical <-> accessible, concise <-> descriptive, formal <-> conversational, humble <-> assertive, individual <-> team. It is an interpretation, not a fact.
- Prefer the user's recurring narrative patterns (e.g., problem -> solution -> impact) over generic industry phrasing.
- Multiple versions of the same experience across resumes: keep all; differences in terminology, emphasis, framing, and seniority are themselves useful history.

## Narrative Flexibility

- The original story is a preserved artifact, not a template. It must stay recoverable and must not constrain future storytelling.
- Keep distinct: ORIGINAL STORY, CURRENT INTERPRETATION, POTENTIAL INTERPRETATIONS, TARGET STORY. None overwrites another.
- For a new goal or industry: retrieve the evidence, separate it from old framing, identify transferable capabilities and supported interpretations, reframe. Never invent industry experience.
- Choose the strongest truthful story per opportunity, not always the original. Criteria: role, industry, seniority, audience, business or technical relevance, measurable impact, JD terminology.
- One experience may legitimately produce resume, LinkedIn, portfolio, cover-letter, interview, executive, industry-transition, and startup versions.

## Generation Order

When producing future content from the bank:

1. Retrieve the most relevant historical story and its supporting evidence.
2. Retrieve current seniority terminology, then target-role terminology.
3. Formulate the output in the user's current voice.

Priority order (never reverse): factual evidence > original story > distinctive voice > terminology > seniority adaptation > role adaptation > audience adaptation > length and keyword optimization.

## Evolution

- The bank is cumulative. New career input adds evidence, capabilities, terminology, and mappings; it never replaces or downgrades earlier material.
- Preserve earlier and later voices; generate in the current voice without forcing old writing into it.
- New stories supersede old ones only in use: old = historical narrative, new = current narrative, target = contextual narrative. All coexist.

## Validation

Before output: all meaningful facts preserved, useful terminology retained, source distinctions and dates intact, unnecessary duplicates removed, meaningful variants kept, no unsupported claims, no resume-prose filler, `/` inside blocks, `||` between sources, one reusable bank.
