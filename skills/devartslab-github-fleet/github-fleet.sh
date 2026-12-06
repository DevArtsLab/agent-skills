#!/usr/bin/env bash
# DevArts Lab GitHub fleet hygiene: default-branch protection.
#
# Usage:
#   github-fleet.sh check [repo ...]          audit default-branch rulesets
#   github-fleet.sh apply [--strict] [repo..] apply the standard ruleset
#   github-fleet.sh create <name> [--private] create repo + apply ruleset
#   github-fleet.sh sonar [repo ...]          audit SonarCloud config files
#   github-fleet.sh prune [dir ...]           delete local branches whose
#                                             upstream is gone (merged PRs);
#                                             bare `prune` = current dir only.
#                                             No --all: branch deletion is
#                                             explicit, never fleet-wide —
#                                             merged branches may be kept as
#                                             snapshots or separate products.
#   github-fleet.sh protect <repo> <branch>   lock a non-default branch
#                                             against deletion/force-push
#
# sonar mode: automatic analysis ignores sonar-project.properties and only
# honors .sonarcloud.properties at repo root. Repos with neither file are
# INFO (still analyzed, just unconfigured).
#
# prune mode: run inside a repo dir, or pass repo dirs. Deliberately
# unscoped to a fleet sweep — branches are deleted only where the caller
# points. Uses `branch -d` for ancestor-
# merged branches; falls back to `gh pr list --state merged` to safely
# -D squash/rebase-merged branches. Never touches the default branch or
# the current checkout — reports those as SKIP for you to finish.
#
# check/apply with no repo args covers every repo in $ORG.
# Default ruleset: block deletion + block force-push on the default branch.
# --strict also requires a pull request (0 approvals) before merge.
#
# Free org note: rulesets only ENFORCE on public repos; private-repo
# rulesets apply but stay inactive until the plan supports them.
set -uo pipefail

ORG="${ORG:-DevArtsLab}"
RULESET_NAME="default-branch-protection"

ruleset_json() {
  local rules='[{"type":"deletion"},{"type":"non_fast_forward"}]'
  [ "${STRICT:-0}" = "1" ] && rules='[{"type":"deletion"},{"type":"non_fast_forward"},{"type":"pull_request","parameters":{"required_approving_review_count":0,"dismiss_stale_reviews_on_push":false,"require_code_owner_review":false,"require_last_push_approval":false,"required_review_thread_resolution":false}}]'
  cat <<EOF
{"name":"$RULESET_NAME","target":"branch","enforcement":"active",
 "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},
 "rules":$rules}
EOF
}

repos() {
  if [ "$#" -gt 0 ]; then printf '%s\n' "$@"; else
    gh repo list "$ORG" --limit 100 --json name --jq '.[].name'
  fi
}

ruleset_id() { # -> numeric id of our ruleset on $1, or empty
  local id
  id=$(gh api "repos/$ORG/$1/rulesets" --jq ".[] | select(.name==\"$RULESET_NAME\") | .id" 2>/dev/null)
  case "$id" in ''|*[!0-9]*) echo "" ;; *) echo "$id" ;; esac
}

is_private() {
  [ "$(gh repo view "$ORG/$1" --json visibility --jq '.visibility' 2>/dev/null)" = "PRIVATE" ]
}

check_one() {
  local repo="$1" id
  if is_private "$repo"; then
    echo "SKIP  $repo private (rulesets inactive on free plan)"
    return 0
  fi
  id=$(ruleset_id "$repo")
  if [ -n "$id" ]; then
    local enforcement
    enforcement=$(gh api "repos/$ORG/$repo/rulesets/$id" --jq '.enforcement' 2>/dev/null)
    [ "$enforcement" = "active" ] && echo "PASS  $repo" || echo "WARN  $repo ruleset exists but enforcement=$enforcement"
  else
    echo "FAIL  $repo no $RULESET_NAME ruleset"
    return 1
  fi
}

apply_one() {
  local repo="$1" id
  if is_private "$repo"; then
    echo "SKIP  $repo private (rulesets inactive on free plan)"
    return 0
  fi
  id=$(ruleset_id "$repo")
  if [ -n "$id" ]; then
    gh api -X PUT "repos/$ORG/$repo/rulesets/$id" --input <(ruleset_json) >/dev/null \
      && echo "UPD   $repo" || echo "FAIL  $repo update failed"
  else
    gh api -X POST "repos/$ORG/$repo/rulesets" --input <(ruleset_json) >/dev/null 2>/tmp/ghfleet.err \
      && echo "SET   $repo" || { echo "FAIL  $repo $(head -c 120 /tmp/ghfleet.err | tr '\n' ' ')"; return 1; }
  fi
}

has_file() { # repo path -> 0 if file exists on the default branch
  gh api "repos/$ORG/$1/contents/$2" >/dev/null 2>&1
}

sonar_one() {
  local repo="$1"
  if has_file "$repo" ".sonarcloud.properties"; then
    if has_file "$repo" "sonar-project.properties"; then
      echo "WARN  $repo has both files; sonar-project.properties is dead weight under automatic analysis"
    else
      echo "PASS  $repo .sonarcloud.properties"
    fi
  elif has_file "$repo" "sonar-project.properties"; then
    echo "FAIL  $repo sonar-project.properties ignored by automatic analysis; rename to .sonarcloud.properties"
    return 1
  else
    echo "INFO  $repo no sonar config (analyzed with defaults once imported)"
  fi
}

prune_repo() { # dir -> prune local branches whose upstream is gone
  local dir="$1" root repo default current b pr found=0
  root=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || { echo "SKIP  $dir not a git repo"; return 0; }
  repo=$(basename "$root")
  git -C "$root" fetch --prune >/dev/null 2>&1
  default=$(git -C "$root" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||')
  current=$(git -C "$root" branch --show-current 2>/dev/null)
  for b in $(git -C "$root" branch -vv | awk '/: gone]/ {print $1}'); do
    found=1
    if [ "$b" = "$current" ]; then
      echo "SKIP  $repo:$b is checked out — detach or switch off it, then re-run"
      continue
    fi
    if git -C "$root" branch -d "$b" >/dev/null 2>&1; then
      echo "DEL   $repo:$b (ancestor of ${default:-main})"
      continue
    fi
    # Not an ancestor: check for a merged PR (squash/rebase merge rewrites SHAs).
    pr=$(gh pr list --repo "$ORG/$repo" --head "$b" --state merged --json number --jq '.[0].number' 2>/dev/null)
    if [ -n "$pr" ]; then
      git -C "$root" branch -D "$b" >/dev/null \
        && echo "DEL   $repo:$b (merged via PR #$pr, non-ancestor)" \
        || echo "FAIL  $repo:$b delete failed"
    else
      echo "WARN  $repo:$b upstream gone but no merged PR — keeping (check manually)"
    fi
  done
  [ "$found" = 0 ] && echo "OK    $repo no stale branches"
}

protect_one() { # repo branch -> ruleset locking refs/heads/<branch>
  local repo="$1" branch="$2" name
  name="protect-$(printf '%s' "$branch" | tr '/ ' '--' | tr -cd '[:alnum:]_.-')"
  gh api -X POST "repos/$ORG/$repo/rulesets" --input - >/dev/null <<EOF \
    && echo "LOCK  $repo:$branch ruleset '$name'" \
    || { echo "FAIL  $repo:$branch (see stderr)"; return 1; }
{"name":"$name","target":"branch","enforcement":"active",
 "conditions":{"ref_name":{"include":["refs/heads/$branch"],"exclude":[]}},
 "rules":[{"type":"deletion"},{"type":"non_fast_forward"}]}
EOF
}

mode="${1:-check}"; shift || true
case "$mode" in
  --strict) STRICT=1 mode=apply; shift ;;
esac
[ "${1:-}" = "--strict" ] && { STRICT=1; shift; }

case "$mode" in
  check)
    fail=0
    for r in $(repos "$@"); do check_one "$r" || fail=1; done
    exit "$fail" ;;
  apply)
    fail=0
    for r in $(repos "$@"); do apply_one "$r" || fail=1; done
    exit "$fail" ;;
  create)
    name="${1:?usage: github-fleet.sh create <name> [--private]}"
    vis="--public"; [ "${2:-}" = "--private" ] && vis="--private"
    gh repo create "$ORG/$name" "$vis" || exit 1
    apply_one "$name" ;;
  sonar)
    fail=0
    for r in $(repos "$@"); do sonar_one "$r" || fail=1; done
    exit "$fail" ;;
  prune)
    if [ "$#" -gt 0 ]; then
      for d in "$@"; do prune_repo "$d"; done
    else
      prune_repo "$PWD"
    fi ;;
  protect)
    repo="${1:?usage: github-fleet.sh protect <repo> <branch>}"
    branch="${2:?usage: github-fleet.sh protect <repo> <branch>}"
    protect_one "$repo" "$branch" ;;
  *) echo "usage: github-fleet.sh check|apply [--strict]|create|sonar|prune|protect [targets...]" >&2; exit 2 ;;
esac
