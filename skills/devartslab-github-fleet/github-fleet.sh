#!/usr/bin/env bash
# GitHub fleet hygiene for the lab org. Policy and mode details: SKILL.md (same dir).
#
#   github-fleet.sh check [repo ...]          audit default-branch rulesets
#   github-fleet.sh apply [--strict] [repo..] apply the standard ruleset
#   github-fleet.sh create <name> [--private] create repo + apply ruleset
#   github-fleet.sh sonar [repo ...]          audit SonarCloud config files
#   github-fleet.sh prune <branch>...         delete named merged branches, sudo-gated
#   github-fleet.sh protect <repo> <branch>   lock a branch vs deletion/force-push
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd "$SCRIPT_DIR/../../.." && pwd)"
if [[ -f "$WORKSPACE_DIR/scripts/lab.conf" ]]; then . "$WORKSPACE_DIR/scripts/lab.conf"; fi
ORG="${ORG:-$([[ -n "${LAB_NAME:-}" ]] && python3 "$WORKSPACE_DIR/scripts/identity/resolve.py" value github.org --workspace "$WORKSPACE_DIR" --lab-name "$LAB_NAME" 2>/dev/null || true)}"
[[ -n "$ORG" ]] || { echo "github-fleet: target org unresolved; set ORG or provide an identity manifest" >&2; exit 2; }
RULESET_NAME="default-branch-protection"
REQUIRED_APPROVING_REVIEW_COUNT="${REQUIRED_APPROVING_REVIEW_COUNT:-1}"
approval_gate_default=true
[[ "$REQUIRED_APPROVING_REVIEW_COUNT" = 0 ]] && approval_gate_default=false
REQUIRE_LAST_PUSH_APPROVAL="${REQUIRE_LAST_PUSH_APPROVAL:-$approval_gate_default}"
REQUIRE_EXTRA_APPROVAL_FOR_UNATTRIBUTED_CHANGES="${REQUIRE_EXTRA_APPROVAL_FOR_UNATTRIBUTED_CHANGES:-$approval_gate_default}"
REQUIRED_REVIEW_THREAD_RESOLUTION="${REQUIRED_REVIEW_THREAD_RESOLUTION:-true}"
case "$REQUIRED_APPROVING_REVIEW_COUNT" in
  0|1|2|3|4|5|6) ;;
  *) echo "github-fleet: REQUIRED_APPROVING_REVIEW_COUNT must be 0-6" >&2; exit 2 ;;
esac
for flag in REQUIRE_LAST_PUSH_APPROVAL REQUIRE_EXTRA_APPROVAL_FOR_UNATTRIBUTED_CHANGES REQUIRED_REVIEW_THREAD_RESOLUTION; do
  case "${!flag}" in
    true|false) ;;
    *) echo "github-fleet: $flag must be true or false" >&2; exit 2 ;;
  esac
done

sonar_bound() { # repo -> 0 check observed, 1 not observed, 2 gh api failed
  local repo="$1" shas sha total
  if ! shas=$(gh api "repos/$ORG/$repo/pulls?state=all&per_page=5" --jq '.[].head.sha' 2>/dev/null); then
    return 2
  fi
  for sha in $shas; do
    if ! total=$(gh api "repos/$ORG/$repo/commits/$sha/check-runs?check_name=SonarCloud%20Code%20Analysis" \
        --jq '.total_count' 2>&1); then
      # fork-PR and stale head SHAs 404/422 on the base repo; skip them
      case "$total" in
        *404*|*422*) continue ;;
        *) return 2 ;;
      esac
    fi
    if printf '%s\n' "$total" | grep -qE '^[1-9]'; then
      return 0
    fi
  done
  return 1
}

ruleset_json() {
  local repo="$1" actors="" checks='[{"context":"test"}]'
  [[ -n "${APP_ACTOR_ID:-}" ]] && actors='{"actor_id":'"$APP_ACTOR_ID"',"actor_type":"Integration","bypass_mode":"pull_request"}'
  [[ -n "${OWNER_ACTOR_ID:-}" ]] && actors="${actors:+$actors,}{\"actor_id\":$OWNER_ACTOR_ID,\"actor_type\":\"User\",\"bypass_mode\":\"pull_request\"}"
  local sonar
  sonar_bound "$repo"; sonar=$?
  case "$sonar" in
    0)
      checks='[{"context":"test"},{"context":"SonarCloud Code Analysis"}]'
      echo "INFO  $repo sonar check observed; requiring it" >&2 ;;
    1)
      echo "INFO  $repo no sonar check observed; test only" >&2 ;;
    *)
      echo "FAIL  $repo sonar check state unverifiable (gh api failed); ruleset left unchanged" >&2
      return 1 ;;
  esac
  cat <<EOF
{"name":"$RULESET_NAME","target":"branch","enforcement":"active",
 "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},
 "rules":[{"type":"deletion"},{"type":"non_fast_forward"},
  {"type":"pull_request","parameters":{"required_approving_review_count":$REQUIRED_APPROVING_REVIEW_COUNT,"dismiss_stale_reviews_on_push":true,"required_reviewers":[],"require_code_owner_review":false,"dismissal_restriction":{"enabled":false,"allowed_actors":[]},"require_last_push_approval":$REQUIRE_LAST_PUSH_APPROVAL,"required_review_thread_resolution":$REQUIRED_REVIEW_THREAD_RESOLUTION,"require_extra_approval_for_unattributed_changes":$REQUIRE_EXTRA_APPROVAL_FOR_UNATTRIBUTED_CHANGES,"allowed_merge_methods":["merge"]}},
  {"type":"required_status_checks","parameters":{"required_status_checks":$checks,"strict_required_status_checks_policy":false,"do_not_enforce_on_create":false}}],
 "bypass_actors":[$actors]}
EOF
}

repos() {
  if [[ "$#" -gt 0 ]]; then printf '%s\n' "$@"; else
    gh repo list "$ORG" --limit 100 --json name,isFork,isArchived \
      --jq '.[] | select(.isFork | not) | select(.isArchived | not) | .name'
  fi
}

ruleset_id() { # -> numeric id of our ruleset on $1, or empty
  local id
  id=$(gh api "repos/$ORG/$1/rulesets" --jq ".[] | select(.name==\"$RULESET_NAME\") | .id" 2>/dev/null)
  case "$id" in ''|*[!0-9]*) echo "" ;; *) echo "$id" ;; esac
}

is_private() {
  [[ "$(gh repo view "$ORG/$1" --json visibility --jq '.visibility' 2>/dev/null)" = "PRIVATE" ]]
}

check_one() {
  local repo="$1" id
  if is_private "$repo"; then
    echo "SKIP  $repo private (rulesets inactive on free plan)"
    return 0
  fi
  id=$(ruleset_id "$repo")
  if [[ -n "$id" ]]; then
    local enforcement rules
    enforcement=$(gh api "repos/$ORG/$repo/rulesets/$id" --jq '.enforcement' 2>/dev/null)
    rules=$(gh api "repos/$ORG/$repo/rulesets/$id" --jq '.rules[].type' 2>/dev/null)
    if [[ -z "$rules" ]]; then
      echo "FAIL  $repo could not verify ruleset rules"
      return 1
    fi
    if ! printf '%s\n' "$rules" | grep -qx 'pull_request'; then
      echo "FAIL  $repo ruleset lacks pull_request"
      return 1
    fi
    local drift
    drift=$(gh api "repos/$ORG/$repo/rulesets/$id" --jq '
      ([.rules[] | select(.type == "pull_request") | .parameters // {}] | .[0] // {}) as $p |
      [
        (if ($p.required_approving_review_count // -1) != '"$REQUIRED_APPROVING_REVIEW_COUNT"' then "approving-review-count" else empty end),
        (if ($p.require_last_push_approval // false) != '"$REQUIRE_LAST_PUSH_APPROVAL"' then "last-push-approval" else empty end),
        (if ($p.required_review_thread_resolution // false) != '"$REQUIRED_REVIEW_THREAD_RESOLUTION"' then "review-thread-resolution" else empty end),
        (if ($p.require_extra_approval_for_unattributed_changes // false) != '"$REQUIRE_EXTRA_APPROVAL_FOR_UNATTRIBUTED_CHANGES"' then "unattributed-changes-approval" else empty end),
        (if (($p.allowed_merge_methods // []) | sort) != ["merge"] then "merge-methods" else empty end)
      ] | join(" ")' 2>/dev/null) || {
      echo "FAIL  $repo could not verify ruleset parameters"
      return 1
    }
    if [[ -n "$drift" ]]; then
      echo "FAIL  $repo ruleset parameter drift: $drift"
      return 1
    fi
    [[ "$enforcement" = "active" ]] && echo "PASS  $repo" || echo "WARN  $repo ruleset exists but enforcement=$enforcement"
    writeback_audit "$repo" "$rules"
    return 0
  else
    echo "FAIL  $repo no $RULESET_NAME ruleset"
    return 1
  fi
}

writeback_audit() { # repo rules -> warn on write-back workflows broken/ungated under a strict ruleset
  local repo="$1" rules="$2" files f c merges=0
  files=$(gh api "repos/$ORG/$repo/contents/.github/workflows" \
    --jq '.[] | select(.name | test("\\.ya?ml$")) | .name' 2>/dev/null)
  while IFS= read -r f; do
    [[ -z "$f" ]] && continue
    c=$(gh api "repos/$ORG/$repo/contents/.github/workflows/$f" --jq '.content' 2>/dev/null | base64 -d 2>/dev/null)
    printf '%s' "$c" | grep -q 'git push' || continue
    if printf '%s' "$c" | grep -q 'gh pr merge'; then
      merges=1
      if printf '%s' "$c" | grep -qE 'gh pr merge .*(--squash|--rebase)'; then
        echo "WARN  $repo $f: gh pr merge --squash/--rebase rejected on merge-only repos; use --merge"
      fi
      if printf '%s' "$c" | grep -q 'pull_request_review' \
        && printf '%s' "$c" | grep -q 'gh pr merge .*--auto'; then
        echo "WARN  $repo $f: approval-triggered merge queues auto-merge; use synchronous merge with --match-head-commit"
      elif ! printf '%s' "$c" | grep -q 'gh pr merge .*--auto' \
        && ! printf '%s' "$c" | grep -q 'gh pr merge .*--match-head-commit'; then
        echo "WARN  $repo $f: merges PR instantly without an expected head; use --match-head-commit"
      fi
    elif ! printf '%s' "$c" | grep -qE 'gh pr create|create-pull-request'; then
      echo "WARN  $repo $f: direct git push to default; strict ruleset rejects it (GH013)"
    fi
  done <<< "$files"
  [[ "$merges" = 1 ]] && ! printf '%s\n' "$rules" | grep -qx 'required_status_checks' \
    && echo "WARN  $repo: PR merges not gated on checks; add required_status_checks to the ruleset"
  return 0
}

apply_one() {
  local repo="$1" id
  gh api -X PATCH "repos/$ORG/$repo" \
    -F delete_branch_on_merge=true -F allow_auto_merge=true \
    -F allow_merge_commit=true -F allow_squash_merge=false -F allow_rebase_merge=false >/dev/null \
    || echo "WARN  $repo repo settings patch failed"
  if is_private "$repo"; then
    echo "SKIP  $repo private (rulesets inactive on free plan)"
    return 0
  fi
  id=$(ruleset_id "$repo")
  local body
  body=$(ruleset_json "$repo") || return 1
  if [[ -n "$id" ]]; then
    gh api -X PUT "repos/$ORG/$repo/rulesets/$id" --input - <<<"$body" >/dev/null \
      && echo "UPD   $repo" || echo "FAIL  $repo update failed"
  else
    gh api -X POST "repos/$ORG/$repo/rulesets" --input - <<<"$body" >/dev/null 2>/tmp/ghfleet.err \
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
    echo "INFO  $repo no sonar config (analyzed with defaults)"
  fi
}

sudo_auth="" # empty = untried, then 0/1; cached for the run

human_gate() {
  # sudo is the interactive auth check only; git never runs under it.
  [[ -n "$sudo_auth" ]] && return "$sudo_auth"
  sudo -k
  if sudo -v; then sudo_auth=0; else sudo_auth=1; fi
  return "$sudo_auth"
}

prune_branches() { # branch... -> delete merged local branches in this repo
  local root b default current tip short sha cand match pr_shas denied=0
  root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "WARN  not a git repo"; return 0; }
  git -C "$root" fetch origin >/dev/null 2>&1 \
    || echo "WARN  git fetch origin failed; continuing with existing refs"
  default=$(git -C "$root" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||')
  if [[ -z "$default" ]]; then
    for cand in main master; do
      if git -C "$root" show-ref --verify --quiet "refs/remotes/origin/$cand" \
        || git -C "$root" show-ref --verify --quiet "refs/heads/$cand"; then
        default=$cand
        break
      fi
    done
  fi
  current=$(git -C "$root" branch --show-current 2>/dev/null)
  for b in "$@"; do
    if ! git -C "$root" show-ref --verify --quiet "refs/heads/$b"; then
      echo "WARN  $b: no such local branch"
      continue
    fi
    if [[ "$b" = "$current" ]]; then
      echo "SKIP  $b: checked out"
      continue
    fi
    if [[ -n "$default" ]] && [[ "$b" = "$default" ]]; then
      echo "SKIP  $b: default branch"
      continue
    fi
    tip=$(git -C "$root" rev-parse "refs/heads/$b")
    short=$(git -C "$root" rev-parse --short "$tip")
    if [[ -n "$default" ]] \
      && git -C "$root" merge-base --is-ancestor "$tip" "origin/$default" 2>/dev/null; then
      # branch -d only checks against HEAD; ancestry vs origin/<default> is verified above.
      if ! human_gate; then
        echo "DENIED $b (needs human: sudo password)"
        denied=1
      elif git -C "$root" branch -d "$b" >/dev/null 2>&1 \
        || git -C "$root" branch -D "$b" >/dev/null 2>&1; then
        echo "DEL   $b (was $short)"
      else
        echo "WARN  $b: could not delete, kept"
      fi
      continue
    fi
    pr_shas=$(gh pr list --state merged --head "$b" --json headRefOid \
      --jq '.[].headRefOid' 2>/dev/null)
    match=0
    while IFS= read -r sha; do
      [[ "$sha" = "$tip" ]] && { match=1; break; }
    done <<< "$pr_shas"
    if [[ "$match" = 1 ]]; then
      if ! human_gate; then
        echo "DENIED $b (needs human: sudo password)"
        denied=1
      elif git -C "$root" branch -D "$b" >/dev/null 2>&1; then
        echo "DEL   $b (was $short)"
      else
        echo "WARN  $b: could not delete, kept"
      fi
    else
      echo "WARN  $b: not merged (or has commits beyond the merged PR), kept"
    fi
  done
  return "$denied"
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
  --strict) mode=apply; shift ;;
esac
[[ "${1:-}" = "--strict" ]] && shift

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
    vis="--public"; [[ "${2:-}" = "--private" ]] && vis="--private"
    gh repo create "$ORG/$name" "$vis" || exit 1
    apply_one "$name" ;;
  sonar)
    fail=0
    for r in $(repos "$@"); do sonar_one "$r" || fail=1; done
    exit "$fail" ;;
  prune)
    if [[ "$#" -eq 0 ]]; then
      echo "usage: github-fleet.sh prune <branch> [<branch> ...]" >&2
      exit 2
    fi
    for b in "$@"; do
      case "$b" in
        *\**|*\?*|*\[*)
          echo "github-fleet.sh prune: '$b' is a pattern; name branches literally" >&2
          exit 2 ;;
      esac
    done
    prune_branches "$@" ;;
  protect)
    repo="${1:?usage: github-fleet.sh protect <repo> <branch>}"
    branch="${2:?usage: github-fleet.sh protect <repo> <branch>}"
    protect_one "$repo" "$branch" ;;
  *) echo "usage: github-fleet.sh check|apply [--strict]|create|sonar|prune|protect [targets...]" >&2; exit 2 ;;
esac
