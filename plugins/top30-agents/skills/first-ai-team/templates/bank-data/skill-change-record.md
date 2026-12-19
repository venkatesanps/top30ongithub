---
name: change-record
description: Write a change record an auditor can follow a year later - what, why, rules affected, test and reconciliation numbers, rollback, open items, and every control event. Use at the end of each change.
---

# Change record

1. Start from `changes/TEMPLATE/change-record.md`. Check: every heading is kept.
2. Numbers from the reports, not from memory: parity cases and passes, reconciliation counts
   and totals. Check: each number appears in parity-report.md or reconciliation.md.
3. Control events: `grep -h '"decision": "\(block\|data-exposure\|gave-up\)"' changes/<ID>/evidence/audit/*.jsonl`
   after the evidence is built. Each gets one line: what happened, why, what was done.
4. Rollback: copy the steps from plan.md and say whether they were rehearsed.
5. Check: `grep -nE "\[(TODO|TBD|fill in)\]" changes/<ID>/change-record.md` prints nothing.

## When it fails

| Symptom | Fix |
|---|---|
| Numbers disagree with reports | The reports win; fix the record |
| A control event can't be explained | Leave it listed as unexplained; the risk-reviewer decides |
