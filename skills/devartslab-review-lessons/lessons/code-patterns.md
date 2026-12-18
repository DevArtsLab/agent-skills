# Code Patterns

- Paginate every GraphQL/list connection with pageInfo cursors; a truncated first page silently drops newer items behind resolved history. (tool-review-watch#1)
- Mark handled only the IDs actually dispatched; a "largest id" dedupe marker marks unsent work as done. (tool-review-watch#1)
- Gate provider- and target-dependent capabilities on the selected pair; omit unsupported automatic features and reject explicit unsupported combinations with a client error. (session-voice#13)
- Apply selective filters before result limits; when normalized matching requires application-side filtering, paginate source rows until enough matches or exhaustion. (session-voice#13)
- Treat exited subprocesses as absent in connection registries; register replacements only after successful initialization and close candidates after failure. (session-voice#13)
- Store a configuration fingerprint beside external resource IDs so later requested-setting changes are detectable; write updated cache metadata only after successful remote reconciliation. (session-voice#13)
- Treat a missing fingerprint or baseline in an existing cache as unknown state; reconcile remote settings or record the baseline without marking requested settings applied. (session-voice#13)
- Separate resource-load failures from post-load configuration failures; preserve recovery references after configuration errors. (session-voice#13)
- Replace quantified whitespace adjacent to literal text in regexes with literal string operations; the ambiguity backtracks super-linearly under scanners like Sonar S8786. (session-voice#17)
