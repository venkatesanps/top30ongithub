# Playbook: release readiness

For: the last step before people approve.

1. `bash controls/checks.sh` passes.
2. risk-reviewer runs `python3 controls/verify.py evidence <ID> --skip-checks` and gives a verdict.
3. documenter: change record complete, every control event explained, rollback steps copied.
4. Person: two approvers sign `approvals.md` (roles from controls/policy.json); neither ran
   agent sessions for this change.
5. Person: `python3 controls/verify.py evidence <ID>`, commit, push the change branch, open the
   pull request; paste the audit chain heads into the ticket.

Done when: the evidence status is COMPLETE and the pull request's AI controls check passes.
