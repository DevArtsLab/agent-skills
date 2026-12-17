# Configuration

- Derive dependent endpoint URLs from overridden host and port values unless the operator explicitly sets the endpoint. (session-voice#13)
- Expand `~` in environment-supplied paths with non-raising expansion before use. (session-voice#13)
- Keep optional integration path resolution non-raising at import time. (session-voice#13)
- Write environment examples that leave defaults unset or use absolute paths instead of literal tilde values. (session-voice#13)
