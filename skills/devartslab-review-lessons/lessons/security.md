# Security

- Resolve every discovered file path before reading it and reject targets outside the authorized workspace root. (session-voice#13)
- Protect state-changing loopback endpoints with a custom header or Origin allowlist in addition to loopback binding. (session-voice#13)
- Allowlist the Host header on loopback-trusting servers; a DNS-rebound hostname cannot produce a trusted Host value even when the peer is 127.0.0.1. (session-voice#16)
- Address secret-store entries by exact service and account; migrate exact legacy accounts before generating replacement credentials. (session-voice#13)
- Read configuration from checkout-controlled files with a parser, never by sourcing or executing them; a contributor-editable file must not run code under the operator's credentials. (agent-skills#6)
- Require explicit authorization for side effects that change the user's checkout or branch; handling a file edit does not authorize a branch switch. (devartslab#5)
- Treat marker-based project-root discovery (`.git`, `.jj`, `.agents/`, `.ai/`) as an uncontrolled search path; verify the directory is owned by the current user before trusting or merging any config found under it, and warn rather than silently skip when ownership cannot be verified. (tool-universal-ai-config#10)
- Treat repository-supplied configuration that produces commands, permission allowlists, or agent instructions as attacker-controlled input; a deep merge of project config over user config crosses a trust boundary and can turn cloned content into code execution or prompt injection. (tool-universal-ai-config#10)
- Gate glob-based promotion of repo-local content into user-global scope (`~/projects` sweeps, `--all-projects`) behind ownership checks and explicit opt-in; one malicious repo's skills or rules otherwise reach every project. (tool-universal-ai-config#10)
- Never fetch-and-execute installer or release content from a moving branch ref; pin downloads to a released tag or commit and verify integrity, because `main` is an attacker-writable supply-chain input. (tool-universal-ai-config#10)
- Keep secret values out of exported or copied config; `env` and `headers` fields in MCP server definitions are plaintext secrets, so sync and migration must reference vault entries by name rather than copy values. (tool-universal-ai-config#10)
- Cover marked sensitive directories recursively in .gitattributes (e.g. `**/*.private/**`); a non-recursive pattern like `*.private*` matches marked files at any depth but never the contents of a marked directory tree, leaving nested files unencrypted. (agent-skills#27)
