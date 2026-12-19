---
name: warehouse-performance-cost
description: Check a BigQuery or Snowflake change for cost and performance before review - bytes or credits per run, partition and cluster pruning, incremental windows, join fan-out - using dry runs and query history on the dev/ci project. Use for every new or changed model, rollup or report query.
---

# Warehouse performance and cost

1. Estimate before running. BigQuery: `bq query --dry_run --use_legacy_sql=false "$(cat q.sql)"`
   prints bytes processed. Snowflake: `EXPLAIN USING TEXT <query>` shows partitions scanned vs total.
   Check: the estimate is written next to the model in the change notes.
2. Pruning. BigQuery tables over a few GB are partitioned (usually by business or event date)
   and clustered by the common filter and join keys (e.g. merchant id); large fact tables set
   `require_partition_filter`. Snowflake: clustering only where pruning is poor and the table is
   large. Check: the query filters on the partition column with a literal or parameter, not a
   function of it.
3. Incremental models read a bounded window (`where event_date >= <last run - late-arrival days>`),
   never the full history, and MERGE on the business key. Check: a second run with no new data
   changes nothing.
4. Joins: check grain before joining; a many-to-many join that "works" multiplies money.
   Check: row count of the result equals the driving table's for lookups.
5. After a ci run, read actual cost: BigQuery
   `select total_bytes_processed, total_slot_ms from region-<r>.INFORMATION_SCHEMA.JOBS where job_id = ...`;
   Snowflake `QUERY_HISTORY` for bytes scanned and partitions. Record it in the change record.

## When it fails

| Symptom | Fix |
|---|---|
| Dry run scans the whole table | The partition filter is wrapped in a function or comes from a subquery; push a literal or parameter |
| Rollup is slow and expensive every refresh | Materialise it incrementally, or as a materialized view if the engine supports the shape |
| Concurrent updates to a status table serialise | Cloud warehouses lock at table or partition level, not row level: write append-only status events and derive current state with a view or MERGE |
