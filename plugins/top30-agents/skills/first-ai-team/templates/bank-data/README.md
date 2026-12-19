# [initiative name]: data engineering and insights AI team

A Claude Code project in which nine agents help a bank's data engineers and analysts move legacy
pipelines, marts and reports to a modern platform, under controls that risk and audit can
inspect. People decide, approve, deploy and publish. Agents discover, plan, test, build,
reconcile, review and document.

## Start a change

```bash
./run.sh --change CHG0012345 --new-branch                          # interactive, on ai/CHG0012345
./run.sh --change CHG0012345 assess "card risk data mart"          # headless playbook
./run.sh --change CHG0012345 migrate-pipeline "card txn daily load"
./run.sh --change CHG0012346 migrate-report "monthly delinquency report"
./run.sh --change CHG0012347 migrate-ssis "LoadMerchantDaily.dtsx"
./run.sh --change CHG0012348 build-streaming "authorization events to BigQuery"
```

Then, as a person: read the reviews, add your line to `changes/<ID>/approvals.md`, run
`python3 controls/verify.py evidence <ID>`, commit, push the branch and open a pull request.
The **AI controls** check on the pull request re-verifies everything.

## The team

| Agent | Does | Writes | Can't |
|---|---|---|---|
| discovery | legacy inventory, business rules, column lineage for CDEs | `changes/<ID>/discovery.md` | change anything else |
| planner | slices, target design, parity, reconciliation, cutover, rollback | `plan.md` | write SQL or tests |
| test-engineer | parity tests, data tests, contracts, synthetic seeds, first | `tests/`, `parity/`, `seeds/synthetic/`, `contracts/` | write models |
| data-engineer | models, Spark jobs, streaming pipelines, consumption APIs on the dev/ci target | `models/**/*.sql`, `spark/`, `streaming/`, `jobs/`, `schemas/`, `api/`, `pipelines/`, `sql/` | edit tests, metrics |
| insights-analyst | metric definitions, analytics rollups, reports (Power BI, Tableau), report parity | `metrics/`, `semantic/`, `rollups/`, `reports/`, `dashboards/` | write models or tests, publish |
| reconciler | counts, keyed diffs, control totals | `recon/`, `reconciliation.md` | change models |
| reviewer | logic, tests, SQL cost, security review | nothing (read-only) | edit |
| risk-reviewer | controls, lineage and evidence review | nothing (read-only) | edit |
| documenter | change record, verdicts, data dictionary, runbooks | `docs/`, change records | judge |

Skills: legacy-discovery, parity-testing, data-reconciliation, report-parity, ssis-to-spark,
streaming-parity, warehouse-performance-cost, card-acquiring-domain, evidence-pack, change-record.
Lessons from earlier migrations are in `docs/field-notes.md`; add yours there.

## Controls

| Control | Where | How it's enforced |
|---|---|---|
| Kill switch | `controls/STOP` (`./run.sh --kill "reason"`) | every tool call and prompt blocked while it exists |
| Change traceability | `--change <ID>`; pattern in `controls/policy.json` | edits, commands and MCP calls blocked without a valid ID |
| Segregation of duties | agent `tools:` lists; `write_ownership` in the policy | reviewers have no Edit/Write; builders can't write tests; the hook blocks writes outside an agent's paths |
| Maker-checker for people | `approvals.md`, `verify.py evidence` | a tech lead and the data owner approve; someone who ran agent sessions for the change can't |
| No production data platform | `blocked_commands`, deny rules | prod targets and connections (warehouse, BigQuery, Kafka, Teradata), GRANT/REVOKE, DROP SCHEMA, unloads and exports, bucket copies, cluster job submits, Kafka topic/ACL/offset changes, scheduler (Airflow, Autosys) triggers, SSIS execution, CI/CD triggers and report publishing blocked |
| Egress allowlist | `egress.allowed_hosts`, `mcp_allowed` | URLs in commands, WebFetch and MCP tools checked; web search off |
| Data protection | `.claude/hooks/scan.py` | prompts with card numbers, IDs or secrets held; files written are scanned; query output with such data logged as a data-exposure event |
| Protected files | `restricted_write`, deny rules | agents can't edit controls, hooks, CI, audit, team.json, profiles.yml, approvals or evidence |
| Audit trail | `audit/<session>.jsonl` | every decision hash-chained; `verify.py audit` detects edits, deletions, reordering |
| Definition of done | `controls/checks.sh` + team.json `checks` | Claude can't finish a turn until it passes (3 retries, then it stops and says so) |
| Evidence | `changes/<ID>/evidence/` | lineage, parity, reconciliation, report parity, reviews, approvals; hashes of every changed file; CI fails if anything changed after |
| Fail closed | `.claude/hooks/guard.sh` | missing python3, a broken policy or a crashed hook blocks instead of allowing |

Check the controls: `python3 <kit>/team_kit.py hook-test .` runs every hook with the JSON Claude
Code sends and checks each decision.

## Set up (once)

1. Fill `team.json` (or start from `--stack gcp-spark|aws-snowflake` and `--domain card-acquiring`): initiative, legacy and target stacks, `legacy.path` if the legacy code is in
   another folder (read-only), `critical_data_elements`, and `checks`, e.g.
   `{"name": "dbt build (ci)", "run": "dbt build --select state:modified+ --target ci --state target-prod"}`,
   `{"name": "parity", "run": "pytest -q tests/parity"}`, `{"name": "sql lint", "run": "sqlfluff lint models"}`.
2. Get a dev/ci warehouse role from the platform team: reads synthetic and masked schemas, writes
   only the team's dev schemas. Keep `profiles.yml` outside the repo.
3. Fill `memory/MEMORY.md` and `controls/ai-use-record.md` with your risk partner.
4. Replace the handles in `CODEOWNERS` and turn on "Require review from Code Owners".
5. Ask your Claude Code administrator to deploy managed settings based on
   `controls/managed-settings.example.json`.

## Limits

The controls make agent work traceable and hard to misuse by accident; they aren't a security
boundary against a determined insider who can edit the hooks locally. The real boundary for data
is the warehouse role: give the agents' sessions a role that can't reach production. The control
files are CODEOWNERS-protected, CI re-verifies the evidence, and organisation-wide rules belong in
managed settings.
