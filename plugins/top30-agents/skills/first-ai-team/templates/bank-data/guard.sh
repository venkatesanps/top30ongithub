#!/bin/bash
# Runs one control hook (guard.py) and fails closed. For a hook, exit 2 blocks or sends Claude back
# with stderr; any other non-zero exit counts as a broken hook and lets the action through. So if
# python3 is missing or guard.py crashes on an event that should block, this turns it into exit 2.
# The stop retry cap (3 tries) lives in guard.py.
ev="${1:?usage: guard.sh <event>}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "$ev" in pre-tool-use|user-prompt-submit) blocking=1 ;; *) blocking=0 ;; esac
if ! command -v python3 >/dev/null 2>&1; then
  if [ "$blocking" = 1 ]; then
    echo "AI controls need python3 on PATH and it isn't there; failing closed. Install python3 3.9+." >&2
    exit 2
  fi
  exit 0
fi
python3 "$here/guard.py" "$ev"
rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 2 ] && [ "$blocking" = 1 ]; then
  echo "AI control hook error (exit $rc); failing closed. Check: python3 .claude/hooks/guard.py selftest" >&2
  exit 2
fi
exit "$rc"
