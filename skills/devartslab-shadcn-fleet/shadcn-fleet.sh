#!/usr/bin/env bash
# devartslab-shadcn-fleet: audit repos for lab design-system compliance.
# Usage: check.sh [REPO_DIR ...]   (default: all dirs under the lab root)
set -u

if [ -z "${LAB_ROOT:-}" ]; then
  _d=$PWD
  while [ -n "$_d" ] && [ "$_d" != / ] && [ ! -f "$_d/.workspace.json" ]; do _d=${_d%/*}; done
  [ -f "$_d/.workspace.json" ] && LAB_ROOT=$_d || LAB_ROOT=$HOME/projects/devartslab
fi
TRUTH_REPO="$LAB_ROOT/devartslab-admin"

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

audit() {
  local repo name violations=""
  repo="$(cd "$1" && pwd)" || return
  name="$(basename "$repo")"

  local cj
  cj="$(find "$repo" -name components.json -not -path "*/node_modules/*" -not -path "*/.git/*" | head -1)"

  # Skip repos with no shadcn setup at all (backend-only, etc.)
  if [ -z "$cj" ] && ! grep -rlq "components/ui" "$repo" --include="*.tsx" 2>/dev/null; then
    echo "SKIP  $name (no shadcn setup)"
    return
  fi

  # 1. components.json style must be radix-*
  if [ -n "$cj" ]; then
    style="$(python3 -c "import json,sys; print(json.load(open('$cj')).get('style',''))" 2>/dev/null)"
    case "$style" in
      radix-*) ;;
      base-*) violations="$violations\n  FAIL style=$style (base-* banned, migrate to radix)";;
      "") violations="$violations\n  FAIL components.json missing style field";;
      *) violations="$violations\n  WARN unknown style=$style";;
    esac
    # 5. namespaced registry declared
    grep -q '"@devartslab"' "$cj" || violations="$violations\n  WARN components.json missing @devartslab registry"
  else
    violations="$violations\n  FAIL components/ui present but no components.json"
  fi

  # 2. no @base-ui/react
  if grep -rlq '"@base-ui/react"' "$repo" --include="package.json" --exclude-dir=node_modules 2>/dev/null; then
    violations="$violations\n  FAIL @base-ui/react dependency present"
  fi

  # 3. token blocks present + drift vs source of truth
  local css=""
  if [ -n "$cj" ]; then
    css="$(python3 -c "import json; print(json.load(open('$cj'))['tailwind']['css'])" 2>/dev/null)"
    [ -f "$repo/$css" ] || css=""
  fi
  if [ -z "$css" ]; then
    css="$(find "$repo" -name "*.css" -not -path "*/node_modules/*" -not -path "*/.next/*" -not -path "*/out/*" -not -path "*/dist/*" -not -path "*/build/*" -exec grep -l '@custom-variant dark\|:root' {} \; | head -1 | sed "s|^$repo/||")"
  fi
  if [ -z "$css" ]; then
    violations="$violations\n  FAIL no css file with token blocks found"
  else
    grep -q '@custom-variant dark' "$repo/$css" || violations="$violations\n  FAIL $css missing @custom-variant dark"
    grep -q ':root' "$repo/$css" || violations="$violations\n  FAIL $css missing :root token block"
    grep -q '\.dark' "$repo/$css" || violations="$violations\n  FAIL $css missing .dark token block"
    truth_css="$(python3 -c "import json; print(json.load(open('$TRUTH_REPO/components.json'))['tailwind']['css'])" 2>/dev/null)"
    if [ "$repo" != "$TRUTH_REPO" ] && [ -f "$TRUTH_REPO/$truth_css" ]; then
      [ "$(token_hash "$repo/$css")" = "$(token_hash "$TRUTH_REPO/$truth_css")" ] \
        || violations="$violations\n  FAIL token drift: $css differs from admin $truth_css (run: shadcn add @devartslab/nova-theme)"
    fi
  fi

  # 4. ThemeProvider + shared key
  if ! grep -rlq 'ThemeProvider' "$repo" --include="*.tsx" --exclude-dir=node_modules 2>/dev/null; then
    violations="$violations\n  FAIL no ThemeProvider (install @devartslab/theme-provider)"
  elif ! grep -rlq 'dal-theme-mode' "$repo" --include="*.ts*" --exclude-dir=node_modules 2>/dev/null; then
    violations="$violations\n  FAIL ThemeProvider not using shared dal-theme-mode key"
  fi

  # 6. hard-coded palette classes in app code (rough pass); admin defines the palette
  if [ "$repo" != "$TRUTH_REPO" ] && grep -rlE 'bg-(violet|purple|mauve|fuchsia|indigo|sky|emerald|rose|amber)-[0-9]|text-(violet|purple|mauve|fuchsia|indigo|sky|emerald|rose|amber)-[0-9]' "$repo" \
      --include="*.tsx" --exclude-dir=node_modules --exclude-dir=components 2>/dev/null | grep -q .; then
    violations="$violations\n  WARN hard-coded palette tailwind classes outside components/"
  fi

  if [ -n "$violations" ]; then
    case "$violations" in
      *FAIL*) echo "FAIL  $name"; fail=1 ;;
      *) echo "WARN  $name" ;;
    esac
    echo -e "$violations"
  else
    echo "PASS  $name"
  fi
}

if [ $# -gt 0 ]; then repos=("$@"); else
  repos=()
  for d in "$LAB_ROOT"/*/; do [ -d "$d" ] && repos+=("${d%/}"); done
fi

for r in "${repos[@]}"; do audit "$r"; done
exit $fail
