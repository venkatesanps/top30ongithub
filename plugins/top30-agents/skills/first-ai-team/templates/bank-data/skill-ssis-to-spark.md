---
name: ssis-to-spark
description: Convert SSIS packages (.dtsx) to Apache Spark (Java or PySpark), Dataflow or dbt - inventory control flow and data flow, map each component to its target, keep row-level behaviour (lookups, error outputs, type conversion) and prove it with parity tests. Use when a legacy workflow is SSIS on SQL Server.
---

# SSIS to Spark

1. Inventory each package without running it (`dtexec` is blocked; read the XML):
   `grep -oE 'DTS:ObjectName="[^"]*"|DTS:ExecutableType="[^"]*"' pkg.dtsx | sort | uniq -c` for the
   control flow, and `grep -oE 'componentClassID="[^"]*"|name="[^"]*"' pkg.dtsx` inside
   `<pipeline>` for data-flow components. Also list connection managers, package and project
   parameters, variables and expressions (`grep -n 'DTS:Expression' pkg.dtsx`).
   Check: discovery.md has one row per executable and per data-flow component, with its line.
2. Map each component, writing the mapping into plan.md:

   | SSIS | Spark / GCP / dbt |
   |---|---|
   | OLE DB / ADO.NET source with SQL command | JDBC read with the same query, or the staged copy in the lake/warehouse |
   | Derived Column, Data Conversion | `withColumn` / `cast` with explicit precision; document SSIS type → target type |
   | Lookup (full cache) | broadcast join; **no-match output** → left anti join to a reject set, not dropped rows |
   | Conditional Split | `filter` per branch; the default output is the `otherwise` branch |
   | Merge Join / Union All / Sort | join / `unionByName` / sort only where a consumer needs order |
   | Aggregate | `groupBy().agg()`; check null-group handling |
   | Slowly Changing Dimension wizard | dbt snapshot or an explicit SCD2 MERGE |
   | Error output (redirect row) | reject table with the error reason, counted in reconciliation |
   | Execute SQL task | dbt model or migration script; stored procedures rewritten, not wrapped |
   | Foreach loop over files | partitioned read of the folder; idempotent by file name or date |
   | Package parameters, config | job arguments and environment config; no secrets in code |
   | SQL Agent / scheduler job | the target orchestrator definition, delivered through CI/CD |

3. Watch the semantics that change silently: SSIS string comparisons are case-sensitive in the
   data flow but the SQL Server collation usually isn't; `DT_NUMERIC` precision and rounding;
   `DT_DBTIMESTAMP` precision and time zone; empty string vs NULL; truncation warnings that SSIS
   ignored by configuration. Check: each one appears as a parity case.
4. Build per plan (data-engineer), tests first (test-engineer), local Spark (`local[*]`) on
   synthetic data. Check: parity tests pass and reject counts equal the legacy error outputs.
5. Reconcile row counts per output and per reject set, and control totals.

## When it fails

| Symptom | Fix |
|---|---|
| Script Task or Script Component with C# | Extract the code into discovery.md, rewrite the logic explicitly in the target, and give it its own parity cases |
| Package uses expressions to build SQL at run time | Record each parameter combination as a case; dynamic SQL is the commonest source of missed rules |
| Lookup row counts differ | Check cache mode and case/trim behaviour of the lookup key |
