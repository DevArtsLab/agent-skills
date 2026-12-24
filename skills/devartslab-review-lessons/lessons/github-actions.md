# GitHub Actions

- Pin every action ref to a full commit SHA. (tool-review-watch#2)
- gh pr create needs a checkout of the pushed branch, or an explicit title and body. (devartslab#5)
- Match head repository and branch name when checking for an existing PR; same-named fork branches must not satisfy the lookup. (devartslab#5)
- Always pass --base and --limit (or paginate) to gh pr list in workflows; defaults silently filter to 30 results on the wrong base. (tool-github-export#15)
- Install Python dependencies in CI only from a committed lockfile with `uv sync --locked --no-build`; never resolve versions dynamically in CI. (project-blueprint#7)
- Downscope GitHub App installation tokens with explicit `permission-*` inputs when creating them in workflows. (project-blueprint#7)
- Skip branch-deletion push events before reading `github.event.head_commit`; deletion events have no head commit. (project-blueprint#7)
- Gate jobs on config validity before parsing: check a variable is set, validate its JSON type, then check membership; substring contains on a JSON string authorizes unintended actors.
  - Fail closed. (tool-github-export#11)
- Create every label referenced in `dependabot.yml` in the repository; missing labels leave dependency PRs unlabeled and Dependabot reports a config error. (tool-review-watch#4)
- Pass both `app-id` and `private-key` (from secrets) to `actions/create-github-app-token`; a missing private key only fails at job runtime. (devartslab#6)
- Skip PR creation when the pushed branch has no commits ahead of base (already merged or up to date); compare refs before calling createPullRequest, which fails on empty diffs. (devartslab#7)
