#!/usr/bin/env python3
"""Env/secrets onboarding check for one repo: what env vars does the code
reference, and can each one resolve right now?

Sources scanned (tracked + working tree):
  python: os.environ[.get|.setdefault]("X"), os.getenv("X")
  js/ts:  process.env.X, process.env["X"]
  declared contract: .env.example / .env.sample keys

Resolution order per var: process env -> .env* files at repo root ->
macOS Keychain (service = <org>-<repo>, then repo dir name, then <org>;
org = VAULT_ORG env or 'devartslab'; account = var). A
keychain://<service>/<account> value resolves that item, not a literal.
Within a dotenv file the last assignment wins; .env.local overrides other .env* files.

Output: ok <var> (source) / missing <var> / ci-provided <var>. Exit 1 on
missing. Read-only; never prints values.

Usage: env_doctor.py <repo> [--verbose]
"""
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {
    "node_modules", ".venv", "venv", "dist", "build", ".next", "site-packages",
    "vendor", ".git", "__pycache__", "coverage", ".turbo",
}
UNIVERSAL = {
    "PATH", "HOME", "USER", "SHELL", "TERM", "PWD", "OLDPWD", "LANG", "TMPDIR",
    "COLORTERM", "NO_COLOR", "FORCE_COLOR", "HOMEDRIVE", "HOMEPATH", "APPDATA",
    "ALLUSERSPROFILE", "USERNAME", "USERPROFILE", "SHLVL", "LOGNAME", "HOSTNAME",
    "XPC_FLAGS", "XPC_SERVICE_NAME", "SSH_AUTH_SOCK", "DISPLAY", "EDITOR",
}
CI_PREFIXES = ("GITHUB_", "ACTIONS_", "CI", "VERCEL", "NETLIFY_", "PORT")
VAR_RE = re.compile(
    r"""os\.environ\.(?:get|setdefault)\(\s*['"]([A-Z][A-Z0-9_]+)['"]"""
    r"""|os\.environ\[['"]([A-Z][A-Z0-9_]+)['"]\]"""
    r"""|os\.getenv\(\s*['"]([A-Z][A-Z0-9_]+)['"]"""
    r"""|process\.env\.([A-Z][A-Z0-9_]+)"""
    r"""|process\.env\[['"]([A-Z][A-Z0-9_]+)['"]\]"""
)
OPT_RE = re.compile(r"""os\.(?:environ\.get|environ\.setdefault|getenv)\(""")
ENVFILE_KEY = re.compile(r"^\s*([A-Z][A-Z0-9_]+)\s*=")
KEYCHAIN_URI = re.compile(r"^keychain://([^/]+)/([^/]+)$")
SRC_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".sh", ".rb", ".go"}


def scan_vars(repo):
    found = {}
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = [
            d for d in dirnames if d not in SKIP_DIRS and (not d.startswith(".") or d == ".github")
        ]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.suffix not in SRC_EXTS:
                continue
            try:
                if p.stat().st_size > (1 << 20):
                    continue
            except OSError:
                continue
            try:
                text = p.read_text(errors="ignore")
            except OSError:
                continue
            rel = p.relative_to(repo)
            for m in VAR_RE.finditer(text):
                var = next(g for g in m.groups() if g)
                opt = bool(OPT_RE.match(m.group(0))) or text[m.end() : m.end() + 2] in (
                    "||",
                    "??",
                ) or text[m.end() : m.end() + 4] == " or "
                if var not in UNIVERSAL:
                    e = found.setdefault(var, {"src": str(rel), "opt": opt})
                    e["opt"] = e["opt"] or opt
    for decl in (".env.example", ".env.sample"):
        f = repo / decl
        if f.exists():
            for line in f.read_text(errors="ignore").splitlines():
                km = ENVFILE_KEY.match(line)
                if km and not line.lstrip().startswith("#"):
                    found.setdefault(km.group(1), {"src": decl, "opt": False})
    return found


def env_file_rank(path):
    if path.name == ".env":
        return 0
    if path.name == ".env.local":
        return 3
    return 2 if path.name.endswith(".local") else 1


def env_files(repo):
    vals = {}
    files = sorted(repo.glob(".env*"), key=lambda f: (env_file_rank(f), f.name))
    for f in files:
        if f.suffix in (".example", ".sample", ".template") or f.is_dir():
            continue
        file_vals = {}
        for line in f.read_text(errors="ignore").splitlines():
            km = ENVFILE_KEY.match(line)
            if not km or line.lstrip().startswith("#"):
                continue
            raw = line.split("=", 1)[1].strip()
            if raw[:1] in ("'", '"'):
                end = raw.find(raw[0], 1)
                value = raw[1:end] if end != -1 else raw[1:]
            else:
                value = raw.split("#", 1)[0].strip()
            file_vals[km.group(1)] = value
        vals.update({k: (f.name, v) for k, v in file_vals.items()})
    return vals


def keychain(var, services):
    for svc in services:
        try:
            r = subprocess.run(
                ["security", "find-generic-password", "-s", svc, "-a", var],
                capture_output=True,
                check=False,
            )
        except FileNotFoundError:
            return None
        if r.returncode == 0:
            return f"keychain:{svc}"
    return None


def keychain_uri(value):
    m = KEYCHAIN_URI.fullmatch(value.strip())
    return keychain(m.group(2), [m.group(1)]) if m else None


def main():
    verbose = "--verbose" in sys.argv
    repo = Path(sys.argv[1]).resolve()
    envs = env_files(repo)
    org = os.environ.get("VAULT_ORG", "devartslab")
    services = [f"{org}-{repo.name}", repo.name, org]
    missing = ci = opt = 0
    found = scan_vars(repo)
    for var, e in sorted(found.items()):
        src = e["src"]
        if any(var == p or var.startswith(p if p.endswith("_") else p + "_") for p in CI_PREFIXES):
            ci += 1
            if verbose:
                print(f"ci    {var}  ({src})")
            continue
        where = None
        if var in os.environ:
            value = os.environ[var].strip()
            where = keychain_uri(value) if value.startswith("keychain://") else "env"
        elif var in envs:
            fname, value = envs[var]
            where = keychain_uri(value) if value.startswith("keychain://") else f"file:{fname}"
        else:
            where = keychain(var, services)
        if where:
            if verbose:
                print(f"ok    {var}  <- {where}  ({src})")
        elif e["opt"]:
            opt += 1
            if verbose:
                print(f"opt   {var}  (default in code; {src})")
        else:
            missing += 1
            print(f"MISS  {var}  (required by {src})")
    print(f"{len(found)} vars: {missing} missing, {opt} optional-unset, {ci} ci-provided")
    sys.exit(1 if missing else 0)


main()
