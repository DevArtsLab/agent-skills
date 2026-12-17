# Shell and Git Tooling

- Parse git arguments to the real subcommand after global options (-C, -c); never substring-match raw command text for flags like merge or checkout. (devartslab#5)
- Enumerate and read repo files in one subshell cd'd to that repo; child-relative paths never reach parent-directory consumers. (devartslab#5)
- Initialize every indexed array (declare -a x=()) before reading under set -u. (devartslab#5)
- Guard symbolic-ref and similar optional lookups so a failure still reaches the intended fallback under set -euo pipefail. (devartslab#5)
- Before switching or fast-forwarding a checkout, use --no-overwrite-ignore so tracked paths cannot clobber ignored local files. (devartslab#5)
- Offer a branch for deletion only after verifying no commits exist beyond its last published tip; a gone upstream proves nothing about unpublished work. (devartslab#5)
- Fetch the branch's configured tracking remote, not always origin; forks track upstream. (devartslab#5)
- Export the matching auth mode whenever a launcher provisions or prints a credential. (session-voice#13)
- Use wheel-only dependency installation only after verifying compatible wheels for every supported platform; otherwise allow locked source builds. (session-voice#13)
