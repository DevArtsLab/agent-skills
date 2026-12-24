# Security

- Resolve every discovered file path before reading it and reject targets outside the authorized workspace root. (session-voice#13)
- Protect state-changing loopback endpoints with a custom header or Origin allowlist in addition to loopback binding. (session-voice#13)
- Allowlist the Host header on loopback-trusting servers; a DNS-rebound hostname cannot produce a trusted Host value even when the peer is 127.0.0.1. (session-voice#16)
- Address secret-store entries by exact service and account; migrate exact legacy accounts before generating replacement credentials. (session-voice#13)
- Read configuration from checkout-controlled files with a parser, never by sourcing or executing them; a contributor-editable file must not run code under the operator's credentials. (agent-skills#6)
- Require explicit authorization for side effects that change the user's checkout or branch; handling a file edit does not authorize a branch switch. (devartslab#5)
