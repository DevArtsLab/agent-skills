---
name: devartslab-arch-diagram
description: "Animated architecture SVGs via a Python generator, Inkscape round-trip editing, and a local command panel. Use when creating or updating architecture/system diagrams for repo docs, when the user wants visual editing of generated SVGs, when building a local HTML command panel, or when applying a design system (uirules MCP, vendored kit like uiui) to a lab tool page. Encodes the generated-SVG pipeline: generator-is-source-of-truth, orthogonal wires, text-always-contained, self-contained SVG output, geometry lint."
---

# Architecture diagram pipeline

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-09 | last_updated: 2026-12-11 -->

- The generator lives in the consuming repo: `scripts/gen-arch-diagrams.py` emits `docs/diagrams/*.svg` (optional `scripts/diagram-panel.py` for the local panel).
- Copy its shape; do not reinvent.

## The SVG method (output contract)

- Self-contained SVG, no JS, no external refs.
- Required because GitHub/markdown renders SVG via `<img>`, which blocks all external stylesheets, defs, and fonts.

- CSS custom properties on `svg`; light + dark via `prefers-color-scheme`.
- SMIL `<animateMotion>` flow dots on a shared 4.5s loop, staggered `keyTimes`; `prefers-reduced-motion` disables them.
- `<defs>`: shadow filter, arrow marker, module gradient - shared per file.
- Accessibility: `role="img"`, `<title>`, `<desc>` with full prose summary.
- Deterministic output: generator run produces byte-stable files.

## Generator is the only source of truth

- Shared `STYLE` block, palette vars (`--green`, `--amber`, `--blue`, `--red`, `--dot`), `&lt;defs&gt;`, and helpers (`card`, `pill`, `wire`, `dot`, `tag`, `title`, `sub`, `badge`) live in ONE script.
- One function per diagram; `emit()` writes each SVG.
  - `make diagrams` regenerates all.
- Recolor globally = edit the palette vars.
  - Recolor one object = change the `tag(..., color)` arg.
  - Do not edit output SVGs - regeneration overwrites them.
- Palette gotcha: dark-mode accent values reused as text fail contrast; lighten with `color-mix(in oklch, var(--x) N%, white)` instead of inventing hex.

## Visual rules (learned the hard way)

- Wires: orthogonal only (straight or 90° elbows), routed through free space, not through nodes.
  - Drawn over cards with round caps.
- Text containment: never abbreviate to fit.
  - Widen the box, or wrap at word/camel-case boundary (generic rule: title >14 chars splits at first uppercase boundary).
- Padding is real padding: pills/cards sized to content, ~14px+ side room.
- One hierarchy everywhere: `tag` (colored category) → `title` → `sub` → `pill`.
  - Same card radii/shadows across all diagrams.
- Do not float labels above wires in tight gaps - drop the label if the wire is self-evident.

## Geometry lint

- `scripts/lint-diagrams.py <dir|file...>` audits generated SVGs; run after every `make diagrams`.
- Exit 1 on errors.

- Errors: diagonal `<line>` or `<path>` segments outside `<defs>`; rows of same-size cards with unequal gaps; margin asymmetry when a row/column set spans the full content extent; equal inter-column gaps across >=3 tall column clusters.
- Warn: card/module bounding-box margins skewed >15px on either axis.
- Row margin checks apply only to rows spanning the full content width - partial rows (cards beside a wider column) check gaps only.
- Fix findings in the generator, never the SVG; label gaps are not exempt - widen spacing or drop the label.

## Verification loop

- XML validity: `python3 -c "import xml.dom.minidom; xml.dom.minidom.parse(f)"`.
- Visual: `inkscape --export-type=png -o /tmp/svgprev/name.png name.svg`, view the PNG.
  - Batch after every change, not per-diagram.
- Wire audit: regex the generated files for non-horizontal/vertical line segments - catches all diagonals at once, better than eyeballing.
- Lint the generator: `uvx ruff check` + `format` (or repo `.venv/bin/ruff`).

## Inkscape round-trip

- Inkscape is a sketchpad, not an editor of record.

- Install sandboxed: `brew install --cask inkscape --appdir=<sandbox>`; keep the `.app` gitignored inside its own project folder, not the sandbox root.
- Edit visually → save a COPY (Inkscape injects `sodipodi:`/`inkscape:` namespaces and reorders attributes; do not save over a generated file).
- `gen-arch-diagrams.py --import edited.svg` prints `b.append(...)` literals in document order - strips namespaces, applies translate offsets, detects card/tag/pill/wire/title params.
  - Paste into the diagram function, fix `dot()` paths if nodes moved, regenerate.
- Headless uses: `--export-type=png`, `--query-all` (every object id + bbox - good for overflow audits).

## Local command panel pattern

- Browsers cannot run shell.
- Pair a static HTML page with a tiny loopback server.

- Server: `http.server`, bind `127.0.0.1` only, whitelisted command map (no arbitrary exec), POST `{cmd, arg}` → run → `{code, out}`.
- Serve static deps under a dedicated route with extension whitelist + path-traversal guard; strip query strings before route matching (`self.path` includes them).
- Panel JS: escape command output, `disabled` + `aria-busy` on pending, `aria-live` console region, file-picker selects fed by an `/api/files` endpoint.

## Applying a design system to a tool page

- Order matters - do not hand-pick values first.

1. uirules MCP: `list_organizations` → `list_brands` → `get_brand_brief` → `get_rules_index` → `get_rules` per component (Button, Card, Select, Styles, Accessibility) → `get_design_tokens(format="css")`.
2. Embed the served token stylesheet VERBATIM (`:root` + `.dark`). The `verify_rule_compliance` gate rejects trimmed blocks. Use tokens by name everywhere; set `<html class="dark">` for dark-only pages.
3. Vendored kits (e.g. uiui, MIT, single CSS) beat hand-rolled CSS for ops-console pages: app shell + rail + cards + chips + selects are already designed. Vendor `LICENSE` with the assets.
4. Theme overrides go in a small `<style>` block after the vendor link: font stack, accent tokens (cover BOTH `.ui[data-theme="light"]` and `.ui.light`), plus a text-color token for buttons that must flip between themes.
5. Finish with `verify_rule_compliance(files, nodes, departures, stylesheet)` and declare every deliberate departure with a reason.

## Detector triage rules (impeccable)

- Run `impeccable context` once, `craft-floor.md` before edits, `impeccable shot <url>` at 1440 AND 390 after (mobile catches what desktop misses), `impeccable detect` last.
- Real findings: fix.
  - Banned patterns (eyebrow-over-heading, zero-offset glows, mid-word wraps) - restructure, do not soften.
- Static detector flags vendored CSS rules even when a later override fixes them: rename usage off the flagged class rather than fighting cascade order.
- Ignore ladder: `ignore-value` for sanctioned exceptions (user-chosen vendored systems), always with evidence in `--reason`.
  - Advisory findings may stand with a stated reason.
- `.impeccable/` shot artifacts are local-only - gitignore them.

## Pitfalls checklist

- [ ] SVG hand-edited → lost on `make diagrams`.
  - Move wording into the generator.
- [ ] Card widened → re-anchor wires, dots, and connector endpoints to new edges.
- [ ] `git init` at a folder root captures unrelated dirs - init in a dedicated project subfolder.
- [ ] Server route `self.path` includes query string - split on `?` first.
- [ ] `<img>`-served SVG cannot use external CSS/defs - keep files self-contained.
- [ ] Escape all command output before injecting into the console DOM.
