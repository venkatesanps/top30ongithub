# Playbook: migrate a report or dashboard

For: moving a legacy report, its metrics and its data to the target BI layer. Type: `insights`.

1. discovery → report inventory and lineage from each report field back to source columns.
2. planner → `plan.md` (`Type: insights`), including the consumers and the parallel-run period.
3. Person: the data owner confirms metric definitions and answers conflicts.
4. test-engineer → tests for the metrics' inputs and the report query (they fail).
5. data-engineer → any mart or model changes the report needs; insights-analyst → metric
   definitions in `metrics/`, the report query or workbook definition in `reports/`.
6. reconciler → `reconciliation.md` for the data underneath; insights-analyst →
   `report-parity.md` for every cell, both ending `Result: PASS`.
7. reviewer, risk-reviewer, documenter as in migrate-pipeline.
8. Person: approvals, evidence, pull request. A person publishes to the BI server after approval.

Done when: evidence is COMPLETE, including report parity, and the CI gate passes.
