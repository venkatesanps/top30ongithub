# Playbook: migrate a pipeline

For: moving one ETL flow, package or mart to the target platform. Type: `pipeline`.

1. discovery → `discovery.md` with `## Lineage`.
2. planner → `plan.md` (`Type: pipeline`, slices, target design, parity, reconciliation, cutover,
   Rollback).
3. Person: confirm the plan, answer open questions, add the test commands to team.json `checks`
   (e.g. `dbt build --select state:modified+ --target ci`, `pytest -q tests/parity`); a control
   owner merges that.
4. Each slice: test-engineer pins behaviour (tests fail) → data-engineer makes them pass →
   `bash controls/checks.sh` passes.
5. reconciler → `reconciliation.md` ending `Result: PASS`.
6. reviewer → documenter records `review.md`. Fix and repeat until `Verdict: pass`.
7. risk-reviewer → documenter records `risk-review.md`.
8. documenter → change record, release notes, data dictionary, runbook.
9. Person: approvals, evidence, pull request. Deployment and scheduling go through the normal
   release process; this team never deploys or triggers jobs.

Done when: `python3 controls/verify.py evidence <ID>` prints COMPLETE and the CI gate passes.
