# Databases in 7 levels: a study guide for any engine (checked December 2026)

Built from an eight-card "Databases in 7 levels" series by @0xgoel: tables and joins, indexes,
transactions, concurrency, storage internals, scaling, and picking an engine. Rewritten here in
my own words and made engine-neutral: every level ends with what the same idea looks like in
**Postgres, MySQL, Oracle, SQL Server, Snowflake and BigQuery**, because the ideas carry over
but the defaults don't.

**Verdict:** a good ladder, and mostly right. Three statements need a qualifier (see
[Corrections to the cards](#corrections-to-the-cards)), and the cards are written from a
Postgres point of view, so on a warehouse such as Snowflake or BigQuery several "rules" work
differently: keys aren't enforced, there are no B-tree indexes, and isolation is fixed.

## How to use this

| Step | Time | What |
|---|---|---|
| 1 | 20 min | Read levels 1 to 7 below |
| 2 | 5 min | Run the lab: `python3 lab.py` (Python's built-in SQLite, nothing to install, nothing sent anywhere) |
| 3 | 15 min | Answer the [self-check scenarios](#self-check) before opening them |
| 4 | ongoing | Review the 43 cards: [`flashcards/`](flashcards/) (Anki import, printable cards, a study page, Markdown) |
| 5 | 20 min a session | Get tutored: ask the [`socratic-tutor`](../../plugins/top30-learn/skills/socratic-tutor/) skill "teach me databases in 7 levels using guide/databases-in-7-levels/README.md". It quizzes you one question at a time and tracks a 0-5 level per level |

The lab runs levels 1 to 5 for real and checks every result, so a wrong claim fails loudly.
`python3 lab.py --step 4` runs one level; `--quick` uses 20,000 rows instead of 200,000.

## Level 1: tables, keys, joins, constraints

A table is a set of rows with the same columns. A **primary key** names each row once; a
**foreign key** says a value must exist in another table; **NOT NULL**, **UNIQUE** and
**CHECK** reject bad rows at write time. Joins put tables back together: an INNER JOIN keeps
only matches, a LEFT JOIN keeps every row on the left and fills the missing side with NULL.

The point of constraints is that the database, not every app that writes to it, guards the
rules. That only holds if the engine **enforces** them, and the engines below disagree.

| Engine | PRIMARY KEY / UNIQUE / FOREIGN KEY | NOT NULL / CHECK |
|---|---|---|
| Postgres, Oracle, SQL Server | Enforced | Enforced |
| MySQL (InnoDB) | Enforced | Enforced (CHECK since 8.0.16; older versions parsed and ignored it) |
| SQLite (the lab) | PK and UNIQUE enforced; foreign keys only after `PRAGMA foreign_keys = ON`, per connection | Enforced |
| Snowflake, standard tables | **Not enforced**: declared for documentation, tools and the optimizer | NOT NULL enforced; CHECK enforced, defined at CREATE TABLE |
| Snowflake, hybrid tables | Enforced (a primary key is required; AWS and Azure regions only) | Enforced |
| BigQuery | Must be declared `NOT ENFORCED`; used only to optimize joins | NOT NULL (`REQUIRED` mode) enforced; no CHECK |

**In a warehouse, test what the engine won't.** On Snowflake and BigQuery a duplicate key
loads quietly, and a join on it then multiplies rows. Put uniqueness and relationship tests in
the pipeline (dbt `unique`, `not_null` and `relationships` tests, or a `GROUP BY key HAVING
count(*) > 1` check after each load), and only declare a key as trusted for the optimizer
(Snowflake `RELY`) when that test runs.

## Level 2: indexes

Without an index, finding one row means reading all of them (a full scan). A **B-tree index**
keeps a column's values sorted with pointers to the rows, so a lookup reads a handful of pages
instead. The lab shows a 20,000-row lookup going from `SCAN` to `SEARCH ... USING INDEX`,
about 0.5 ms down to a few microseconds.

Three rules that hold in every row-store engine:

- **Leftmost prefix.** An index on `(user_id, created_at)` serves `WHERE user_id = 5`, and
  `WHERE user_id = 5 ORDER BY created_at` without a sort, but not `WHERE created_at = ...`
  alone. Put the equality column first, the range or sort column second.
- **A function on the column hides the index.** `WHERE lower(email) = ?` can't seek an index
  on `email`; index the expression itself.
- **Indexes cost writes.** Every insert and update maintains every index, so index for the
  queries you run, not for every column.

**Warehouses don't have these indexes.** Snowflake and BigQuery store columns in large
compressed blocks and keep min/max values for each block, so a filter skips blocks that can't
match (**pruning**). You tune by how data is laid out, not by adding B-trees.

| Engine | Read a plan | Expression index for `lower(email)` | Main lookup tool |
|---|---|---|---|
| Postgres | `EXPLAIN (ANALYZE, BUFFERS)` | `CREATE INDEX ON users (lower(email))` | B-tree; also GIN, GiST, BRIN, partial indexes |
| MySQL 8 | `EXPLAIN ANALYZE` | `CREATE INDEX i ON users ((lower(email)))` (8.0.13+) | B-tree, clustered on the primary key |
| Oracle | `EXPLAIN PLAN FOR ...` then `DBMS_XPLAN.DISPLAY` | `CREATE INDEX i ON users (LOWER(email))` | B-tree; bitmap indexes for low-cardinality reporting |
| SQL Server | Actual execution plan, `SET STATISTICS IO ON` | Add a computed column `AS LOWER(email)` and index it (default collations are case-insensitive, so often unnecessary) | Clustered and nonclustered B-trees; columnstore |
| Snowflake | `EXPLAIN`, Query Profile: partitions scanned vs total | None; store a normalized column | Micro-partition pruning, clustering keys, Search Optimization for point lookups; hybrid tables have indexes |
| BigQuery | Dry run (bytes processed), execution details | None; store a normalized column | Partitioning (one column) and clustering (up to four columns); search and vector indexes |

## Level 3: transactions, all or nothing

A transaction groups statements so they all happen or none do. **ACID**:

- **Atomic:** a crash between "debit A" and "credit B" leaves neither (the lab's transfer).
- **Consistent:** every constraint still holds after commit (the lab's `CHECK (balance >= 0)`
  refuses an overdraft and the whole transfer rolls back).
- **Isolated:** concurrent transactions don't see each other's half-done work (level 4).
- **Durable:** once commit returns, the change survives a crash (level 5).

| Engine | Transaction shape |
|---|---|
| Postgres, Oracle, SQL Server, MySQL | Multi-statement `BEGIN ... COMMIT` / `ROLLBACK`; Postgres can roll back DDL too, Oracle and MySQL commit DDL implicitly |
| Snowflake | `BEGIN ... COMMIT`; each DDL statement runs as its own transaction, so a DDL in the middle commits what came before |
| BigQuery | Multi-statement transactions in scripts (`BEGIN TRANSACTION ... COMMIT TRANSACTION`), snapshot isolation; a DML statement in one locks the table for writes |

## Level 4: two users, one row

The classic bug: two requests both read `stock = 1`, both decide "in stock", both write
`stock = 0`. Two orders for one item: a **lost update**. The lab reproduces it with two
connections, then fixes it two ways:

1. **One atomic statement, then check rows affected:**
   `UPDATE items SET stock = stock - 1 WHERE id = 7 AND stock > 0`. The database does the
   read and the write together; the second request updates 0 rows and is told "sold out".
2. **Optimistic concurrency:** keep a `version` column and update `WHERE version = :seen`. If
   0 rows change, someone else got there first: re-read and retry.

The third fix is **pessimistic**: lock the row when you read it (`SELECT ... FOR UPDATE`).

**Isolation levels** say what a transaction may see of others: READ UNCOMMITTED (dirty reads),
READ COMMITTED (only committed data, but a re-read can change), REPEATABLE READ or SNAPSHOT
(a stable view), SERIALIZABLE (as if one at a time). Higher levels prevent more anomalies and
abort or block more often. None of them, at READ COMMITTED, stops the read-then-write bug
above; the atomic statement does.

| Engine | Default | Others | Rows affected | Row lock on read |
|---|---|---|---|---|
| Postgres | READ COMMITTED | REPEATABLE READ (snapshot), SERIALIZABLE (SSI) | `cursor.rowcount`, `GET DIAGNOSTICS` | `FOR UPDATE` |
| MySQL InnoDB | **REPEATABLE READ** | READ UNCOMMITTED, READ COMMITTED, SERIALIZABLE | `ROW_COUNT()` | `FOR UPDATE` |
| Oracle | READ COMMITTED | SERIALIZABLE, READ ONLY; never dirty reads | `SQL%ROWCOUNT` | `FOR UPDATE` |
| SQL Server | READ COMMITTED with **locks** (READ_COMMITTED_SNAPSHOT is off; Azure SQL Database turns it on) | READ UNCOMMITTED, REPEATABLE READ, SNAPSHOT, SERIALIZABLE | `@@ROWCOUNT` | `WITH (UPDLOCK, ROWLOCK)` |
| Snowflake | READ COMMITTED, the only level | none | `SQLROWCOUNT` in Snowflake Scripting, or the statement's result | `FOR UPDATE` on hybrid tables only; on standard tables UPDATE, DELETE and MERGE on one table wait for each other, while INSERT and COPY usually don't block |
| BigQuery | Snapshot isolation inside a transaction | none | `@@row_count` in scripts | none; conflicting DML on one table queues or can fail and need a retry |

So in Snowflake and BigQuery the atomic-statement fix is the one that always works; design
loads as idempotent `MERGE`s rather than read-decide-write loops in application code.

## Level 5: pages, the log, and versions

Row stores keep rows in fixed-size **pages** (Postgres, Oracle and SQL Server use 8 KB, MySQL
InnoDB 16 KB, SQLite 4 KB by default). A commit doesn't rewrite the pages first: it appends
the change to a **write-ahead log** and flushes that, which is sequential and fast; the pages
catch up later at a **checkpoint**. After a crash the database replays the log. The lab shows
this with SQLite's WAL: after commit the WAL holds 450 KB, the data file hasn't grown, another
connection already sees the rows, and a checkpoint moves them into the data file.

**MVCC** (multi-version concurrency control) is how readers avoid waiting for writers: a
writer makes a new version, readers keep seeing the version that was current when they
started. Engines store the old versions differently, and that shapes their maintenance work.

| Engine | Log | Old versions live in | Maintenance it implies |
|---|---|---|---|
| Postgres | WAL | The table itself: an UPDATE writes a new row version | VACUUM reclaims dead versions; long transactions cause bloat |
| MySQL InnoDB | Redo log (plus the binlog for replication) | Undo log; the row is updated in place | Long transactions grow the undo history |
| Oracle | Redo log | Undo segments | Undo retention sets how far back Flashback Query and long reads can go ("snapshot too old") |
| SQL Server | Transaction log | tempdb version store, only when snapshot isolation or RCSI is on | Log backups keep the log from growing |
| Snowflake | none to manage | Immutable micro-partitions (50 to 500 MB uncompressed); a change writes new ones | Time Travel (1 day by default, up to 90 on Enterprise) then 7 days Fail-safe, all billed as storage |
| BigQuery | none to manage | Managed columnar storage | Time travel window of 2 to 7 days (7 by default), then 7 days fail-safe |

## Level 6: scaling

In order of what to try first:

1. **Fix the queries:** a missing index or a scan of every partition costs more than any
   hardware. Read the plan (level 2).
2. **Scale up:** a bigger machine is the cheapest change for a row store, until it isn't.
3. **Read replicas:** copy the log to followers and send reads there. Replicas lag, so a user
   can save and then not see their change; read your own writes from the primary.
4. **Partition** a big table by date or tenant so queries and deletes touch less of it.
5. **Cache** hot reads in front of the database, with a plan for invalidation.
6. **Shard** across machines by a key: the most capacity and the most pain. Cross-shard joins
   and transactions get hard, and a bad key makes a hot shard.

Warehouses change the shape of this: storage and compute are separate, so you scale compute
for a workload without moving data.

| Engine | Scale reads | Scale writes and size |
|---|---|---|
| Postgres | Streaming replicas | Declarative partitioning; sharding via extensions such as Citus |
| MySQL | Binlog replicas, Group Replication | Partitioning; sharding with tools such as Vitess |
| Oracle | Active Data Guard read replicas, RAC | Partitioning (a paid option), Oracle Sharding |
| SQL Server | Readable secondaries in Always On availability groups | Partitioning; scale-out is mostly an application job |
| Snowflake | Bigger warehouses for heavy queries; multi-cluster warehouses (Enterprise) for many users | Storage is separate and grows on its own; clustering keys keep pruning good |
| BigQuery | Serverless; slots (on-demand or reservations) | Partitioning and clustering; storage grows on its own |

## Level 7: picking an engine

- **OLTP** (many small reads and writes by key: orders, accounts) wants a row store with real
  constraints and indexes: Postgres, MySQL, Oracle, SQL Server.
- **OLAP** (scans and aggregates over many rows: reporting, data engineering) wants a column
  store with pruning and separate compute: Snowflake, BigQuery, Redshift, Databricks.
- **Distribution** trades things off. CAP: during a network split a system chooses
  consistency or availability. PACELC adds: even without a split, it chooses latency or
  consistency. Distributed SQL engines (Spanner, CockroachDB, YugabyteDB) keep transactions
  across regions and pay for it in write latency.
- **Common pattern:** OLTP database for the app, change data capture (CDC) into a warehouse
  for analytics. Snowflake hybrid tables and similar features blur the line for small
  operational workloads inside a warehouse.

The question to ask is not "which is fastest" but "which mistakes does this engine stop for
me, and which does it leave to my pipeline?"

## Corrections to the cards

1. **"A Seq Scan means a missing index."** Not always. When a filter matches a large share of
   the rows (low selectivity), or the table is small, a full scan is cheaper than an index and
   the planner chooses it on purpose. Check the row estimate against the table size first.
2. **"Commit means it's on disk."** It's on disk if the engine flushes the log at commit,
   which is the default but can be relaxed: Postgres `synchronous_commit = off`, MySQL
   `innodb_flush_log_at_trx_commit = 0 or 2`, SQLite `PRAGMA synchronous`. Relaxed settings
   can lose the last moments of commits in a crash, without corrupting data.
3. **"An UPDATE changes the row in place."** True for InnoDB and Oracle (old values go to
   undo), but Postgres writes a whole new row version and leaves the old one for VACUUM; that
   is why update-heavy Postgres tables bloat. Snowflake rewrites whole micro-partitions.

## Self-check

<details><summary>1. A Snowflake table has PRIMARY KEY (order_id), but a report double-counts revenue. How?</summary>

Snowflake doesn't enforce primary keys on standard tables, so a reloaded file inserted the
same orders twice, and the join to the fact table doubled them. Add a uniqueness test after
each load and make the load an idempotent MERGE on `order_id`.
</details>

<details><summary>2. You index (customer_id, order_date) but WHERE order_date >= '2026-11-01' still scans. Why?</summary>

Leftmost-prefix rule: the index is sorted by customer_id first, so a filter on order_date
alone can't seek it. Add an index led by order_date, or filter on customer_id too.
</details>

<details><summary>3. WHERE upper(sku) = 'AB-12' is slow in Postgres despite an index on sku. Fix?</summary>

The function hides the index. Create an expression index on `upper(sku)`, or store SKUs in
one case and compare without the function.
</details>

<details><summary>4. Two workers each run "SELECT balance; compute; UPDATE balance = :new" and money disappears. Which isolation level fixes it?</summary>

At READ COMMITTED, none needed: change the code. Use `UPDATE ... SET balance = balance - :amt
WHERE id = :id AND balance >= :amt` and check rows affected, or lock with `SELECT ... FOR
UPDATE`. SERIALIZABLE would also catch it, by aborting one worker, which then has to retry.
</details>

<details><summary>5. A user saves their profile and the next page shows the old one, only sometimes. What's happening?</summary>

The read went to a replica that hadn't applied the write yet (replication lag). Read your
own writes from the primary for a short time after a write, or route by session.
</details>

<details><summary>6. An update-heavy Postgres table has grown to 5x its row count's worth of space. Why?</summary>

Each UPDATE writes a new row version; dead versions wait for VACUUM, and a long-running
transaction stops VACUUM from removing them. Find the old transaction, tune autovacuum for
that table.
</details>

<details><summary>7. A BigQuery query filters on event_date but bills for the whole table. What's missing?</summary>

The table isn't partitioned on event_date, or the filter wraps the column in a function or
compares it to a non-constant, so partitions can't be pruned. Partition on event_date and
filter on the column directly; a dry run shows the bytes before you pay.
</details>

<details><summary>8. A SQL Server report blocks writers every afternoon, and the same report on Azure SQL Database doesn't. Why?</summary>

On SQL Server the default READ COMMITTED takes shared locks, so long reads block writers.
Azure SQL Database turns READ_COMMITTED_SNAPSHOT on, so readers read row versions instead.
Turn RCSI on, after checking tempdb has room for the version store.
</details>

## Credit and sources

Card series: "Databases in 7 levels" by @0xgoel (not reproduced here; text rewritten). Engine
facts checked in December 2026 against each vendor's documentation: Snowflake (constraints,
transactions, micro-partitions), BigQuery (primary and foreign keys, transactions, search
indexes, time travel), Oracle (data concurrency and consistency), SQL Server (transaction
isolation levels, `READ_COMMITTED_SNAPSHOT`), PostgreSQL (transaction isolation), MySQL
(InnoDB). Version-specific details change: check your engine's docs before relying on one.
