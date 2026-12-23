---
name: devartslab-browser-ctl
description: "Drive a locally running Chrome over the DevTools protocol for browser tasks: list tabs, navigate, read text, eval JS, click, fill, screenshot. Use when an agent needs to inspect or control the user's real browser session or an already-logged-in page. Points at the tool-browser-ctl repo; do not recreate browser-control scripts. For fresh headless automation use a project-local Playwright install."
---

# Browser Control (pointer)

<!-- author: Amir Olyaei | DevArts Lab (devartslab.com) | created: 2026-12-12 | last_updated: 2026-12-19 -->

- The tool lives in the `tool-browser-ctl` repository.
- Never reimplement browser-control scripts; use or extend that repo.

## Install

```bash
git clone <org>/tool-browser-ctl
cd tool-browser-ctl && pnpm install && pnpm link --global
```

## Use

```bash
browser-ctl <command> [args]
```

- Commands: `tabs focus nav url title text eval click fill shot`.
- Chrome must run with `--remote-debugging-port=9222`.
- If port 9222 is not listening, run `<repo>/scripts/launch-debug-chrome.sh`; launch setup and profile details live in the repo README.
- Flags: `--cdp <url>` overrides the endpoint, `--json` prints raw output.
- Without the global link, run `node <repo>/bin/browser-ctl.js` instead.

- The repo also ships an importable Node API (`src/index.js`, `BrowserCtl`) and a dependency-free Python client (`py/browser_ctl.py`) for embedding in tools.
