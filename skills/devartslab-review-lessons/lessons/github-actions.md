# GitHub Actions

- Pin every action ref to a full commit SHA. (tool-review-watch#2)
- gh pr create needs a checkout of the pushed branch, or an explicit title and body. (devartslab#5)
- Match head repository and branch name when checking for an existing PR; same-named fork branches must not satisfy the lookup. (devartslab#5)
- Always pass --base and --limit (or paginate) to gh pr list in workflows; defaults silently filter to 30 results on the wrong base. (tool-github-export#15)
- Gate jobs on config validity before parsing: check a variable is set, validate its JSON type, then check membership; substring contains on a JSON string authorizes unintended actors.
  - Fail closed. (tool-github-export#11)
