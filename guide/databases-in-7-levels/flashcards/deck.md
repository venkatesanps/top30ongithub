# Databases in 7 levels

Tables, indexes, transactions, concurrency, storage, scaling and picking an engine, with Postgres, MySQL, Oracle, SQL Server, Snowflake and BigQuery differences.

1. **What does a primary key guarantee?**
   - Each row is named exactly once: no two rows share the key, and it's never NULL (where the engine enforces it).
   - _tags: l1; source: Databases in 7 levels guide_
2. **INNER JOIN vs LEFT JOIN: what's the difference?**
   - INNER keeps only rows that match on both sides. LEFT keeps every row of the left table and fills the missing right side with NULL.
   - _tags: l1; source: Databases in 7 levels guide_
3. **Which engines don't enforce PRIMARY KEY, UNIQUE or FOREIGN KEY on ordinary tables?**
   - Snowflake standard tables and BigQuery (keys must be declared NOT ENFORCED). Both still enforce NOT NULL.
   - _tags: l1, snowflake, bigquery; source: Databases in 7 levels guide_
4. **How do you keep keys honest in a warehouse that won't enforce them?**
   - Test in the pipeline: uniqueness, not-null and relationship tests after each load (dbt tests or GROUP BY key HAVING count(*) > 1), and load with idempotent MERGEs.
   - _tags: l1, warehouse; source: Databases in 7 levels guide_
5. **Which Snowflake table type enforces primary and foreign keys?**
   - Hybrid tables: they enforce PRIMARY KEY (required), UNIQUE, FOREIGN KEY and CHECK. Standard tables don't enforce key constraints.
   - _tags: l1, snowflake; source: Databases in 7 levels guide_
6. **What's the catch with foreign keys in SQLite?**
   - They're off by default; each connection must run PRAGMA foreign_keys = ON, outside a transaction.
   - _tags: l1, sqlite; source: Databases in 7 levels guide_
7. **Since which MySQL version are CHECK constraints enforced?**
   - MySQL 8.0.16. Older versions parsed CHECK and ignored it.
   - _tags: l1, mysql; source: Databases in 7 levels guide_
8. **What does a B-tree index save you?**
   - A full scan: it keeps the column's values sorted with pointers to rows, so a lookup reads a handful of pages instead of the whole table.
   - _tags: l2; source: Databases in 7 levels guide_
9. **State the leftmost-prefix rule for composite indexes.**
   - An index on (a, b) serves filters on a, or a then b, but not b alone. Put the equality column first and the range or sort column second.
   - _tags: l2; source: Databases in 7 levels guide_
10. **Why does WHERE lower(email) = :x ignore an index on email?**
   - The index is sorted by email, not lower(email). Index the expression itself, or store a normalized column.
   - _tags: l2; source: Databases in 7 levels guide_
11. **What's the cost of adding an index?**
   - Every insert, update and delete must maintain it, and it takes storage. Index for the queries you actually run.
   - _tags: l2; source: Databases in 7 levels guide_
12. **Is a sequential scan always a missing index?**
   - No. When a filter matches a large share of rows, or the table is small, a full scan is cheaper and the planner picks it on purpose.
   - _tags: l2, correction; source: Databases in 7 levels guide_
13. **What is a covering index?**
   - An index that holds every column the query needs, so the engine answers from the index alone without visiting the table.
   - _tags: l2; source: Databases in 7 levels guide_
14. **How do Snowflake and BigQuery find rows without B-tree indexes?**
   - Pruning: they keep min/max metadata per storage block and skip blocks that can't match. You tune data layout (partitioning, clustering), not indexes.
   - _tags: l2, warehouse; source: Databases in 7 levels guide_
15. **How do you read a query plan in Postgres, Oracle and Snowflake?**
   - Postgres: EXPLAIN (ANALYZE, BUFFERS). Oracle: EXPLAIN PLAN FOR, then DBMS_XPLAN.DISPLAY. Snowflake: EXPLAIN or the Query Profile's partitions scanned vs total.
   - _tags: l2, plans; source: Databases in 7 levels guide_
16. **How does SQL Server index an expression like LOWER(email)?**
   - Add a computed column AS LOWER(email) and index it. Its default collations are case-insensitive, so it's often unnecessary.
   - _tags: l2, sqlserver; source: Databases in 7 levels guide_
17. **What are BigQuery's main tools for cutting bytes scanned?**
   - Partitioning (one column) and clustering (up to four columns); search and vector indexes for special lookups. A dry run shows bytes before you pay.
   - _tags: l2, bigquery; source: Databases in 7 levels guide_
18. **What do the four letters of ACID promise?**
   - Atomic: all or nothing. Consistent: constraints hold after commit. Isolated: no half-done work seen. Durable: committed changes survive a crash.
   - _tags: l3; source: Databases in 7 levels guide_
19. **A transfer debits A, then the process dies before crediting B. What does atomicity give you?**
   - The whole transaction rolls back: A isn't debited.
   - _tags: l3; source: Databases in 7 levels guide_
20. **What happens to a Snowflake transaction when DDL runs in the middle of it?**
   - DDL runs as its own transaction, so it commits what came before it. Keep DDL out of multi-statement transactions.
   - _tags: l3, snowflake; source: Databases in 7 levels guide_
21. **What isolation do BigQuery multi-statement transactions use?**
   - Snapshot isolation; a DML statement inside one locks the table for writes.
   - _tags: l3, bigquery; source: Databases in 7 levels guide_
22. **What is a lost update?**
   - Two transactions read the same value, both compute from it, and the second write overwrites the first: e.g., two orders for the last item.
   - _tags: l4; source: Databases in 7 levels guide_
23. **What's the simplest fix for read-then-write stock bugs?**
   - One atomic statement: UPDATE items SET stock = stock - 1 WHERE id = :id AND stock > 0, then check rows affected (0 means sold out).
   - _tags: l4; source: Databases in 7 levels guide_
24. **How does optimistic concurrency work?**
   - Keep a version column and update WHERE version = :seen, bumping it. Zero rows affected means someone else changed it: re-read and retry.
   - _tags: l4; source: Databases in 7 levels guide_
25. **What is pessimistic locking?**
   - Lock the row when you read it (SELECT ... FOR UPDATE), so others wait until you commit.
   - _tags: l4; source: Databases in 7 levels guide_
26. **Name the four standard isolation levels, weakest first.**
   - READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE. Many engines add SNAPSHOT.
   - _tags: l4; source: Databases in 7 levels guide_
27. **Which default isolation level stands out among Postgres, MySQL, Oracle and SQL Server?**
   - MySQL InnoDB defaults to REPEATABLE READ; the others default to READ COMMITTED.
   - _tags: l4; source: Databases in 7 levels guide_
28. **Why do SQL Server reports block writers when Azure SQL Database reports don't?**
   - SQL Server's READ COMMITTED uses shared locks by default; Azure SQL Database turns READ_COMMITTED_SNAPSHOT on, so readers read row versions.
   - _tags: l4, sqlserver; source: Databases in 7 levels guide_
29. **What isolation levels does Snowflake offer?**
   - Only READ COMMITTED.
   - _tags: l4, snowflake; source: Databases in 7 levels guide_
30. **Can you SELECT ... FOR UPDATE in Snowflake?**
   - Only on hybrid tables. On standard tables, rely on atomic statements; UPDATE, DELETE and MERGE on one table wait for each other.
   - _tags: l4, snowflake; source: Databases in 7 levels guide_
31. **How do you get rows affected in Oracle, SQL Server and BigQuery?**
   - Oracle: SQL%ROWCOUNT. SQL Server: @@ROWCOUNT. BigQuery: @@row_count in a multi-statement query.
   - _tags: l4, rowcount; source: Databases in 7 levels guide_
32. **Why does a commit write to a log instead of the data pages?**
   - Appending to the log is sequential and fast; pages catch up later at a checkpoint, and after a crash the log is replayed.
   - _tags: l5; source: Databases in 7 levels guide_
33. **Does a commit always mean the change is on disk?**
   - Only if the log is flushed at commit, the default. Postgres synchronous_commit = off or MySQL innodb_flush_log_at_trx_commit = 0 or 2 can lose the last commits in a crash.
   - _tags: l5, correction; source: Databases in 7 levels guide_
34. **Default page size in Postgres, MySQL InnoDB and SQLite?**
   - Postgres 8 KB, InnoDB 16 KB, SQLite 4 KB. Oracle's default block and SQL Server's page are 8 KB.
   - _tags: l5; source: Databases in 7 levels guide_
35. **What problem does MVCC solve?**
   - Readers don't wait for writers: a writer creates a new row version and readers keep seeing the version current when they started.
   - _tags: l5; source: Databases in 7 levels guide_
36. **Where does Postgres keep old row versions, and what's the consequence?**
   - In the table itself: each UPDATE writes a new version. VACUUM reclaims dead ones, and long transactions cause bloat.
   - _tags: l5, postgres; source: Databases in 7 levels guide_
37. **Where do InnoDB and Oracle keep old row versions?**
   - In undo: the row is updated in place and the old values go to the undo log or undo segments.
   - _tags: l5; source: Databases in 7 levels guide_
38. **How does Snowflake handle a change to existing rows?**
   - Micro-partitions are immutable, so it writes new ones; old ones stay for Time Travel (1 day default, up to 90 on Enterprise), then 7 days of Fail-safe.
   - _tags: l5, snowflake; source: Databases in 7 levels guide_
39. **A user saves a change and sometimes sees the old value. Likely cause?**
   - They read from a replica that lags the primary. Read your own writes from the primary for a short time after a write.
   - _tags: l6; source: Databases in 7 levels guide_
40. **What should you try before sharding?**
   - Fix queries and indexes, scale up, add read replicas, partition big tables, cache hot reads. Sharding makes cross-shard joins and transactions hard.
   - _tags: l6; source: Databases in 7 levels guide_
41. **What's different about scaling Snowflake or BigQuery?**
   - Storage and compute are separate: scale compute for a workload (bigger or multi-cluster warehouses, slots) without moving data.
   - _tags: l6, warehouse; source: Databases in 7 levels guide_
42. **OLTP vs OLAP: which engine shape fits each?**
   - OLTP (many small keyed reads and writes): row stores with constraints and indexes. OLAP (big scans and aggregates): column stores with pruning and separate compute.
   - _tags: l7; source: Databases in 7 levels guide_
43. **What does PACELC add to CAP?**
   - CAP: during a partition, choose consistency or availability. PACELC: even without one, choose latency or consistency.
   - _tags: l7; source: Databases in 7 levels guide_
