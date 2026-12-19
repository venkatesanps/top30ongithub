---
name: evidence-pack
description: Build and check the evidence pack for a change - required artifacts, approvals with maker-checker, audit chains, data scan, checks - with controls/verify.py. Use before asking for approval and before opening the pull request.
---

# Evidence pack

1. Check the artifacts exist: `ls changes/<ID>/`. Each required file for the change type is
   listed in controls/policy.json `evidence.types`.
2. Build it: `python3 controls/verify.py evidence <ID>`. Check: it prints `Status: COMPLETE`;
   otherwise the Missing list says what to do.
3. Approvals are added by people, not agents: lines like
   `Approved-by: Name <email> | role: tech-lead | date: 2026-01-31` in approvals.md. Someone
   who ran agent sessions for the change can't approve it.
4. After approvals, rebuild (step 2): the manifest records a hash of every artifact and changed
   file, so any later edit shows up in CI as stale evidence.
5. Copy the audit chain heads from `evidence/summary.md` into the change ticket.

## When it fails

| Symptom | Fix |
|---|---|
| "no audit records carry this change ID" | The work wasn't run with `./run.sh --change <ID>`; rerun the steps that way |
| "can't also approve it" | Maker-checker: a different person with that role approves |
| CI: "changed after the evidence was built" | Rebuild the evidence and commit it with the change |
