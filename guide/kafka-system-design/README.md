# Apache Kafka system design: a study guide (checked December 2026)

Built from a five-sheet "Apache Kafka — distributed event streaming · system design series"
(hand-drawn reference sheets): architecture and KRaft, the producer, broker internals and
replication, consumer groups and transactions, and reliability, security, monitoring and
capacity. Rewritten here in my own words; the sheets' numbers are illustrative assumptions.

**Verdict:** accurate. Every default and protocol detail I checked matches the Kafka 4.4
configuration reference, and the capacity worksheet adds up. Two things are missing (share
groups and tiered storage), and two traps deserve more weight than the sheets give them; see
[What's changed since the sheets](#whats-changed-since-the-sheets).

## New to Kafka? Start with Kafka Kitchen

[Kafka Kitchen](https://kafka-kitchen.vercel.app/) ([source](https://github.com/mani-bellan/concept-playgrounds/tree/main/kafka))
is a free, hands-on primer built around a food-delivery company. In about 33 minutes plus
labs it covers why Kafka, topics and offsets, partitions and keys, consumer groups and lag,
and delivery guarantees, with eight incidents to fix in a browser simulator and five Python
labs on a real Confluent broker (Codespaces or Docker). Its numbers are checked: the
simulator's CRC-32 partitioner and range assignor are tested against a real broker in CI.

Use it before this guide, then come here for what it leaves out: replication, acks and
`min.insync.replicas` (section 4), storage, retention and compaction (5), leader failure (6),
rebalancing protocols (7), transactions (9) and operations and capacity (10). Two things to
know while you use it:

- **It teaches the Python client's defaults** (librdkafka): `auto.offset.reset=latest`,
  auto-commit every 5 s, CRC-32 key hashing, range assignment. The Java client hashes keys
  with murmur2 instead, and librdkafka leaves the idempotent producer **off** unless you set
  `enable.idempotence=true`. `kafka_kit.py lint --client librdkafka` checks configs against
  librdkafka's defaults.
- **"Within Kafka, the idempotent producer and transactions give exactly once without extra
  work"** (chapter 5) is too generous: you have to turn idempotence on, use a
  `transactional.id` with `send_offsets_to_transaction`, and read downstream with
  `read_committed` (librdkafka's default, not Java's). See section 9.

## How to use this

| Step | Time | What |
|---|---|---|
| 1. Read this page | 50 min | Sections 1–10 |
| 2. Drill the [flashcards](flashcards/) | 10 min a day | 41 cards. [`deck.html`](flashcards/deck.html) works in a browser (Space to flip, 1/2 to grade); [`deck.anki.txt`](flashcards/deck.anki.txt) imports into Anki; [`deck.md`](flashcards/deck.md) reads anywhere |
| 3. Answer the [self-check](#self-check-8-scenarios) | 20 min | Eight scenarios, answers folded |
| 4. Lint a real config | 10 min | [`kafka-design-check`](../../plugins/top30-data/skills/kafka-design-check/) on one of your producer, consumer or topic configs |
| 5. Get tutored | 20 min a session | Ask the [`socratic-tutor`](../../plugins/top30-learn/skills/socratic-tutor/) skill: "teach me Kafka system design using guide/kafka-system-design/README.md". It quizzes you one question at a time and tracks a 0-5 level per section |

## 1. What Kafka is, and who does what

Kafka is a replicated, append-only log that applications write to and read from. Producers
append records to a **topic**; a topic is split into **partitions**, each an ordered log
stored on brokers. Consumers **pull** records and remember how far they've read (an
**offset**). Records aren't deleted when read: they stay until retention or compaction
removes them, so any number of consumer groups can read the same topic at their own pace.

| Role | Does |
|---|---|
| Producer | Picks a partition for each record (by key, or batch-sticky without a key) and sends batches to that partition's leader |
| Broker | Stores partition replicas on local disk; serves produce and fetch requests for partitions it leads |
| Partition | Unit of ordering, parallelism and placement. Order holds inside a partition, never across a topic |
| Consumer group | Members share the partitions: each partition goes to at most one member, so a group splits the work and different groups each see every record |
| Controller quorum (KRaft) | Owns cluster metadata (topics, partitions, leaders, ISR, configs) in a Raft-replicated log. Never on the record path |

**The mistake:** thinking replicas fan records out to more readers. Replicas exist for fault
tolerance; consumers read from the leader (or a nearby follower if rack-aware fetching is on).

## 2. Control plane and data plane, and KRaft

Clients start from a seed list (`bootstrap.servers`), ask any broker for metadata (which
broker leads each partition), cache it, and talk to leaders directly. There's no central
router. When a leader moves, the client gets `NOT_LEADER_OR_FOLLOWER`, refreshes metadata and
retries.

The **control plane** is small, rare and must be consistent: broker registration and
heartbeats, topic creation, replica placement, leader election, ISR changes, configs. In
KRaft mode an active controller and its followers replicate a metadata log with Raft, so
three voters survive one failure and five survive two; brokers pull that log and keep a local
copy. The **data plane** is produce, fetch, replication (followers fetch from leaders with the
same protocol), offset commits and group coordination, all on brokers.

ZooKeeper timeline: KRaft early access in 2.8, production-ready for new clusters in 3.3,
ZooKeeper mode deprecated in 3.5, migration GA in 3.6, ZooKeeper removed in 4.0.

**The mistake:** "the controller leads the partitions". The active controller *chooses*
leaders; partition leadership is held by brokers.

## 3. The producer path

`send()` serializes the key and value, picks the partition and appends the record to a
per-partition batch in the record accumulator (`buffer.memory`, 32 MB). A background sender
thread ships ready batches, one request per leader broker. A batch goes when it's full
(`batch.size`, 16 KB), when `linger.ms` has passed (5 ms since 4.0, 0 before), or on
`flush()`/`close()`. If the buffer is full, `send()` blocks up to `max.block.ms` (60 s) and
then throws: backpressure on the app instead of unbounded memory.

- **Keys:** same key → same partition, as long as the partition count and partitioner stay
  the same. Adding partitions moves keys, so old and new records for a key sit in different
  partitions. One very hot key makes one hot partition, however many you add.
- **Compression** (`compression.type`, default none) is per batch: lz4 and snappy are cheap,
  zstd and gzip shrink more. The broker normally stores the producer's compressed batch as is.
- **Retries** are bounded by time, not count: `retries` defaults to the maximum and
  `delivery.timeout.ms` (2 min) decides when to give up. It must be at least
  `linger.ms + request.timeout.ms`, or the client won't start.

**The mistake:** lowering `retries` to "fail fast". A leader election takes seconds; let
`delivery.timeout.ms` bound the time instead.

## 4. Durability: acks × min.insync.replicas × the ISR

`acks` decides when the producer is told "done", and so what a crash can lose:

| Setting | Leader replies | Lost if |
|---|---|---|
| `acks=0` | never | anything goes wrong; the producer never knows |
| `acks=1` | after its own append | the leader dies before a follower copies an acknowledged record |
| `acks=all` (default) | after every current in-sync replica has it | every ISR replica is lost at once (with unclean election off) |

The **ISR** (in-sync replicas) is the set of replicas caught up within
`replica.lag.time.max.ms` (30 s). `acks=all` waits for the *current* ISR, not every assigned
replica, which is why `min.insync.replicas` matters: with RF 3 and `min.insync.replicas=2`,
a write is refused (`NOT_ENOUGH_REPLICAS`) when only the leader is in sync. RF 3 + min ISR 2
+ `acks=all` survives one broker without losing acknowledged writes, and writes continue.

**Idempotence** (default on) gives the producer an ID and each batch a per-partition sequence
number, so a retry whose first ack was lost isn't written twice, and up to 5 in-flight
requests keep their order. It needs `acks=all`, `retries > 0` and at most 5 in flight.

**The mistake:** setting `min.insync.replicas=2` on a topic and producing with `acks=1`. The
setting only applies to `acks=all`, so it protects nothing.

## 5. Partitions on disk, retention and compaction

A partition replica is a directory of **segments**: a `.log` file of record batches plus
sparse `.index` (offset → byte position) and `.timeindex` files, named by their first offset.
Appends go to the active segment; a new one starts at `segment.bytes` (1 GiB) or `segment.ms`
(7 days). Reading offset 1500 means: find the segment with the largest base offset ≤ 1500,
look up the nearest index entry, scan forward. Writes land in the OS page cache and Kafka
relies on replication, not fsync, for durability. Plaintext fetches use zero-copy
(`sendfile`); TLS can't.

- **`cleanup.policy=delete`:** whole closed segments go once their newest record is older than
  `retention.ms` (7 days) or the partition exceeds `retention.bytes` (unlimited). The active
  segment never goes, so data can outlive the limit a little.
- **`cleanup.policy=compact`:** keep at least the latest value per key. Offsets keep their
  numbers (gaps are normal). A null value is a **tombstone**, kept for `delete.retention.ms`
  (1 day) so consumers see the delete. Compaction runs in the background on closed segments
  once the dirty ratio passes `min.cleanable.dirty.ratio`: eventual, not instant.

**The mistake:** a consumer slower than retention. Lag isn't loss until the records it hasn't
read are deleted; then `auto.offset.reset` decides where it restarts.

## 6. Replication and leader failure

Each partition has one leader; followers fetch from it. The **high watermark** is the lowest
log-end offset in the ISR, and consumers only see records below it. When a leader's broker
stops heartbeating, the controller fences it, picks a new leader from the ISR, bumps the
leader epoch, and clients move after a metadata refresh. Nothing acknowledged is lost. When
the old leader returns it truncates to the leader-epoch boundary, catches up and rejoins.

If *every* ISR replica is gone, `unclean.leader.election.enable` decides: `false` (default)
keeps the partition offline until an ISR replica returns; `true` lets an out-of-sync replica
lead, bringing the partition back with acknowledged records missing.

**The mistake:** "RF 3 means zero data loss". Durability is acks + min ISR + the ISR at that
moment + the unclean setting + how much fails at once.

## 7. Consumer groups and rebalancing

A consumer loops `poll()` → process → commit. `poll()` returns up to `max.poll.records` (500)
and must be called again within `max.poll.interval.ms` (5 min) or the member is removed.
Liveness also comes from heartbeats (`heartbeat.interval.ms` 3 s, `session.timeout.ms` 45 s
on the classic protocol). Each group has a **group coordinator**: the broker leading the
`__consumer_offsets` partition chosen by `hash(group.id) % 50`.

```mermaid
flowchart LR
    P[poll] --> W[process records] --> C[commit offsets] --> P
    W -. "longer than max.poll.interval.ms" .-> R[member removed, rebalance]
```

A **rebalance** happens when a member joins, leaves, crashes, stalls, or the subscription or
partition count changes. Eager assignors stop everyone and reassign; the cooperative sticky
assignor (in the default list) only moves the partitions that change owner, at the cost of an
extra round. The new consumer protocol (`group.protocol=consumer`, GA in 4.0) moves
assignment to the broker and does it incrementally; the client default is still `classic` in
4.4. **Static membership** (`group.instance.id`) lets a member restart within the session
timeout without a rebalance, so rolling deploys don't churn.

**The mistake:** six consumers for four partitions and expecting more throughput. In a
consumer group the extra two sit idle; see share groups below.

## 8. Offsets and delivery semantics

The committed offset is the *next* offset to read (last processed + 1). When you commit,
relative to when you process, *is* the guarantee:

| Order | Result after a crash |
|---|---|
| commit, then process | **at-most-once:** records after the commit are skipped |
| process, then commit | **at-least-once:** the last uncommitted records are processed again, so handlers must be idempotent |
| process and commit offsets in one Kafka transaction | **exactly-once**, for Kafka outputs only |

Auto-commit (`enable.auto.commit=true`, every 5 s, during `poll()`) commits what `poll()`
returned, not what you finished. Patterns for external side effects: an idempotent consumer
(unique constraint, `INSERT ... ON CONFLICT DO NOTHING`), an idempotency key on the payment
call, offsets stored in the same DB transaction as the result, a transactional outbox, and
bounded retries with a dead-letter topic.

**The mistake:** believing Kafka can make a card charge or an HTTP call exactly-once. A crash
between "charged" and "committed" repeats it.

## 9. Transactions and exactly-once

A transactional producer (`transactional.id`, stable per instance) calls
`initTransactions()`, then per batch `beginTransaction()`, sends its outputs,
`sendOffsetsToTransaction(offsets, group)` and `commitTransaction()`. The transaction
coordinator writes COMMIT or ABORT markers into every partition involved.
`read_committed` consumers read only up to the last stable offset and skip aborted records;
`read_uncommitted` (the default) sees them. A newer instance with the same `transactional.id`
fences the old one (no zombies). Kafka Streams wraps all of this as
`processing.guarantee=exactly_once_v2`.

Covered: atomic writes across partitions and topics of one cluster, offsets committed with the
outputs, zombie fencing. Not covered: databases, caches, search indexes, HTTP or payment APIs,
consumers on `read_uncommitted`, producers outside the transaction, non-deterministic code.

## 10. Operating it: failures, monitoring, security, capacity

**Failures worth rehearsing:** producer loses its connection after sending (idempotence plus
`delivery.timeout.ms`), broker crash (leaders move to ISR replicas; spread RF 3 across
racks or zones), ISR below `min.insync.replicas` (acks=all writes refused, reads continue:
page on it, don't lower the setting), offsets committed before processing (records skipped),
continuous rebalances (cooperative assignor, static membership, smaller `max.poll.records`,
faster handlers), disk full (alert at 70–80%), a poison-pill record (schema checks in CI,
skip to a dead-letter topic), downstream DB down (bounded retries, `pause()` the partitions).

**Alerts:** offline partitions > 0, under-min-ISR partitions > 0, active controller count ≠ 1,
consumer lag rising for 10 minutes, disk > 80%. Lag needs context: high but flat after a burst
is fine if consumption outpaces production.

**Security:** TLS encrypts, authentication (SCRAM, OAUTHBEARER, mTLS) proves who, ACLs
(topic, group, cluster, transactional ID) decide what. No matching ACL means denied
(`allow.everyone.if.no.acl.found=false`). Brokers and controllers authenticate to each other
too. Secrets come from config providers or a vault, never plain text in files.

**Capacity** (the sheets' worked example, 1 KB = 1,000 bytes): 10 M msgs/min of 1 KB, RF 3,
7 days, peak 5×, 3 consumer groups, 20 partitions.

| Quantity | Value |
|---|---|
| Average / peak | 166,667 / 833,333 msg/s |
| Ingress average / peak | 167 MB/s / 833 MB/s |
| Daily / 7-day logical | 14.4 TB / 100.8 TB |
| Replicated | 302.4 TB (≈ 475 TB provisioned with 10% overhead at 70% disk fill; ≈ 101 TB at 3:1 compression) |
| Peak network in / out | 2.5 GB/s (produce + 2 replicas) / 4.2 GB/s (replication + 3 groups) |
| Consumers | 20 partitions → each consumer must do 41.7 k msg/s at peak; at 5 k msg/s each you need 167 consumers, so ≥ 167 partitions |

Reproduce it, or run your own numbers:
`python3 plugins/top30-data/skills/kafka-design-check/scripts/kafka_kit.py size --msgs-per-min 10000000 --bytes 1000 --groups 3 --partitions 20 --per-consumer-msgs 5000 --compression 3`.
Brokers ≥ the largest of replicated bytes ÷ usable disk per broker, peak egress ÷ NIC budget,
and partition replicas ÷ per-broker limit, plus room to lose a broker or a zone.

## What's changed since the sheets

| Topic | Now |
|---|---|
| More consumers than partitions | **Share groups** (Queues for Kafka, KIP-932) became production-ready in Kafka 4.2: many consumers read the same partitions, with per-record acknowledgement and delivery counts. Use them for work queues where per-partition order doesn't matter; keep consumer groups where it does. |
| Retention and disk sizing | **Tiered storage** (KIP-405) has been production-ready since 3.9: closed segments move to object storage, so `retention.ms` and local disk size are no longer the same decision. The sheets size everything on local disk. |
| Kafka Streams rebalancing | The broker-side Streams rebalance protocol (KIP-1071) is production-ready since 4.2; the default is still classic. |
| Versions | The newest release is 4.4.0 (22 October 2026). The sheets' defaults are still current. |
| Idempotence trap | Add to sheet 2: if you leave `enable.idempotence` unset and set `acks=1`, `retries=0` or more than 5 in flight, idempotence switches off without an error. `kafka_kit.py lint` flags it. |
| Defaults are per client | The sheets' defaults are the Java client's. librdkafka-based clients (Python, Go, .NET), kafkajs and Sarama have their own; set durability settings explicitly. |

## Self-check (8 scenarios)

<details><summary>1. RF 3, min ISR 2, acks=all. Two brokers holding a partition go down. What happens to writes and reads?</summary>

Writes to that partition are refused with `NOT_ENOUGH_REPLICAS` (only one replica is in sync,
fewer than 2). If the surviving replica is the leader, or can be elected from the ISR,
consumers can still read. No acknowledged write is lost.
</details>

<details><summary>2. A producer has acks=1 and max.in.flight.requests.per.connection=10, enable.idempotence unset. What can go wrong?</summary>

Both settings conflict with idempotence, so it's silently off: a retried batch can be written
twice, and with 10 in flight a retry can land after a later batch, reordering the partition.
`acks=1` also loses acknowledged records if the leader dies before a follower copies them.
</details>

<details><summary>3. A consumer processes 500 records per poll at 800 ms each. What happens?</summary>

400 s per poll exceeds `max.poll.interval.ms` (300 s): the member is removed, its partitions
go to someone else, and the uncommitted batch is processed again, over and over. Lower
`max.poll.records`, speed up the handler, or raise the interval.
</details>

<details><summary>4. You add partitions to a keyed topic from 6 to 12. What breaks?</summary>

`hash(key) % 12` differs from `% 6`, so many keys move: new records for a key go to a
different partition than its old ones, and per-key order across the change is lost. Plan the
count up front, or migrate to a new topic.
</details>

<details><summary>5. A payment consumer commits after processing. It crashes after charging a card but before committing. What happens, and how do you fix it?</summary>

The record is redelivered and the card charged again: at-least-once. Kafka transactions don't
cover the payment API. Pass the order ID as the payment idempotency key, or record "charged"
with the offset in one DB transaction.
</details>

<details><summary>6. A compacted user-profile topic: you need to delete user_55. How, and when is it gone?</summary>

Produce a tombstone: key `user_55`, null value. Compaction removes earlier values once the
cleaner runs on closed segments, then the tombstone itself after `delete.retention.ms` (1 day).
Until then old versions are still in the log; it's eventual, not instant.
</details>

<details><summary>7. Every rolling deploy of a 30-pod consumer group causes minutes of stalled processing. Two fixes?</summary>

Static membership (`group.instance.id` per pod) so a quick restart keeps its partitions, and a
cooperative assignor (or `group.protocol=consumer`) so only moving partitions pause. Also
check the handler isn't near `max.poll.interval.ms`.
</details>

<details><summary>8. A team wants 50 workers on a 12-partition job-queue topic. Options?</summary>

A consumer group would leave 38 idle. Use a share group (production-ready since 4.2) if
per-partition order doesn't matter, or more partitions, or process in parallel inside each
consumer while committing only completed offsets.
</details>

## Tools in this repo

- [`kafka-design-check`](../../plugins/top30-data/skills/kafka-design-check/): `kafka_kit.py lint`
  for producer, consumer and topic configs (`--client librdkafka` for Python, Go and .NET),
  `size` for the capacity worksheet.
- `kafka-reviewer` agent (`plugins/top30-data/agents/kafka-reviewer.md`): read-only review of
  Kafka client code.
- [Snowflake data engineering architecture](../snowflake-de-architecture/): Kafka is one of its
  ingestion paths.

Sources: the five sheets; the Apache Kafka 4.4 producer, consumer and topic configuration
reference; the Kafka 3.9 and 4.2 release announcements. Checked 3 December 2026.
