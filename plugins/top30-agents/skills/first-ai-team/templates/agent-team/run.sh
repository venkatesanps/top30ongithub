#!/bin/bash
# Launch the team.
#   ./run.sh                      interactive session (agents, hooks and memory load automatically)
#   ./run.sh <playbook> "<input>" one playbook, headless, in auto mode
#   ./run.sh --dry-run ...        print the command instead of running it
cd "$(dirname "$0")" || exit 1
DRY=0
[ "${1:-}" = "--dry-run" ] && { DRY=1; shift; }
command -v claude >/dev/null || { echo "Install Claude Code first: https://code.claude.com/docs/en/setup" >&2; exit 1; }

if [ $# -eq 0 ]; then
  cmd=(claude)
else
  pb="playbooks/$1.md"
  [ -f "$pb" ] || { echo "No playbook $pb. Have: $(cd playbooks && for f in *.md; do printf '%s ' "${f%.md}"; done)" >&2; exit 1; }
  shift
  prompt="Run the playbook $pb for: ${*:-(see the playbook)}. Use the planner first and the reviewer last. Stop at the draft; don't publish or send anything."
  # -p (headless) doesn't pick a permission mode for you; auto lets the classifier approve safe steps.
  cmd=(claude -p "$prompt" --permission-mode auto)
fi
if [ "$DRY" -eq 1 ]; then printf '%q ' "${cmd[@]}"; echo; exit 0; fi
exec "${cmd[@]}"
