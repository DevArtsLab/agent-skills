#!/usr/bin/env bash
# DevArts Lab GitHub fleet hygiene: default-branch protection.
#
# Usage:
#   github-fleet.sh check [repo ...]          audit default-branch rulesets
#   github-fleet.sh apply [--strict] [repo..] apply the standard ruleset
#   github-fleet.sh create <name> [--private] create repo + apply ruleset
#   github-fleet.sh sonar [repo ...]          audit SonarCloud config files
#
# sonar mode: automatic analysis ignores sonar-project.properties and only
# honors .sonarcloud.properties at repo root. Repos with neither file are
# INFO (still analyzed, just unconfigured).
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
  *) echo "usage: github-fleet.sh check|apply [--strict]|create|sonar [repos...]" >&2; exit 2 ;;
esac
