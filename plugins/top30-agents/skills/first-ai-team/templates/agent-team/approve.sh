#!/bin/bash
# The person's side of the approval gate. Agents are blocked from running this.
#   ./approve.sh                     list requests waiting for you
#   ./approve.sh REQ-3               approve REQ-3 (its command may run once)
#   ./approve.sh REQ-3 edit "note"   send it back with what to change
#   ./approve.sh REQ-3 skip "why"    drop it
cd "$(dirname "$0")" || exit 1
R=approvals/requests.md D=approvals/decisions.md
[ -f "$R" ] || { echo "No $R yet." >&2; exit 1; }
if [ $# -eq 0 ]; then
  python3 - "$R" "$D" <<'PY'
import re, sys
reqs, cur = {}, None
for line in open(sys.argv[1]):
    m = re.match(r"^##\s+(REQ-\d+)\s*$", line.strip())
    if m:
        cur = reqs.setdefault(m.group(1), [])
    elif cur is not None and re.match(r"^[A-Z][A-Z ]+:", line.strip()):
        cur.append(line.rstrip())
done = set()
try:
    for line in open(sys.argv[2]):
        m = re.match(r"^[-*]?\s*(REQ-\d+)\s+(APPROVE|EDIT|SKIP)\b", line.strip())
        if m:
            done.add(m.group(1))
except OSError:
    pass
waiting = [r for r in reqs if r not in done]
if not waiting:
    print("Nothing is waiting for you.")
for r in waiting:
    print(f"\n{r}")
    for l in reqs[r]:
        print("  " + l)
print("\nReply with ./approve.sh REQ-n, or add: edit \"what to change\" | skip \"why\"")
PY
  exit 0
fi
id="$1"; verdict="$(echo "${2:-approve}" | tr '[:lower:]' '[:upper:]')"; note="${3:-}"
[[ "$id" =~ ^REQ-[0-9]+$ ]] || { echo "Request ids look like REQ-3." >&2; exit 2; }
[[ "$verdict" =~ ^(APPROVE|EDIT|SKIP)$ ]] || { echo "Use approve, edit or skip." >&2; exit 2; }
grep -Eq "^##[[:space:]]+$id[[:space:]]*$" "$R" || { echo "$id isn't in $R." >&2; exit 2; }
[ "$verdict" != APPROVE ] && [ -z "$note" ] && { echo "Say why: ./approve.sh $id ${2} \"note\"" >&2; exit 2; }
echo "- $id $verdict $(date '+%Y-%m-%d %H:%M') ${note}" >> "$D"
echo "$id: $verdict recorded in $D"
