# Playbook: migrate SSIS packages to Spark or cloud-native processing

For: SQL Server SSIS workflows moving to Apache Spark (Java or PySpark), Dataflow or dbt on the
target platform. Type: `pipeline`.

1. discovery: read the `.dtsx` files (never run them) with the `ssis-to-spark` skill: control
   flow, data-flow components, connection managers, parameters, expressions, script tasks, and
   the scheduler jobs that call them. Lineage for the critical data elements.
2. planner: the component mapping table in plan.md, target design (layers, partitioning,
   incremental strategy), reject handling for every error output, Rollback.
3. test-engineer: parity cases for each Lookup no-match, Conditional Split branch, type
   conversion and error output; synthetic inputs; tests fail first.
4. data-engineer: Spark jobs run locally (`local[*]`) or dbt models on the ci target until the
   tests pass. Scheduler definitions are written as code; nothing is submitted or scheduled.
5. reconciler: counts per output and per reject set, control totals.
6. reviewer (with the `warehouse-performance-cost` skill), risk-reviewer, documenter.
7. Person: approvals, evidence, pull request; deploy through CI/CD.

Done when: every SSIS component appears in the mapping, parity and reconciliation pass, and the
evidence is COMPLETE.
