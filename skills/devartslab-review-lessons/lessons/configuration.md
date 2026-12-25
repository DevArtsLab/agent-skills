# Configuration

- Derive dependent endpoint URLs from overridden host and port values unless the operator explicitly sets the endpoint. (session-voice#13)
- Expand `~` in environment-supplied paths with non-raising expansion before use. (session-voice#13)
- Keep optional integration path resolution non-raising at import time. (session-voice#13)
- Write environment examples that leave defaults unset or use absolute paths instead of literal tilde values. (session-voice#13)
- Treat explicitly named environment variables as authoritative and fail closed when set incorrectly; probe wildcard-discovered variables only as candidates and ignore those missing the required marker. (agent-skills#6)
- Resolve workspace roots by explicit override first, then the nearest workspace marker found from the current directory; never let an unrelated `*_HOME` variable select the target of a destructive operation. (agent-skills#6)
- Discover the active workspace from the invoking current directory, not the installed script's own location; keep an explicit root override usable without workspace discovery. (agent-skills#6)
- Require shared configuration such as an organization only in the subcommands that consume it; subcommands operating on the current checkout must run without it. (agent-skills#6)
- Prune lockfile entries for renamed or removed upstream packages; a stale entry keeps a deleted item treated as installed. (devartslab#9)
- Document the precedence order when a new source joins a configuration resolution chain (flag, env var, shared file, persisted state); undocumented priority surprises operators and triggers review escalation. (devartslab#16)
- Fail fast at startup on invalid numeric environment configuration, naming the offending value; coercing a bad value to a default or zero silently changes behavior. (tool-review-watch#10)
- When one policy is enforced in two places (e.g. a branch ruleset's required-review count and a workflow gate variable), document them as a single policy and change both together; drifted copies let one gate approve what the other blocks. (agent-skills#22)
