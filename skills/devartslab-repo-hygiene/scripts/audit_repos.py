#!/usr/bin/env python3
"""Fleet repo-hygiene audit: lab file/rules conventions checked per repo.

Read-only; prints FAIL/WARN findings per repo and a summary. Exit 1 on any FAIL.

Checks (per git repo under the scan root):
  fail  tracked files inside notes/ data/ transcripts/ (runtime dirs must be gitignored)
  fail  skills-lock.json entries with sourceType "local" (broken provenance)
  fail  package-lock.json / yarn.lock tracked beside pnpm-lock.yaml or packageManager=pnpm
  fail  secret-shaped strings in tracked files (AKIA, sk-, xox*, private keys)
  warn  .agents/ subtree on disk but not covered by .gitignore (vendored copies get committed)
  warn  skills-lock.json present but referenced skill dir missing
  warn  absolute local paths (/Users/, /home/) in tracked files (public-repo rule)

Usage: audit_repos.py <scan_root> [--verbose]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

RUNTIME_DIRS = ("notes/", "data/", "transcripts/")
SECRET_RE = re.compile(
    rb"AKIA[0-9A-Z]{16}|(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
FIXTURE_RE = re.compile(
    rb"(\d)\1{4,}|0?1234567890?|your[-_]|EXAMPLE|example|xxx|placeholder|dummy|fake",
    re.IGNORECASE,
)
LOCALPATH_RE = re.compile(rb"/(?:Users|home)/[A-Za-z0-9._-]+")
MAX_FILE = 1 << 20


def tracked(repo):
    r = subprocess.run(
        ["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=False
    )
    return r.stdout.split()


def ignored(repo, path):
    return subprocess.run(
        ["git", "-C", repo, "check-ignore", "-q", path],
        capture_output=True,
        check=False,
    ).returncode == 0


def iter_text_files(repo, files):
    for f in files:
        p = repo / f
        try:
            if p.is_symlink() or p.stat().st_size > MAX_FILE:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        yield f, data


def load_allows(repo):
    af = repo / ".repo-hygiene"
    if not af.exists():
        return set()
    return {
        l.strip().removeprefix("allow:").strip()
        for l in af.read_text().splitlines()
        if l.strip() and not l.lstrip().startswith("#") and l.strip().startswith("allow:")
    }


def audit(repo, verbose):
    fails, warns = [], []
    files = tracked(repo)
    fset = set(files)
    allow = load_allows(repo) if ".repo-hygiene" in fset else set()

    def allowed(rule, target):
        return f"{rule}:{target}" in allow or f"{rule}:*" in allow

    for d in RUNTIME_DIRS:
        hits = [f for f in files if f.startswith(d)]
        if hits and not allowed("runtime-dir", d):
            fails.append(f"{len(hits)} tracked file(s) in runtime dir {d}")

    if "skills-lock.json" in fset:
        try:
            lock = json.loads((repo / "skills-lock.json").read_text())
            skills = lock.get("skills", lock if isinstance(lock, dict) else {})
            for name, meta in skills.items():
                if isinstance(meta, dict) and meta.get("sourceType") == "local":
                    fails.append(f"skills-lock '{name}' sourceType local")
                elif not (repo / ".agents" / "skills" / name).exists():
                    warns.append(f"skills-lock '{name}' has no installed copy")
        except (json.JSONDecodeError, OSError):
            warns.append("skills-lock.json unreadable")

    has_pnpm = "pnpm-lock.yaml" in fset
    if "package.json" in fset and not has_pnpm:
        try:
            pkg = json.loads((repo / "package.json").read_text())
            has_pnpm = str(pkg.get("packageManager", "")).startswith("pnpm")
        except (json.JSONDecodeError, OSError):
            pass
    if has_pnpm:
        for foreign in ("package-lock.json", "yarn.lock"):
            if foreign in fset:
                fails.append(f"foreign lockfile {foreign} beside pnpm")

    if (repo / ".agents").is_dir():
        if not ignored(repo, ".agents") and not ignored(repo, ".agents/skills/x"):
            warns.append(".agents/ on disk but not gitignored")
    elif not allowed("agents", ".agents"):
        for f in files:
            if f.startswith(".agents/") and not allowed("agents", f):
                warns.append(f"tracked file under .agents/: {f}")
                break

    secrets, fixtures, paths = [], [], []
    for f, data in iter_text_files(repo, files):
        hits = SECRET_RE.findall(data)
        if hits:
            fakeish = all(FIXTURE_RE.search(h) for h in hits) or re.search(
                r"(^|/)(tests?|fixtures?|examples?|docs?)/", f
            )
            if not allowed("secret", f):
                (fixtures if fakeish else secrets).append(f)
        if LOCALPATH_RE.search(data) and not allowed("local-path", f):
            paths.append(f)
    if secrets:
        fails.append("secret-shaped strings in: " + ", ".join(secrets[:5]))
    if fixtures:
        warns.append("fixture-looking tokens in: " + ", ".join(fixtures[:5]))
    if paths:
        warns.append(f"local paths in {len(paths)} tracked file(s): " + ", ".join(paths[:5]))

    return fails, warns


def main():
    verbose = "--verbose" in sys.argv
    root = Path(sys.argv[1]).resolve()
    repos = [d for d in sorted(root.iterdir()) if (d / ".git").exists()]
    if (root / ".git").exists():
        repos.insert(0, root)
    total_f = total_w = 0
    for repo in repos:
        fails, warns = audit(repo, verbose)
        total_f += len(fails)
        total_w += len(warns)
        if not fails and not warns and not verbose:
            continue
        status = "FAIL" if fails else ("WARN" if warns else "ok")
        print(f"{status}  {repo.name}")
        for m in fails:
            print(f"      fail  {m}")
        for m in warns:
            print(f"      warn  {m}")
    print(f"{len(repos)} repos, {total_f} fails, {total_w} warns")
    sys.exit(1 if total_f else 0)


main()
