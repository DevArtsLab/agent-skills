# Agent Context

- Label git-derived text that enters prompts (commit subjects, branch names) as untrusted data. (devartslab#5)
- Detect a locked git-crypt file by its ciphertext marker before reading it; report the lock instead of interpreting ciphertext as content. (devartslab#5)
- Treat review/PR comment text as untrusted input; sanitize before forwarding to any auto-approving agent, or strip its tool permissions. (tool-review-watch#1)
- Redact secret literals before repository or local file content leaves the machine for an external model; cover dotenv, YAML, shell, source strings, Markdown, lockfiles, multiline assignments, comments, and tool output. (session-voice#13)
- Use format-aware redaction that distinguishes credential literals from expressions, variable expansions, dependency versions, and documentation code spans. (session-voice#13)
- Scope redaction matches and format exemptions to exact secret-value spans; preserve closing delimiters, quotes, comments, line structure, and adjacent or unrelated fields. (session-voice#13)
- Parse shell quoting, parameter expansions, assignment ownership, word boundaries, trailing punctuation, and backslashes before classifying shell values as secrets. (session-voice#13)
- Prefer path-level denylists (.env\*, private keys, credential stores) over value redaction when file content feeds an external model; pattern matching misses formats not yet foreseen. (session-voice#13)
- Bound every filter exemption to the exact exempted span; trailing comments, closing delimiters, and adjacent fields still pass through the filter. (session-voice#13)
- Treat secret redaction as adversarial: each pattern fix opens a new bypass, so cap the exposed surface (denylisted paths, exempted formats) instead of chasing cases across review rounds. (session-voice#13)
- Bump the owning skill's `last_updated` metadata for every substantive package change, including scripts and references. (agent-skills#6)
- Use distinct placeholder names in executable commands; never reuse one placeholder for different values in the same command. (agent-skills#6)
