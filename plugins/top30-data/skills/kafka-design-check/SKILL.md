---
name: kafka-design-check
description: Check Apache Kafka producer, consumer and topic configs for the settings that lose, duplicate or reorder records or stall a consumer group - acks and min.insync.replicas, idempotence silently switched off, delivery and poll timeouts, auto-commit, eager rebalances, replication factor, unclean leader election, short retention, compaction without keys, plaintext secrets and no TLS - and size a cluster (throughput, storage, network, consumers and partitions) from a few assumptions. Reads files only, never connects to a cluster. Use when the user shares Kafka client or topic configs, asks why records are lost, duplicated or out of order, why a consumer group keeps rebalancing, how many partitions or brokers they need, or wants a Kafka design reviewed.
---

# Kafka design check

Built from a five-sheet Apache Kafka system design series (architecture, producer, broker
and replication, consumer groups and transactions, reliability and capacity), with every
default checked against the Kafka 4.4 configuration reference. `kafka_kit.py` turns the
sheets' rules into a linter and their capacity worksheet into a calculator. For code (the
poll loop, commits, retries, side effects), use the read-only `kafka-reviewer` agent, which
runs this linter and then reads the code.

```bash
K="python3 ${CLAUDE_PLUGIN_ROOT}/skills/kafka-design-check/scripts/kafka_kit.py"   # or this folder's scripts/
```

Nothing here connects to a cluster or sends anything anywhere. Secret values are never
printed: a finding names the key and line only.

## 1. Find the configs and the client

Look for `*.properties`, `application.yml` Kafka blocks, Helm values, Terraform
`kafka_topic` resources, or the config map in code (`new KafkaProducer<>(props)`,
`Producer({...})`). Put what you find in a `.properties` or JSON file per role: producer,
consumer, topic (topics: `replication.factor`, `partitions`, then any topic configs).

Then settle which client library it is, because unset keys take that library's defaults:
the Java client (also Kafka Streams, Connect, Spring Kafka) uses `--client java` (the
default); librdkafka-based clients (Python `confluent-kafka`, Go, .NET) use
`--client librdkafka`; others such as kafkajs and Sarama use `--client other`, which assumes
nothing. Check: `$K defaults --client librdkafka --role producer` prints what will be assumed.

librdkafka differs from Java where it matters: idempotence is **off** by default (so retries
can duplicate and reorder), keys are hashed with CRC-32 (`consistent_random`) where Java uses
murmur2 (a key lands in a different partition if both write one topic; set
`partitioner=murmur2_random`), the default assignors `range,roundrobin` are eager, and
`isolation.level` defaults to `read_committed`.

## 2. Lint

```bash
$K lint producer.properties orders-topic.properties     # several files: also checks producer against topic
$K lint consumer.properties --ms-per-record 40          # handler time per record, to check the poll budget
$K lint producer.properties --client librdkafka         # Python confluent-kafka, Go, .NET
$K lint producer.properties --client other              # kafkajs, Sarama...: don't assume defaults
```

Exit 1 on errors (`--fail-on warn` for stricter, `--json` for CI). Expect each finding to
show the file and line, what goes wrong and the fix. What it checks:

| Area | Rules |
|---|---|
| Producer durability | `acks=0` (error), `acks=1`; idempotence off, or switched off silently by `acks`, `retries=0` or more than 5 in-flight requests; idempotence on with those conflicts (the Java client refuses to start); transactions without idempotence |
| Producer timing | `delivery.timeout.ms` below `linger.ms + request.timeout.ms` (rejected at startup), very low `retries`, `linger.ms=0`, no compression |
| Ordering | more than one in-flight request with retries and no idempotence |
| Consumer | auto-commit, `auto.offset.reset=latest`, heartbeat over a third of the session timeout, eager-only assignors, `session.timeout.ms`/`heartbeat.interval.ms` set with `group.protocol=consumer`, `max.poll.records x ms per record` against `max.poll.interval.ms`, `read_uncommitted`, no static membership |
| Topic | replication factor 1 or 2, `min.insync.replicas` >= replication factor (writes stop when one replica is down) or 1, unclean leader election, retention under a day or unbounded, compaction (keys required, tombstone retention) |
| Across files | `min.insync.replicas` set on the topic while the producer uses `acks=0/1` (it only applies to `acks=all`) |
| Security | plaintext passwords, JAAS configs and Schema Registry credentials; `PLAINTEXT`/`SASL_PLAINTEXT` to a remote cluster |

## 3. Size it

```bash
$K size --msgs-per-min 10000000 --bytes 1000 --rf 3 --retention-days 7 --peak 5 \
        --groups 3 --partitions 20 --per-consumer-msgs 5000 --compression 3
```

Prints average and peak msg/s, ingress, daily and retained storage (logical, replicated,
provisioned with overhead and a disk-fill limit, after compression), peak network in
(produce plus replication) and out (replication plus every consumer group), the rate each
consumer must sustain, and the consumers and partitions needed. Verify the inputs with the
user: `--per-consumer-msgs` must come from a measured consumer, not a guess. With these
inputs it reproduces the sheets' worked example (166,667 msg/s average, 302.4 TB replicated,
167 consumers). It gives no broker count: that depends on disks, NICs and how much failure
headroom they want, and the output says which three limits to compare.

## 4. Review the code

Hand the repository to the `kafka-reviewer` agent: it runs `$K lint` on the configs it
finds, then reads the poll loop and producer calls for commit-before-processing, side
effects without an idempotency key, unbounded retries with no dead-letter topic, blocking
work that outlasts `max.poll.interval.ms`, ignored send errors and missing flush on
shutdown. Confirm each of its findings against the code before acting on it.

## When something goes wrong

| Problem | Fix |
|---|---|
| `can't tell if this is a producer, consumer or topic config` | Pass `--role producer` (or `consumer`, `topic`). |
| Config lives in YAML or code | Copy the Kafka keys into a `.properties` file (`key=value`), one per role, then lint that. |
| Findings about defaults that don't match the app | The client isn't Java: rerun with `--client librdkafka` (confluent-kafka) or `--client other`, then set the flagged keys explicitly. |
| `size` refuses the inputs | All values must be positive and `--max-fill` at most 1 (0.7 means disks at most 70% full). |
| The user needs live numbers (lag, ISR, partition counts) | Out of scope: this skill never touches a cluster. Ask them to run `kafka-consumer-groups.sh --describe` or read their monitoring, and paste the output. |

## Corrections and additions to the sheets

| Sheet | Here |
|---|---|
| Producer defaults table | Correct for the Java client in Kafka 4.x (`linger.ms` 5, `acks=all`, idempotence on). librdkafka (Python, Go, .NET) has idempotence off, a CRC-32 partitioner and eager assignors by default; `--client librdkafka` checks against those. |
| Idempotence "needs acks=all, retries>0, in-flight <= 5" | And the trap: if you don't set `enable.idempotence` and set a conflicting value, idempotence is turned off without an error. The linter flags that case. |
| Consumer group: more consumers than partitions sit idle | True for consumer groups. Share groups (Queues for Kafka, KIP-932, production-ready in Kafka 4.2) let many consumers read the same partitions with per-record acknowledgement, for work queues where per-partition order doesn't matter. |
| Rebalancing: new protocol GA in 4.0 | With `group.protocol=consumer`, `session.timeout.ms` and `heartbeat.interval.ms` move to the broker (`group.consumer.*`); the client default is still `classic` in 4.4. |
| Capacity: 1 KB per message | The worksheet uses 1 KB = 1,000 bytes; `size` does the same, so the numbers match. |
