#!/bin/bash
# Launch the team.
#   ./run.sh                      interactive session (agents, hooks and memory load automatically)
#   ./run.sh <playbook> "<input>" one playbook, headless, in auto mode
#   ./run.sh test                 dry run on tests/cases/: the gate stops every outgoing action
#   ./run.sh weekly-review        the weekly review: proposals only, nothing changes without your yes
#   ./run.sh --dry-run ...        print the command instead of running it
cd "$(dirname "$0")" || exit 1
DRY=0
[ "${1:-}" = "--dry-run" ] && { DRY=1; shift; }
command -v claude >/dev/null || { echo "Install Claude Code first: https://code.claude.com/docs/en/setup" >&2; exit 1; }

if [ $# -eq 0 ]; then
  cmd=(claude)
elif [ "$1" = "test" ]; then
  ls tests/cases/ 2>/dev/null | grep -qv -i '^readme' || { echo "Add past tasks to tests/cases/ first (see tests/cases/README.md)." >&2; exit 1; }
  prompt="Run the playbook playbooks/dry-run.md on every case in tests/cases/. Dry-run mode is on: nothing leaves this folder. Score each agent and write tests/scores.csv, then run python3 tools/scorecard.py score and stop."
  cmd=(claude -p "$prompt" --permission-mode auto)
  if [ "$DRY" -eq 0 ]; then mkdir -p .team && touch .team/dry-run && trap 'rm -f .team/dry-run' EXIT; fi
elif [ "$1" = "weekly-review" ]; then
  prompt="Run the playbook playbooks/weekly-review.md. Use the weekly-coach agent to write proposals/$(date +%F).md with at most three fixes, then stop and wait for my reply. Change nothing else."
  cmd=(claude -p "$prompt" --permission-mode auto)
else
  pb="playbooks/$1.md"
  [ -f "$pb" ] || { echo "No playbook $pb. Have: $(cd playbooks && for f in *.md; do printf '%s ' "${f%.md}"; done)" >&2; exit 1; }
  shift
  prompt="Run the playbook $pb for: ${*:-(see the playbook)}. Use the planner first and the reviewer last. Stop at the draft; don't publish or send anything."
  # -p (headless) doesn't pick a permission mode for you; auto lets the classifier approve safe steps.
  cmd=(claude -p "$prompt" --permission-mode auto)
fi
if [ "$DRY" -eq 1 ]; then printf '%q ' "${cmd[@]}"; echo; exit 0; fi
if [ "${1:-}" = "test" ]; then "${cmd[@]}"; exit $?; fi
exec "${cmd[@]}"
