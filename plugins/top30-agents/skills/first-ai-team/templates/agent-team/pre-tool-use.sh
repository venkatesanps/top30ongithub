#!/bin/bash
# PreToolUse (Bash, Edit, Write): exit 2 blocks the call and Claude reads stderr as the reason.
# 1. The approval gate (gate.py): outgoing actions need the person's APPROVE, once per request.
# 2. Hard blocks the deny rules in settings.json can't spell; no approval unlocks these.
input=$(cat)
here="$(dirname "$0")"
command -v python3 >/dev/null || { echo "Blocked: python3 is needed for the approval gate (failing closed)." >&2; exit 2; }
echo "$input" | python3 "$here/gate.py" || exit 2

echo "$input" | grep -Eq '"tool_name" *: *"Bash"' || exit 0
block() { echo "Blocked by .claude/hooks/pre-tool-use.sh: $1. Do it another way, or ask the person to run it themselves." >&2; exit 2; }
echo "$input" | grep -Eq 'rm +-[a-zA-Z]*r[a-zA-Z]*f? +(/|~|\$HOME)([" ]|$)' && block "recursive delete of / or home"
echo "$input" | grep -Eq '(curl|wget)[^|]*\|[[:space:]]*(ba|z)?sh'            && block "piping a download into a shell"
echo "$input" | grep -Eq 'git\b[^"|;&]*\bpush\b[^"|;&]*(--force|--mirror|\s-f(\s|"|$)|\s\+[^ "])' && block "force push"
exit 0
