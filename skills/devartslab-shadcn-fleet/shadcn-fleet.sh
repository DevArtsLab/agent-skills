#!/usr/bin/env bash
# devartslab-shadcn-fleet: audit repos for lab design-system compliance.
# Usage: check.sh [REPO_DIR ...]   (default: all dirs under the lab root)
set -u

if [[ -z "${LAB_ROOT:-}" ]]; then
  _d=$PWD
  while [[ -n "$_d" && "$_d" != / && ! -f "$_d/.workspace.json" ]]; do _d=${_d%/*}; done
  if [[ ! -f "$_d/.workspace.json" ]]; then
    echo "shadcn-fleet: no .workspace.json upward from cwd; set LAB_ROOT" >&2
    exit 2
  fi
  LAB_ROOT=$_d
fi
lab_input=$LAB_ROOT
if ! LAB_ROOT=$(cd "$lab_input" 2>/dev/null && pwd -P); then
  echo "shadcn-fleet: LAB_ROOT is not a directory: $lab_input" >&2
  exit 2
fi
if ! TRUTH_REPO=$(cd "$LAB_ROOT/devartslab-admin" 2>/dev/null && pwd -P); then
  echo "shadcn-fleet: source-of-truth repo missing: $LAB_ROOT/devartslab-admin" >&2
  exit 2
fi
ADMIN_THEME=$(python3 -c 'import json,sys; s=json.load(open(sys.argv[1])).get("style",""); print(s[6:] if s.startswith("radix-") else s)' "$TRUTH_REPO/components.json" 2>/dev/null)

fail=0

# Extract the :root {...} token block body from a css file, normalized
# (sorted, whitespace-stripped) so ordering/whitespace don't cause false drift.
token_hash() {
  local css="$1"
  python3 - "$css" <<'PY'
import re, sys, hashlib
src = open(sys.argv[1]).read()
def block(sel):
    m = re.search(sel + r'\s*\{([^}]*)\}', src)
    if not m: return ''
    decls = sorted(d.strip() for d in m.group(1).split(';') if '--' in d)
    return ';'.join(decls)
h = hashlib.sha256((block(':root') + '|' + block(r'\.dark')).encode()).hexdigest()
print(h[:16])
PY
}

# Compare repo cssVars against a registry style: light/dark exact, theme tokens a subset of @theme inline.
theme_drift() {
  python3 - "$1" "$2" <<'PY'
import json, re, sys
css = open(sys.argv[1]).read()
vars = json.load(open(sys.argv[2]))['cssVars']
def decls(sel):
    m = re.search(sel + r'\s*\{([^}]*)\}', css)
    if not m: return {}
    out = {}
    for d in m.group(1).split(';'):
        d = d.strip()
        if d.startswith('--') and ':' in d:
            k, v = d.split(':', 1)
            out[k.strip()] = v.strip()
    return out
theme = decls(r'@theme\s+inline')
theme_ok = all(theme.get(k) == v for k, v in vars.get('theme', {}).items())
sys.exit(0 if decls(':root') == vars['light'] and decls(r'\.dark') == vars['dark'] and theme_ok else 1)
PY
}

audit() {
  local repo name violations=""
  repo="$(cd "$1" && pwd -P)" || return
  name="$(basename "$repo")"

  local cj="" style="" theme="" theme_json="" truth_css=""
  cj="$(find "$repo" \( -name node_modules -o -name .git -o -name .next -o -name out -o -name dist -o -name build \) -prune -o -name components.json -type f -print | head -1)"

  # Skip repos with no shadcn setup at all (backend-only, etc.)
  if [[ -z "$cj" ]] && ! grep -rlq "components/ui" "$repo" --include="*.tsx" --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.next --exclude-dir=out --exclude-dir=dist --exclude-dir=build 2>/dev/null; then
    echo "SKIP  $name (no shadcn setup)"
    return
  fi

  # 1. components.json style must be radix-*
  if [[ -n "$cj" ]]; then
    style="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("style",""))' "$cj" 2>/dev/null)"
    case "$style" in
      radix-*) ;;
      base-*) violations="$violations\n  FAIL style=$style (base-* banned, migrate to radix)";;
      "") violations="$violations\n  FAIL components.json missing style field";;
      *) violations="$violations\n  FAIL unknown style=$style";;
    esac
    # 5. namespaced registry declared
    grep -q '"@devartslab"' "$cj" || violations="$violations\n  FAIL components.json missing @devartslab registry"
  else
    violations="$violations\n  FAIL components/ui present but no components.json"
  fi

  # 2. no @base-ui/react
  if grep -rlq '"@base-ui/react"' "$repo" --include="package.json" --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.next --exclude-dir=out --exclude-dir=dist --exclude-dir=build 2>/dev/null; then
    violations="$violations\n  FAIL @base-ui/react dependency present"
  fi

  # 3. token blocks present + drift vs source of truth
  local css="" css_path="" search_root="$repo"
  if [[ -n "$cj" ]]; then
    search_root="$(dirname "$cj")"
    css="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["tailwind"]["css"])' "$cj" 2>/dev/null)"
    if [[ -n "$css" && -f "$search_root/$css" ]]; then
      css_path="$search_root/$css"
    else
      css=""
    fi
  fi
  if [[ -z "$css_path" ]]; then
    css_path="$(find "$search_root" \( -name node_modules -o -name .git -o -name .next -o -name out -o -name dist -o -name build \) -prune -o -type f -name "*.css" -exec grep -l '@custom-variant dark\|:root' {} \; | head -1)"
  fi
  if [[ -z "$css_path" ]]; then
    violations="$violations\n  FAIL no css file with token blocks found"
  else
    css="${css_path#"$repo"/}"
    grep -q '@custom-variant dark' "$css_path" || violations="$violations\n  FAIL $css missing @custom-variant dark"
    grep -q ':root' "$css_path" || violations="$violations\n  FAIL $css missing :root token block"
    grep -q '\.dark' "$css_path" || violations="$violations\n  FAIL $css missing .dark token block"
    # drift vs the repo's declared lab theme: style radix-<name> -> @devartslab/<name>-theme
    theme="${style#radix-}"
    [[ "$theme" == "$style" ]] && theme=""
    theme_json="$TRUTH_REPO/public/r/${theme}-theme.json"
    if [[ "$repo" != "$TRUTH_REPO" ]]; then
      if [[ -n "$theme" ]]; then
        if [[ -f "$theme_json" ]]; then
          theme_drift "$css_path" "$theme_json" \
            || violations="$violations\n  FAIL token drift: $css differs from @devartslab/${theme}-theme (run: shadcn add @devartslab/${theme}-theme)"
        else
          violations="$violations\n  FAIL components.json declares radix-$theme but @devartslab/${theme}-theme is missing"
        fi
      else
        truth_css="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["tailwind"]["css"])' "$TRUTH_REPO/components.json" 2>/dev/null)"
        if [[ -f "$TRUTH_REPO/$truth_css" ]]; then
          [[ "$(token_hash "$css_path")" == "$(token_hash "$TRUTH_REPO/$truth_css")" ]] \
            || violations="$violations\n  FAIL token drift: $css differs from admin $truth_css (run: shadcn add @devartslab/${theme:-$ADMIN_THEME}-theme)"
        fi
      fi
    fi
  fi

  # 4. ThemeProvider + shared key
  if ! grep -rlq 'ThemeProvider' "$repo" --include="*.tsx" --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.next --exclude-dir=out --exclude-dir=dist --exclude-dir=build 2>/dev/null; then
    violations="$violations\n  FAIL no ThemeProvider (install @devartslab/theme-provider)"
  elif ! grep -rlq 'dal-theme-mode' "$repo" --include="*.ts*" --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.next --exclude-dir=out --exclude-dir=dist --exclude-dir=build 2>/dev/null; then
    violations="$violations\n  FAIL ThemeProvider not using shared dal-theme-mode key"
  fi

  # 6. hard-coded palette classes in app code (rough pass); admin defines the palette
  if [[ "$repo" != "$TRUTH_REPO" ]] && grep -rlE 'bg-(violet|purple|mauve|fuchsia|indigo|sky|emerald|rose|amber)-[0-9]|text-(violet|purple|mauve|fuchsia|indigo|sky|emerald|rose|amber)-[0-9]' "$repo" \
      --include="*.tsx" --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.next --exclude-dir=out --exclude-dir=dist --exclude-dir=build --exclude-dir=components 2>/dev/null | grep -q .; then
    violations="$violations\n  FAIL hard-coded palette tailwind classes outside components/"
  fi

  if [[ -n "$violations" ]]; then
    case "$violations" in
      *FAIL*) echo "FAIL  $name"; fail=1 ;;
      *) echo "WARN  $name" ;;
    esac
    echo -e "$violations"
  else
    echo "PASS  $name"
  fi
}

if [[ $# -gt 0 ]]; then repos=("$@"); else
  repos=()
  for d in "$LAB_ROOT"/*/; do [[ -d "$d" ]] && repos+=("${d%/}"); done
fi

for r in "${repos[@]}"; do audit "$r"; done
exit $fail
