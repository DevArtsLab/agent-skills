# Security

- Resolve every discovered file path before reading it and reject targets outside the authorized workspace root. (session-voice#13)
- Protect state-changing loopback endpoints with a custom header or Origin allowlist in addition to loopback binding. (session-voice#13)
- Address secret-store entries by exact service and account; migrate exact legacy accounts before generating replacement credentials. (session-voice#13)
