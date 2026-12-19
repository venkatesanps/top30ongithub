#!/bin/bash
# Stop: Claude may finish only when playbooks/checks.sh passes. Exit 2 sends it back with the
# failure on stderr; any other non-zero code would count as a broken hook and let it stop. Gives up
# after 3 failures in a row so an impossible check can't loop forever.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
[ -f playbooks/checks.sh ] || exit 0
key=$(pwd | cksum | cut -d' ' -f1)
tries="${TMPDIR:-/tmp}/agent-team-stop-$key"
log="${TMPDIR:-/tmp}/agent-team-stop-$key.log"
if bash playbooks/checks.sh >"$log" 2>&1 </dev/null; then rm -f "$tries"; exit 0; fi
n=$(( $(cat "$tries" 2>/dev/null || echo 0) + 1 )); echo "$n" >"$tries"
if [ "$n" -gt 3 ]; then
  rm -f "$tries"
  echo '{"systemMessage": "playbooks/checks.sh still fails after 3 tries; stopping. Read the output before using the result."}'
  exit 0
fi
{ echo "playbooks/checks.sh failed (try $n of 3):"; tail -n 40 "$log"; echo "Fix it, or say what is blocking you."; } >&2
echo "checks failed"
exit 2
