# agent-skills

**DevArts Lab's agent skill library. One repo, every agent, always current.**

Agent skills for AI coding assistants (Claude, Cursor, Copilot, Devin,
Windsurf, and any tool that reads `SKILL.md`). Source of truth for the
DevArts Lab skill set - local skill dirs are installed copies, not working
copies.

## Install

Run from the **workspace root** - the repo that contains your projects
(`~/projects/<lab>/`), never inside `agent-skills` itself. Installing from
this directory self-installs the library into `.agents/skills/` here.

```bash
cd ~/projects/<lab>
npx skills add DevArtsLab/agent-skills -a universal -y
```

`-a universal` installs for every agent tool (Claude, Cursor, Copilot,
Devin, Windsurf). Installs into `.agents/skills/`; the workspace
`skills-lock.json` records provenance and content hashes.

## Edit loop

1. Edit skills **in this repo** (`skills/<name>/`), never `.agents/skills/`
   (installed copies are overwritten on reinstall).
2. Commit + push.
3. `npx skills add DevArtsLab/agent-skills -a universal -y` from the
   workspace root refreshes the installed copies.
   Install from `DevArtsLab/agent-skills`, not a local path: local installs
   write `sourceType: "local"` entries into `skills-lock.json` with no commit
   pin, so provenance and drift tracking break. Reinstall local-path entries
   from GitHub.

## Conventions

Each `SKILL.md` carries a metadata comment below the frontmatter:

    <!-- author: Amir Olyaei | DevArts Lab | created: YYYY-MM-DD | last updated: YYYY-MM-DD -->

`created`: earliest commit of the artifact's content, counting ancestor docs
(prior workflow files, renamed skills). Set once, never changes.
`last updated`: latest substantive edit; bump on every content change.
New skills must include the line at scaffold time.

Skills are project-agnostic. Never reference repos, projects, tools, or
storage locations in a skill; each project declares the skills it uses in its
own config (AGENTS.md, `.agents/`). Skill content covers only
the skill's own methodology.

## Skills

| Skill                                     | What it does                                                                                                |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `devartslab-arch-diagram`                 | Animated architecture SVGs via Python generator, Inkscape round-trip editing, and a local command panel     |
| `devartslab-browser-ctl`                  | Drive local Chrome over the DevTools protocol for browser tasks in the user's real session                  |
| `devartslab-check-references`             | Check cross-references and semantic consistency between roadmap documents                                   |
| `devartslab-contact-vetting`              | Log, triage, and vet inbound professional inquiries against supply chain and governance criteria            |
| `devartslab-cv-compiler`                  | Convert historical career information into a single interconnected career content bank                      |
| `devartslab-devin-cloud-to-local-handoff` | Recover Devin Cloud session context and continue locally after suspension or quota interruption             |
| `devartslab-distribution-checklist`       | Evaluate a finished tool/app for distribution formats and open-source readiness                             |
| `devartslab-docs`                         | Authoring standard for repository documentation (README, AGENTS.md, docs/, changelogs)                      |
| `devartslab-figma-figjam-sync`            | Sync a source diagram in the IDE to an editable FigJam board via the Figma MCP                              |
| `devartslab-forensic-report`              | Verify claims against primary sources and emit a telegraphic verdict with evidence refs                     |
| `devartslab-github-fleet`                 | Enforce GitHub repo hygiene across the org (default-branch protection rulesets)                             |
| `devartslab-linear`                       | Work with Linear via the linear-mcp-server MCP tools                                                        |
| `devartslab-linear-research-refine`       | Run one bounded refinement pass on a living Linear research ticket                                          |
| `devartslab-market-signals`               | Align positioning, roadmaps, resumes, and pitches with verified market signals                              |
| `devartslab-n8n-build`                    | Build n8n workflows for a target org and environment                                                        |
| `devartslab-org-context`                  | Resolve and display the active organization and consultant context                                          |
| `devartslab-org-new`                      | Onboard a new partner organization (scaffold org tree, validate, first build)                               |
| `devartslab-pnpm-fleet`                   | Enforce DevArts Lab pnpm fleet policy across repos via tool-pnpm-fleet                                      |
| `devartslab-pr-automation`                | PR automation chain: push opens a PR via the lab app, CI runs, trusted approval auto-merges                 |
| `devartslab-project-new`                  | Scaffold a new project from the project-blueprint copier template and wire it into the workspace store      |
| `devartslab-publish-gate`                 | Compliance gate for repo content on any remote: encryption coverage, licensing, secret/PII rules            |
| `devartslab-python-blueprint`             | Lab standard for Python projects (uv-managed pyproject, ruff, pytest, Makefile)                             |
| `devartslab-readme-badges`                | Catalog of README badges for GitHub repositories                                                            |
| `devartslab-repo-encrypt`                 | Set up git-crypt encryption so file contents are ciphertext on GitHub                                       |
| `devartslab-repo-hygiene`                 | Fleet-wide read-only audit of lab repo conventions (runtime dirs, skill provenance, lockfiles, secrets)     |
| `devartslab-review`                       | Pre-push review policy covering the automated review-fix gate, manual fallback, leaks, and dependencies     |
| `devartslab-review-lessons`               | Lab-wide lessons harvested from PR reviews, filed per domain and loaded before writing matching code        |
| `devartslab-salesforce-deploy`            | Deploy Salesforce metadata to a target org with certificate restoration                                     |
| `devartslab-security-audit`               | Full-repo security audit via the Cloudflare security-audit skill; periodic and pre-release, not a push gate |
| `devartslab-scrapy-resources`             | Building, refactoring, or debugging Scrapy spiders for city-scrapers projects                               |
| `devartslab-shadcn-fleet`                 | Enforce the lab shadcn design system across frontend repos                                                  |
| `devartslab-showcase`                     | Self-contained HTML pages from a project's README: visual showcase one-pager or full doc page               |
| `devartslab-session-closeout`             | End-of-session checklist: drift scan, pushed-vs-committed honesty, Linear evidence                          |
| `devartslab-sync-all`                     | Master sync - run all document update chains in order                                                       |
| `devartslab-sync-external`                | Push validated docs to external systems (Figma, etc.)                                                       |
| `devartslab-sync-internal`                | Update repo documentation without external pushes                                                           |
| `devartslab-sync-templates`               | Render org-specific docs from templates                                                                     |
| `devartslab-update-activity-log`          | Update NGO activity log with new project activities                                                         |
| `devartslab-update-demo-guide`            | Update demo guide with accurate access links and deployment status                                          |
| `devartslab-update-index`                 | Regenerate INDEX.md after adding/removing/changing repo content                                             |
| `devartslab-update-memory`                | Update MEMORY.md with distilled facts from source documents                                                 |

## Layout

```text
skills/
  <skill-name>/
    SKILL.md          # frontmatter (name, description) + instructions
    references/       # optional companion docs loaded on demand
    scripts/          # optional helper scripts
```

The folder name must match the `name:` field in `SKILL.md` frontmatter -
mismatched names do not load.

## License

MIT - see [LICENSE](LICENSE).
