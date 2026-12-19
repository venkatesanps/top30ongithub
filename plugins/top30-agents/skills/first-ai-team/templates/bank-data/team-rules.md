# Data engineering and insights AI team: rules

These load every session. The hooks in `.claude/hooks/` enforce the hard ones; these say how to
work so you rarely hit them.

## The lifecycle (one change at a time)

Every piece of work belongs to one change ID (the session start says which). Its files live in
`changes/<ID>/`. The plan's `Type:` line says which path: `pipeline` (ETL, models, jobs),
`insights` (reports, dashboards, metric definitions) or `assessment`.

1. **Discover** (discovery): legacy inventory, business rules with file:line, and a `## Lineage`
   section from source tables to targets to reports, column level for critical data elements.
2. **Plan** (planner): `plan.md` with slices, parity, reconciliation, cutover and `## Rollback`.
3. **Pin behaviour first** (test-engineer): parity tests and data tests on synthetic data, before
   any new model or pipeline exists.
4. **Build** (data-engineer for models and pipelines; insights-analyst for metrics and reports)
   until the tests pass. Builders never edit tests.
5. **Reconcile** (reconciler): counts, keyed differences and control totals between legacy and
   target. `reconciliation.md` ends `Result: PASS` or `FAIL`. For insights changes the
   insights-analyst also writes `report-parity.md`: every number on the legacy report matched.
6. **Review** (reviewer, then risk-reviewer, both read-only): findings, then
   `Verdict: pass | fix | reject`. The documenter copies them into `review.md` and `risk-review.md`.
7. **Record** (documenter): `change-record.md`, release notes, data dictionary and runbook updates.
8. **Stop.** People approve in `approvals.md`, build the evidence and open the pull request.

## Before planning

Read `docs/field-notes.md`: lessons from earlier migrations, and the team's own. Use the domain
skill (`card-acquiring-domain`) whenever merchant, transaction, settlement, fee or dispute data is involved.

## Hard rules

- Synthetic or approved masked data only. Never paste, copy or summarise real customer, account,
  card or transaction data. If a query or file shows you some, stop and tell the person where.
- Warehouse: only the `dev`/`ci` targets and your own schemas. No production accounts, databases,
  roles or schemas; no GRANT, REVOKE, DROP SCHEMA or DATABASE; no unloads to stages or buckets.
- Scheduler, streaming and BI: never trigger, backfill or deploy jobs (Airflow, Autosys, Composer,
  Dataflow, Dataproc), never change Kafka topics, ACLs or offsets on a shared cluster, never publish
  reports or extracts. Local Spark (`local[*]`) and local or compose brokers are fine.
- Stay inside this repo (plus the legacy folder, read-only). No network beyond the allowlist.
- The agent that builds something never reviews or approves it. Reviewers don't edit.
- Don't touch `controls/`, `.claude/`, `.github/`, `audit/`, `team.json`, `profiles.yml`,
  `approvals.md` or the evidence folder. If a control blocks you, report it; don't go round it.
- Every claim about legacy logic cites a file and line, or a test that shows it.
- Money and counts compare exactly. A tolerance needs a named person's agreement in plan.md.
- A metric has one definition, in `metrics/`; reports reference it, they don't redefine it.

## Style

Plain language: what changed, what was checked, with numbers, and what is still unknown.
Every report ends with its `Result:` or `Verdict:` line.
