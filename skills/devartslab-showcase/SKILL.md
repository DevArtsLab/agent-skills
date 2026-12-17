---
name: devartslab-showcase
description: "Generate self-contained HTML pages from any project's README: a one-page visual showcase (hero, feature cards, screenshot bento, diagram grid, lightbox zoom) or a full doc page (sticky TOC, anchor links, captioned figures) via --mode doc. Same engine, same light/dark tokens. Use when a repo needs a presentation/demo page, a docs landing, or a readable README render without writing bespoke HTML."
---

# Showcase page generator

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-11 | last_updated: 2026-12-14 -->

- Deterministic build, zero hand-edited HTML.
- `scripts/build_showcase.py` parses a README and emits one self-contained HTML file; local raster images inline as base64, SVGs inline live (SMIL animations + `prefers-color-scheme` theming preserved, unsafe elements stripped).
- No JS deps; remote `http(s)` image URLs pass through as references.

## Run

```sh
python3 <skill>/scripts/build_showcase.py <repo_root> [flags]
```

## README contract (parsed automatically)

- `# title` -> page title; first paragraph after it -> tagline; leading `- bullets` before the first `##` -> feature cards.
- `**Caption**` + `<img src="...">` pairs under `--shots-section` (default `Screenshots`) -> screenshot cards.
- Same pairs under `--diagrams-section` (default `Architecture`) pointing at `.svg` -> inlined live diagrams.
- Missing section or no pairs -> that block is omitted; page still builds.

## Modes

- `showcase` (default): the visual one-pager described below.
- `doc`: the whole README as a reading page - slim header (eyebrow/title/sub/chips), sticky h2/h3 sidebar TOC, hover anchor links, `**Caption**` blocks become `<figure>` elements, same asset inlining.
  - Requires `pandoc` on PATH; exits with an install hint when absent.
  - Default `--out` becomes `docs/readme.html`.
- Doc mode ignores feature/shot/diagram flags (that content is already in the body); it still uses `--eyebrow`, `--sub`, `--chips`, `--footer`, `--headline` for the header and `<title>`.

## Flags

| Flag                                 | Default                                               | Effect                                      |
| ------------------------------------ | ----------------------------------------------------- | ------------------------------------------- |
| `--mode`                             | `showcase`                                            | `showcase` \| `doc`                         |
| `--readme`                           | `README.md`                                           | Source markdown                             |
| `--out`                              | `docs/showcase.html` (`docs/readme.html` in doc mode) | Output path                                 |
| `--eyebrow`                          | hidden                                                | Small uppercase line above h1               |
| `--headline`                         | README `# title`                                      | h1; embed real newline for `<br>`           |
| `--sub`                              | tagline                                               | Hero subline                                |
| `--chips`                            | hidden                                                | Comma-separated tech chips                  |
| `--shots-section`                    | `Screenshots`                                         | README section scanned for screenshot pairs |
| `--diagrams-section`                 | `Architecture`                                        | README section scanned for diagram pairs    |
| `--shots-label` / `--diagrams-label` | section name                                          | Section eyebrow text                        |
| `--shots-title` / `--diagrams-title` | hidden                                                | Section h2                                  |
| `--feature-titles`                   | auto (first 3 words of bullet)                        | Comma list, positional per intro bullet     |
| `--footer`                           | project title                                         | Footer line                                 |

## Wire into a project

- Thin wrapper at `scripts/build_showcase.py` resolves the skill script and passes project flags plus any extra CLI args (`sys.argv[1:]`), so `make doc-page` can be `wrapper --mode doc --out <path>`; expose `make showcase`.
- Resolution order: `$SHOWCASE_SKILL` env (direct path to the skill dir), `$AGENT_CONFIG_HOME/skills`, each ancestor dir's `.agents/skills`, `~/.agents/skills`.
- The project repo owns all project-specific values (eyebrow, chips, footer, titles); the skill script owns none.

## Visual rules carried (do not regress)

- Neutral tokens only: muted eyebrows/labels/hover borders, no accent-colored text; `::selection` neutral.
- First screenshot = full-width banner with capped height; remaining shots uniform 16/10 row; portrait images (PNG/JPEG dims, not filename) contain-fit.
- Inlined SVGs: strip `width`/`height` attrs, keep `viewBox`, CSS scales them; never emit `height="auto"`.
- Lightbox clones the node into the overlay - SMIL keeps running; click or Esc closes.
- Escape all README-derived text before inserting into markup.

## Pitfalls

- [ ] Hand-editing the output HTML - rerun the generator; fix in script or README.
- [ ] Image paths in README are repo-relative; generator resolves against `--repo`, not cwd.
- [ ] Deterministic regeneration: running `make diagrams` (or the project's diagram generator) first keeps inlined SVGs current.
- [ ] Doc mode: pandoc emits bare `<img>` lines, not `<p><img></p>` - the figure regex matches caption + element, not caption + paragraph.
- [ ] Doc mode: strip the README's `<h1>` from the fragment - the page header renders the title.
