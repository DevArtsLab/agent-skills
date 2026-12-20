---
name: devartslab-shadcn-fleet
description: Enforce the DevArts Lab shadcn design system across frontend repos. Use when auditing repos for design-system compliance, migrating a repo off base-nova/Base UI to the radix preset, checking theme token drift, or questions about the lab's frontend governance (registry, tokens, ThemeProvider, components.json).
---

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-10-07 | last_updated: 2026-12-19 -->

# shadcn fleet policy

Audit script: `shadcn-fleet.sh` in this skill dir. Source of truth repo: `devartslab-admin` (components/ui corpus, token blocks, ThemeProvider). Distribution: `@devartslab` shadcn registry served from `devartslab-admin/public/r/`; scaffolded via `project-blueprint` `web/` variant.

## Enforced

- Component and class source: the official shadcn registry. `@devartslab` registry items only where shadcn ships no equivalent (theme provider, nova theme); custom-invented components or palette classes are drift.
- `components.json` style is `radix-*`; the suffix names the lab theme (`radix-<name>` -> `@devartslab/<name>-theme`). Existing `base-*` styles will be changed to `radix-*` styles. Multiple lab themes may exist; a repo declares one, never mixes.
- No `@base-ui/react` dependency anywhere in the repo.
- CSS entry contains the lab token blocks (`:root` + `.dark` + `@custom-variant dark`). Drift = tokens differ from the source-of-truth blocks.
- ThemeProvider exists (e.g. `lib/theme.tsx`), is mounted at the app root, and persists under the shared `dal-theme-mode` key.
- `components.json` declares the `@devartslab` namespaced registry.
- `lib/utils.ts` exports `cn`; components consume tokens, never hard-coded palette classes (`bg-mauve-*`, `text-violet-*`, etc.).

## Commands

```bash
shadcn-fleet.sh                 # audit all sibling repos of the lab root
shadcn-fleet.sh REPO [REPO...]  # audit specific repos
```

Lab root resolves via `.workspace.json` upward from cwd; `LAB_ROOT` env overrides.

Exit 1 on any violation; prints a per-repo report.

## Fix path

1. Re-init the corpus: `pnpm dlx shadcn@latest init -b radix -p nova -f -y --reinstall`
2. Install lab theme: `pnpm dlx shadcn add @devartslab/<name>-theme @devartslab/theme-provider`
3. Migrate app code: `render={<X/>}` -> `asChild` + child, Select `items=` -> explicit `SelectItem` children, Accordion `multiple` -> `type="multiple"`, Checkbox `indeterminate` -> `checked="indeterminate"`, `nativeButton` -> remove.
4. `pnpm remove @base-ui/react`

## Rules

- The admin repo is the source of truth for tokens and component recipes; never
  "fix" admin to match a consumer.
- Registry items are the distribution mechanism; do not hand-copy token blocks
  between repos.
- New repos must come from project-blueprint with `has_web`, not hand-scaffolded.
