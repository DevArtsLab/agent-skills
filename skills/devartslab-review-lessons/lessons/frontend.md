# Frontend

- Choose fallback targets from explicit current context before positional ordering; treat sorted display order as display-only. (session-voice#13)
- Keep information required before an action visible or operable by keyboard and touch, especially approve-and-send controls. (session-voice#13)
- Build DOM nodes that carry configured or user-controlled strings through DOM APIs (`createElement`, `textContent`, `replaceChildren`), never `innerHTML` string interpolation; a hand-rolled `esc()` helper only escapes the call sites the author remembered, so configured names and addresses can still become markup. (devarts-mail#34) (session-voice#44)
- Drop vendor-prefixed duplicates of a standard CSS property already declared (`-webkit-appearance` beside `appearance`); engines that still read the prefixed copy can apply a divergent value the standard declaration no longer controls. (career-tracker#27)
- Build click and drop targets on a real `<button type="button">`, never a clickable `div`, and keep secondary actions (remove, close) as sibling controls rather than nested inside it; clickable divs are unreachable by keyboard and nested interactives produce invalid markup. (virtual-screener-ai-drug-discovery#34) (documind#28)
- Associate every `<label>` with its control via `htmlFor`/`id` and render descriptive text in a non-label element; an unassociated label is a WCAG violation and a label element naming nothing misleads assistive tech. (virtual-screener-ai-drug-discovery#34) (tool-github-export#61)
- Give icon-only and placeholder-only form controls an accessible name (`aria-label`); placeholder text disappears on input and is not an accessible name. (devarts-mail#35)
- Style decorative effects with normal cascade specificity, never `!important`; the flag blocks theme and dark-mode overrides and trips CSS lint for every later rule that must beat it. (voice-quote#36)
- List a generic fallback family (`sans-serif`, `monospace`) after icon and specialty fonts in `font-family`; a lone icon-family declaration leaves no fallback when the webfont fails to load. (ai-starter-kits#19)
- Give every nonzero CSS length an explicit unit (`rx: 10px`, not `rx: 10`); unitless numbers are invalid in CSS property values and silently dropped, while SVG attributes accept them as user units (`rx="10"` is valid markup). (city-scrapers-meetings-viewer#34)
