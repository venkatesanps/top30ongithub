#!/bin/bash
# Stop hook: Claude may finish only when scripts/check.sh passes.
# Goes to .claude/hooks/on-stop.sh; wired up in .claude/settings.json (see settings.repo.json).
#
# Exit 0 = let Claude stop. Exit 2 = send Claude back with stderr as the reason.
# Any other exit code counts as a broken hook and Claude just stops, so test failures are
# turned into exit 2 here. After MAX_TRIES failures in a row it gives up and lets Claude
# stop with a warning, so a check that can never pass doesn't burn hours.

MAX_TRIES=3

# Locally, hooks run outside the sandbox and the tests could reach everything on the machine.
# Only gate cloud sessions; remove this line if you want the gate locally too.
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0

cd "${CLAUDE_PROJECT_DIR:?}" || { echo "on-stop.sh: project dir missing" >&2; exit 2; }

key=$(printf '%s' "$CLAUDE_PROJECT_DIR" | cksum | cut -d' ' -f1)
tries_file="${TMPDIR:-/tmp}/claude-check-tries-$key"
log_file="${TMPDIR:-/tmp}/claude-check-$key.log"

if bash scripts/check.sh >"$log_file" 2>&1 </dev/null; then
  rm -f "$tries_file"
  exit 0
fi

failures=$(( $(cat "$tries_file" 2>/dev/null || echo 0) + 1 ))
echo "$failures" >"$tries_file"

if [ "$failures" -gt "$MAX_TRIES" ]; then
  rm -f "$tries_file"
  printf '{"systemMessage": "scripts/check.sh still fails after %s tries; stopping anyway. Check the PR before merging."}\n' "$MAX_TRIES"
  exit 0
fi

{
  echo "scripts/check.sh failed (try $failures of $MAX_TRIES). Last lines:"
  tail -n 80 "$log_file" | tail -c 8000
  echo "Fix the cause. If a check is wrong or something you need is unreachable, stop and say what is blocking you instead of working around it."
} >&2
echo "checks failed"
exit 2
