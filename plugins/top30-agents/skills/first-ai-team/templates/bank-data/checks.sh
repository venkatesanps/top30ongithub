#!/bin/bash
# The stop gate: Claude may finish a turn only when this passes (the Stop hook runs it, max 3 retries).
# Owned by the control owners (CODEOWNERS). Teams add their own test commands in team.json "checks",
# not here. Exit 1 on any failure.
cd "$(dirname "$0")/.." || exit 1
fail=0
check() { if ( eval "$2" ) >/tmp/team-check.$$ 2>&1; then echo "ok   $1"; else echo "FAIL $1"; sed 's/^/     /' /tmp/team-check.$$ | tail -n 15; fail=1; fi; }

check "control policy is valid JSON"            'python3 -m json.tool controls/policy.json >/dev/null'
check "kill switch is not engaged"              '[ ! -e controls/STOP ]'
check "audit trail verifies"                     'python3 controls/verify.py audit --quiet'
check "no card numbers, IDs or secrets in changed files" 'python3 controls/verify.py scan-changes --quiet'

chg="${TEAM_CHANGE_ID:-$(cat .team/current-change 2>/dev/null)}"
if [ -n "$chg" ] && [ -d "changes/$chg" ]; then
  check "no placeholders left in changes/$chg" '! grep -rnE "\[(TODO|TBD|fill in)\]" "changes/$chg" --include=*.md --exclude-dir=evidence'
  check "reports end with Result or Verdict lines" '( for f in "changes/$chg"/parity-report.md "changes/$chg"/reconciliation.md; do [ -e "$f" ] || continue; grep -qE "^Result: (PASS|FAIL)" "$f" || { echo "$f has no Result: PASS|FAIL line"; exit 1; }; done )'
fi

check "team checks from team.json pass"         'python3 controls/verify.py team-checks'
rm -f /tmp/team-check.$$
exit $fail
