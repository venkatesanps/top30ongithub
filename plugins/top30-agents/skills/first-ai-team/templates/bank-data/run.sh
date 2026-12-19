#!/bin/bash
# Launch the data engineering and insights AI team for one change.
#   ./run.sh --change CHG0012345                       interactive session
#   ./run.sh --change CHG0012345 migrate-pipeline "card txn daily load"   one playbook, headless
#   ./run.sh --change CHG0012345 --new-branch ...      create ai/<change> first if on a protected branch
#   ./run.sh --kill "reason"                           engage the kill switch (blocks every tool call)
#   ./run.sh --dry-run ...                             print the command instead of running it
cd "$(dirname "$0")" || exit 1
DRY=0 NEWBRANCH=0 CHANGE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1; shift ;;
    --new-branch) NEWBRANCH=1; shift ;;
    --change) CHANGE="${2:-}"; shift 2 ;;
    --change=*) CHANGE="${1#--change=}"; shift ;;
    --kill) mkdir -p controls; printf '%s (by %s at %s)\n' "${2:-no reason given}" "$(git config user.email || echo "$USER")" "$(date -u +%FT%TZ)" > controls/STOP
            echo "Kill switch engaged: controls/STOP. A control owner removes it after review."; exit 0 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) break ;;
  esac
done
command -v python3 >/dev/null || { echo "python3 3.9+ is required by the controls." >&2; exit 1; }
[ "$DRY" -eq 1 ] || command -v claude >/dev/null || { echo "Install Claude Code first: https://code.claude.com/docs/en/setup" >&2; exit 1; }
[ -e controls/STOP ] && { echo "Kill switch engaged: $(cat controls/STOP)" >&2; exit 1; }

pattern=$(python3 -c 'import json;print(json.load(open("controls/policy.json"))["change_id_pattern"])') || exit 1
[ -n "$CHANGE" ] || { echo "A change ID is required: ./run.sh --change <ID> (pattern: $pattern)" >&2; exit 1; }
python3 -c 'import re,sys; sys.exit(0 if re.search(sys.argv[1], sys.argv[2]) else 1)' "$pattern" "$CHANGE" \
  || { echo "'$CHANGE' doesn't match the change ID pattern $pattern" >&2; exit 1; }

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
if [ -n "$branch" ] && python3 - "$branch" <<'PY'
import fnmatch, json, sys
sys.exit(0 if any(fnmatch.fnmatch(sys.argv[1], p) for p in json.load(open("controls/policy.json")).get("protected_branches", [])) else 1)
PY
then
  if [ "$NEWBRANCH" -eq 1 ] && [ "$DRY" -eq 1 ]; then
    echo "git switch -c ai/$CHANGE"
  elif [ "$NEWBRANCH" -eq 1 ]; then
    git switch -c "ai/$CHANGE" || exit 1
  else
    echo "On protected branch '$branch'. Run: git switch -c ai/$CHANGE   (or pass --new-branch)" >&2; exit 1
  fi
fi

if [ "$DRY" -eq 0 ]; then
  mkdir -p .team "changes/$CHANGE"
  echo "$CHANGE" > .team/current-change
  for f in plan approvals change-record; do
    [ -e "changes/$CHANGE/$f.md" ] || sed "s/\[change ID\]/$CHANGE/" "changes/TEMPLATE/$f.md" > "changes/$CHANGE/$f.md"
  done
fi
export TEAM_CHANGE_ID="$CHANGE"

read -r model turns budget mode < <(python3 - <<'PY'
import json
t = json.load(open("team.json")); h = t.get("headless", {})
print(t.get("model") or "-", h.get("max_turns", 60), h.get("max_budget_usd", 25), h.get("permission_mode", "acceptEdits"))
PY
)
common=(); [ "$model" != "-" ] && common+=(--model "$model")

if [ $# -eq 0 ]; then
  cmd=(claude -n "$CHANGE" "${common[@]}")
else
  pb="playbooks/$1.md"
  [ -f "$pb" ] || { echo "No playbook $pb. Have: $(cd playbooks && for f in *.md; do printf '%s ' "${f%.md}"; done)" >&2; exit 1; }
  shift
  prompt="Change $CHANGE. Run the playbook $pb for: ${*:-(see the playbook)}. Follow .claude/CLAUDE.md. Use the named agent for each step. Stop before approvals: never approve, merge, deploy or send anything."
  mkdir -p .team/runs
  out=".team/runs/$CHANGE-$(date -u +%Y%m%dT%H%M%SZ).json"
  cmd=(claude -p "$prompt" "${common[@]}" --permission-mode "$mode" --max-turns "$turns" --max-budget-usd "$budget" --output-format json)
fi
if [ "$DRY" -eq 1 ]; then printf '%q ' "${cmd[@]}"; echo; exit 0; fi
if [ -n "${out:-}" ]; then "${cmd[@]}" > "$out"; rc=$?; echo "Run output: $out"; exit $rc; fi
exec "${cmd[@]}"
