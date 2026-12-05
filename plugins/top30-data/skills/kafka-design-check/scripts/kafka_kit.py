#!/usr/bin/env python3
"""Check Kafka producer, consumer and topic configs against the durability, ordering and
delivery rules that bite in production, and size a cluster from a few assumptions.
Reads files only: no cluster connection, no network, no secrets echoed.

  kafka_kit.py lint FILE [FILE...] [--role auto|producer|consumer|topic] [--client java|librdkafka|other]
                   [--ms-per-record N] [--json] [--fail-on error|warn]
  kafka_kit.py size --msgs-per-min N --bytes N [--rf 3] [--retention-days 7] [--peak 5] [--groups 3]
                    [--partitions 20] [--per-consumer-msgs N] [--compression 1] [--overhead 1.1]
                    [--max-fill 0.7] [--producers N] [--json]
  kafka_kit.py defaults [--role producer|consumer|topic] [--client java|librdkafka]

FILE is a Java .properties file (key=value, # comments) or a JSON object. Unset keys take the
Java client and broker defaults of Kafka 4.x (`defaults` prints them). --client librdkafka
uses librdkafka's defaults instead (confluent-kafka for Python, Go and .NET, and other
librdkafka bindings), which differ where it matters: idempotence off, a CRC-32 partitioner,
eager assignors, read_committed. For other clients (kafkajs, Sarama...) use --client other: a
rule that depends on an unset key says so instead of assuming a default.

Exit codes: lint returns 1 when a finding at --fail-on level (default error) exists, 2 on bad input.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

SOURCE = "Kafka 4.4 configuration reference (kafka.apache.org/44/configuration)"
DEFAULTS = {
    "producer": {"acks": "all", "enable.idempotence": "true", "max.in.flight.requests.per.connection": "5",
                 "retries": "2147483647", "linger.ms": "5", "batch.size": "16384", "buffer.memory": "33554432",
                 "compression.type": "none", "delivery.timeout.ms": "120000", "request.timeout.ms": "30000",
                 "max.block.ms": "60000", "transaction.timeout.ms": "60000"},
    "consumer": {"enable.auto.commit": "true", "auto.commit.interval.ms": "5000", "auto.offset.reset": "latest",
                 "max.poll.records": "500", "max.poll.interval.ms": "300000", "session.timeout.ms": "45000",
                 "heartbeat.interval.ms": "3000", "isolation.level": "read_uncommitted", "group.protocol": "classic",
                 "partition.assignment.strategy": "RangeAssignor, CooperativeStickyAssignor"},
    "topic": {"cleanup.policy": "delete", "min.insync.replicas": "1", "unclean.leader.election.enable": "false",
              "retention.ms": "604800000", "retention.bytes": "-1", "delete.retention.ms": "86400000",
              "segment.bytes": "1073741824", "replication.factor": "1 (broker default.replication.factor)"},
}
LIB_SOURCE = "librdkafka CONFIGURATION.md (github.com/confluentinc/librdkafka, checked December 2026)"
LIBRDKAFKA = {
    "producer": {"acks": "-1", "enable.idempotence": "false", "max.in.flight.requests.per.connection": "1000000",
                 "retries": "2147483647", "linger.ms": "5", "batch.size": "1000000", "compression.type": "none",
                 "delivery.timeout.ms": "300000", "request.timeout.ms": "30000", "partitioner": "consistent_random"},
    "consumer": {"enable.auto.commit": "true", "auto.commit.interval.ms": "5000", "auto.offset.reset": "latest",
                 "max.poll.interval.ms": "300000", "session.timeout.ms": "45000", "heartbeat.interval.ms": "3000",
                 "isolation.level": "read_committed", "group.protocol": "classic",
                 "partition.assignment.strategy": "range,roundrobin", "enable.auto.offset.store": "true"},
}
ROLE_KEYS = {
    "producer": {"acks", "linger.ms", "batch.size", "enable.idempotence", "key.serializer", "value.serializer",
                 "transactional.id", "max.in.flight.requests.per.connection", "delivery.timeout.ms", "compression.type",
                 "buffer.memory", "partitioner.class"},
    "consumer": {"group.id", "enable.auto.commit", "key.deserializer", "value.deserializer", "max.poll.records",
                 "auto.offset.reset", "isolation.level", "max.poll.interval.ms", "session.timeout.ms",
                 "group.protocol", "group.instance.id", "partition.assignment.strategy"},
    "topic": {"cleanup.policy", "min.insync.replicas", "retention.ms", "retention.bytes", "replication.factor",
              "unclean.leader.election.enable", "delete.retention.ms", "segment.bytes", "segment.ms", "partitions",
              "min.compaction.lag.ms", "default.replication.factor"},
}
SECRET_KEY = re.compile(r"(password|secret|jaas\.config|auth\.user\.info|api\.key)$", re.I)
PLACEHOLDER = re.compile(r"^\s*(\$\{[^}]+\}|\$\w+|<[^>]+>|\*+|changeme|xxx+|)\s*$", re.I)
JAAS_SECRET = re.compile(r"password\s*=\s*\"(?!\$\{)[^\"]+\"", re.I)


# ---------- reading ----------

def read_config(path):
    """Return ({key: value}, {key: line}). Values are strings."""
    text = Path(path).read_text()
    if path.endswith(".json") or text.lstrip().startswith("{"):
        d = json.loads(text)
        if not isinstance(d, dict):
            raise ValueError("JSON config must be an object")
        flat = {str(k): ("true" if v is True else "false" if v is False else str(v)) for k, v in d.items()}
        return flat, {k: 0 for k in flat}
    conf, lines, cont = {}, {}, None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if cont:
            conf[cont] += line.rstrip("\\").strip()
            cont = cont if line.endswith("\\") else None
            continue
        if not line or line.startswith(("#", "!")):
            continue
        m = re.match(r"([^=:\s]+)\s*[=:]\s*(.*)", line) or re.match(r"(\S+)\s+(.*)", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2)
        conf[k], lines[k] = v.rstrip("\\").strip(), n
        if v.endswith("\\"):
            cont = k
    return conf, lines


def guess_role(conf):
    score = {r: len(set(conf) & keys) for r, keys in ROLE_KEYS.items()}
    best = max(score, key=score.get)
    return best if score[best] else None


def num(v, default=None):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return default


def truthy(v):
    return str(v).strip().lower() == "true"


# ---------- lint ----------

class Linter:
    def __init__(self, path, conf, lines, role, client, ms_per_record=None):
        self.path, self.conf, self.lines, self.role, self.client = path, conf, lines, role, client
        self.ms_per_record = ms_per_record
        self.findings = []

    def get(self, key):
        """(value, explicit). Unset keys take the chosen client's default; none for --client other."""
        if key in self.conf:
            return self.conf[key], True
        if self.client == "java" or (self.client == "librdkafka" and self.role == "topic"):
            return DEFAULTS.get(self.role, {}).get(key), False
        if self.client == "librdkafka":
            return LIBRDKAFKA.get(self.role, {}).get(key), False
        return None, False

    def add(self, sev, rule, key, msg, fix):
        line = self.lines.get(key) if key else None
        where = f"{self.path}:{line}" if line else self.path
        self.findings.append({"severity": sev, "rule": rule, "where": where, "key": key, "msg": msg, "fix": fix})

    def unknown(self, key, why):
        if key not in self.conf and self.client == "other":
            self.add("info", "unset-key", key, f"`{key}` is unset and this client's default may differ from Java's; {why}",
                     f"set `{key}` explicitly")
            return True
        return False

    # producer
    def producer(self):
        c = self.conf
        acks, acks_set = self.get("acks")
        idem, idem_set = self.get("enable.idempotence")
        inflight = num(self.get("max.in.flight.requests.per.connection")[0])
        retries = num(self.get("retries")[0])
        if self.unknown("acks", "durability depends on it"):
            pass
        elif str(acks) in ("0",):
            self.add("error", "acks-0", "acks", "acks=0: the producer never learns a write failed, so records can vanish silently",
                     "acks=all, unless losing records is acceptable (metrics, logs)")
        elif str(acks) == "1":
            self.add("warn", "acks-1", "acks", "acks=1: an acknowledged record is lost if the leader dies before a follower copies it",
                     "acks=all with topic min.insync.replicas=2")
        if self.unknown("enable.idempotence", "retries may duplicate records"):
            pass
        else:
            conflicts = []
            if str(acks) not in ("all", "-1", "None"):
                conflicts.append(f"acks={acks}")
            # librdkafka lowers in-flight to 5 itself when idempotence is on, unless you set it
            lib_auto = self.client == "librdkafka" and "max.in.flight.requests.per.connection" not in c
            if inflight is not None and inflight > 5 and not lib_auto:
                conflicts.append(f"max.in.flight.requests.per.connection={int(inflight)}")
            if retries == 0:
                conflicts.append("retries=0")
            if idem_set and truthy(idem) and conflicts:
                self.add("error", "idempotence-conflict", "enable.idempotence",
                         f"idempotence is on but {', '.join(conflicts)}: the producer refuses to start with this config",
                         "acks=all, retries>0, max.in.flight.requests.per.connection<=5")
            elif not idem_set and conflicts and self.client == "java":
                self.add("warn", "idempotence-silently-off", "enable.idempotence",
                         f"{', '.join(conflicts)} turns idempotence off without saying so, so a retry can write a duplicate",
                         "remove the conflicting setting, or set enable.idempotence=false on purpose")
            effective = truthy(idem) and not conflicts
            if not truthy(idem) and (idem_set or self.client == "librdkafka"):
                why = "" if idem_set else " (librdkafka's default, unlike the Java client)"
                self.add("warn", "idempotence-off", "enable.idempotence",
                         f"idempotence is off{why}: a retried batch whose ack was lost is written twice",
                         "enable.idempotence=true (needs acks=all)")
            if not effective and (inflight is None or inflight > 1) and (retries is None or retries > 0):
                self.add("warn", "reorder-on-retry", "max.in.flight.requests.per.connection",
                         "without idempotence, more than one in-flight request plus retries can reorder records in a partition",
                         "turn idempotence on, or max.in.flight.requests.per.connection=1")
            if "transactional.id" in c and idem_set and not truthy(idem):
                self.add("error", "transactions-need-idempotence", "transactional.id",
                         "transactional.id is set but idempotence is off: transactions require it", "enable.idempotence=true")
        dt = num(self.get("delivery.timeout.ms")[0])
        linger = num(self.get("linger.ms")[0])
        rt = num(self.get("request.timeout.ms")[0])
        if self.client == "java" and None not in (dt, linger, rt) and dt < linger + rt:
            self.add("error", "delivery-timeout", "delivery.timeout.ms",
                     f"delivery.timeout.ms ({int(dt)}) is below linger.ms + request.timeout.ms ({int(linger + rt)}); the Java client rejects it",
                     "delivery.timeout.ms >= linger.ms + request.timeout.ms")
        if "retries" in c and retries is not None and 0 < retries < 10:
            self.add("info", "retries-small", "retries",
                     f"retries={int(retries)} can give up during a routine leader election",
                     "leave retries at its default and bound the total time with delivery.timeout.ms")
        if str(self.get("compression.type")[0]).lower() in ("none", "uncompressed"):
            self.add("info", "no-compression", "compression.type",
                     "batches go uncompressed; text payloads such as JSON usually shrink a lot",
                     "compression.type=lz4 or zstd, then measure CPU against bytes saved")
        if linger == 0:
            self.add("info", "linger-0", "linger.ms", "linger.ms=0 sends tiny batches under light load",
                     "keep the default of 5 ms unless every millisecond counts")
        part = str(self.get("partitioner")[0] or "")
        if self.client == "librdkafka" and "murmur2" not in part:
            self.add("info", "partitioner-mismatch", "partitioner",
                     f"partitioner {part}: CRC-32 of the key, while Java producers use murmur2, so the same key lands in a "
                     "different partition if Java and librdkafka producers write to one topic",
                     "partitioner=murmur2_random on every librdkafka producer that shares a topic with Java")

    # consumer
    def consumer(self):
        c = self.conf
        if "group.id" not in c:
            self.add("info", "no-group-id", None, "no group.id: fine for assign(), but subscribe() and committed offsets need one",
                     "set group.id for the service")
        auto, _ = self.get("enable.auto.commit")
        if not self.unknown("enable.auto.commit", "commit timing decides loss vs duplicates") and truthy(auto):
            self.add("warn", "auto-commit", "enable.auto.commit",
                     "auto-commit commits what poll() returned, not what you finished: work handed to other threads can be "
                     "lost on a crash, and a crash after processing but before the next commit repeats records",
                     "enable.auto.commit=false and commit after processing (at-least-once, with idempotent handlers)")
        reset, _ = self.get("auto.offset.reset")
        if not self.unknown("auto.offset.reset", "it decides where a new group starts") and str(reset) == "latest":
            self.add("info", "offset-reset-latest", "auto.offset.reset",
                     "auto.offset.reset=latest: a new group, or one whose offsets expired, skips everything already in the topic",
                     "earliest for business events; keep latest only when old records don't matter")
        proto = str(self.get("group.protocol")[0] or "classic").lower()
        if proto == "consumer":
            for k in ("session.timeout.ms", "heartbeat.interval.ms"):
                if k in c:
                    self.add("warn", "not-with-consumer-protocol", k,
                             f"{k} is not supported with group.protocol=consumer: the broker's group.consumer.{k} controls it",
                             f"remove {k} from the client; set group.consumer.{k} on the broker (or per group) instead")
        else:
            st, hb = num(self.get("session.timeout.ms")[0]), num(self.get("heartbeat.interval.ms")[0])
            if st and hb and hb > st / 3:
                self.add("warn", "heartbeat-vs-session", "heartbeat.interval.ms",
                         f"heartbeat.interval.ms ({int(hb)}) is over a third of session.timeout.ms ({int(st)}): "
                         "one late heartbeat can evict the member", "heartbeat.interval.ms <= session.timeout.ms / 3")
            strat = str(self.get("partition.assignment.strategy")[0] or "")
            if strat and "cooperative" not in strat.lower():
                self.add("info", "eager-rebalance", "partition.assignment.strategy",
                         f"only eager assignors ({strat}): every rebalance stops the whole group",
                         "cooperative-sticky (librdkafka) or CooperativeStickyAssignor (Java), or group.protocol=consumer")
        mpr, mpi = num(self.get("max.poll.records")[0]), num(self.get("max.poll.interval.ms")[0])
        if self.ms_per_record and mpr and mpi:
            need = mpr * self.ms_per_record
            if need > mpi:
                self.add("error", "poll-interval", "max.poll.records",
                         f"{int(mpr)} records x {self.ms_per_record:g} ms = {need / 1000:.0f} s per poll, over max.poll.interval.ms "
                         f"({mpi / 1000:.0f} s): the member is evicted and the batch is processed again",
                         "lower max.poll.records, speed up the handler, or raise max.poll.interval.ms")
            elif need > 0.5 * mpi:
                self.add("warn", "poll-interval", "max.poll.records",
                         f"a full poll takes about {need / 1000:.0f} s, over half of max.poll.interval.ms; one slow call evicts the member",
                         "lower max.poll.records or raise max.poll.interval.ms")
        iso = str(self.get("isolation.level")[0] or "")
        if iso == "read_uncommitted":
            self.add("info", "read-uncommitted", "isolation.level",
                     "read_uncommitted also returns records from aborted transactions",
                     "isolation.level=read_committed if any producer upstream uses transactions")
        if "group.instance.id" not in c and "group.id" in c:
            self.add("info", "dynamic-membership", "group.instance.id",
                     "no group.instance.id: every restart in a rolling deploy triggers a rebalance",
                     "a stable group.instance.id per pod (static membership), if restarts are quick")

    # topic
    def topic(self):
        c = self.conf
        rf = num(c.get("replication.factor", c.get("default.replication.factor")))
        mir = num(self.get("min.insync.replicas")[0])
        if rf is None:
            self.add("info", "rf-unknown", None, "replication.factor not given: the broker default (1 unless changed) applies",
                     "set replication.factor=3 at creation")
        elif rf < 2:
            self.add("error", "rf-1", "replication.factor", "replication.factor=1: losing one broker or disk loses the partition",
                     "replication.factor=3")
        elif rf < 3:
            self.add("warn", "rf-2", "replication.factor",
                     "replication.factor=2: with min.insync.replicas=2 one broker down stops writes; with 1 an ack can live on one copy",
                     "replication.factor=3 with min.insync.replicas=2")
        if rf and mir:
            if mir >= rf:
                self.add("error", "min-isr-vs-rf", "min.insync.replicas",
                         f"min.insync.replicas={int(mir)} with replication.factor={int(rf)}: any single replica down stops acks=all writes",
                         "min.insync.replicas = replication.factor - 1")
            elif mir < 2 and rf >= 3:
                self.add("warn", "min-isr-1", "min.insync.replicas",
                         "min.insync.replicas=1: an acks=all write can be acknowledged while only the leader has it",
                         "min.insync.replicas=2 (with replication.factor=3)")
        if truthy(self.get("unclean.leader.election.enable")[0]):
            self.add("warn", "unclean-election", "unclean.leader.election.enable",
                     "an out-of-sync replica may become leader, losing acknowledged records",
                     "false, unless availability matters more than every record")
        pol = str(self.get("cleanup.policy")[0] or "")
        ret = num(self.get("retention.ms")[0])
        if "delete" in pol and ret is not None:
            if ret == -1 and num(c.get("retention.bytes", -1)) in (-1, None):
                self.add("info", "unbounded-retention", "retention.ms", "no time or size limit: disk grows until it's full",
                         "a retention.ms or retention.bytes limit, or tiered storage")
            elif 0 <= ret < 86_400_000:
                self.add("warn", "short-retention", "retention.ms",
                         f"retention is {ret / 3_600_000:.1f} h: a consumer down longer than that loses records it never read",
                         "keep at least the longest outage you plan to recover from")
        if "compact" in pol:
            self.add("info", "compaction-needs-keys", "cleanup.policy",
                     "compacted topics reject records without a key, and old values stay until the cleaner runs",
                     "key every record; delete with a tombstone (key, null value)")
            drm = num(self.get("delete.retention.ms")[0])
            if drm is not None and drm < 3_600_000:
                self.add("warn", "short-tombstones", "delete.retention.ms",
                         "tombstones are removed within the hour: a consumer that is behind may never see the delete",
                         "delete.retention.ms longer than your worst consumer lag")

    # any role
    def secrets(self):
        for k, v in self.conf.items():
            if k.startswith("security.protocol") or not SECRET_KEY.search(k):
                continue
            if k == "sasl.jaas.config":
                if JAAS_SECRET.search(v):
                    self.add("warn", "plaintext-secret", k, f"`{k}` holds a password in plain text (value not shown)",
                             "a config provider (${file:...} or ${env:...}) or a secrets manager")
            elif not PLACEHOLDER.match(v) and "${" not in v:
                self.add("warn", "plaintext-secret", k, f"`{k}` holds a secret in plain text (value not shown)",
                         "a config provider (${file:...} or ${env:...}) or a secrets manager")
        proto = self.conf.get("security.protocol", "").upper()
        boot = self.conf.get("bootstrap.servers", "")
        if boot and not re.search(r"localhost|127\.0\.0\.1", boot) and proto in ("", "PLAINTEXT", "SASL_PLAINTEXT"):
            self.add("warn", "no-tls", "security.protocol",
                     f"security.protocol={proto or 'PLAINTEXT (default)'} to a remote cluster: traffic and credentials go unencrypted",
                     "SASL_SSL or SSL")

    def run(self):
        getattr(self, self.role)()
        self.secrets()
        return self.findings


def cross_check(configs):
    """Rules that need two files: a producer and the topic it writes to."""
    out = []
    prods = [x for x in configs if x["role"] == "producer"]
    topics = [x for x in configs if x["role"] == "topic"]
    for p in prods:
        acks = str(p["conf"].get("acks", "all" if p["client"] in ("java", "librdkafka") else ""))
        for t in topics:
            mir = num(t["conf"].get("min.insync.replicas", 1))
            if acks in ("0", "1") and mir and mir >= 2:
                out.append({"severity": "warn", "rule": "acks-ignores-min-isr", "where": p["path"], "key": "acks",
                            "msg": f"{t['path']} sets min.insync.replicas={int(mir)}, but it only applies to acks=all; "
                                   f"with acks={acks} it protects nothing", "fix": "acks=all"})
    return out


def lint(paths, role="auto", client="java", ms_per_record=None):
    configs, findings = [], []
    for path in paths:
        conf, lines = read_config(path)
        r = role if role != "auto" else guess_role(conf)
        if not r:
            raise ValueError(f"{path}: can't tell if this is a producer, consumer or topic config; pass --role")
        configs.append({"path": path, "conf": conf, "role": r, "client": client})
        findings += Linter(path, conf, lines, r, client, ms_per_record).run()
    findings += cross_check(configs)
    order = {"error": 0, "warn": 1, "info": 2}
    findings.sort(key=lambda f: order[f["severity"]])
    return configs, findings


# ---------- size ----------

def size(a):
    avg = a.msgs_per_min / 60
    peak = avg * a.peak
    mb = a.bytes / 1e6                                  # decimal units: 1 KB = 1,000 bytes
    day_tb = a.msgs_per_min * 1440 * a.bytes / 1e12
    logical = day_tb * a.retention_days
    replicated = logical * a.rf
    provisioned = replicated * a.overhead / a.max_fill
    r = {
        "avg_msgs_per_s": avg, "peak_msgs_per_s": peak,
        "ingress_avg_MBps": avg * mb, "ingress_peak_MBps": peak * mb,
        "daily_logical_TB": day_tb, "retained_logical_TB": logical, "retained_replicated_TB": replicated,
        "provisioned_TB": provisioned, "replicated_after_compression_TB": replicated / a.compression,
        "peak_network_in_MBps": peak * mb * a.rf,                            # produce + (rf-1) replication fetches
        "peak_network_out_MBps": peak * mb * (a.rf - 1) + peak * mb * a.groups,
        "per_consumer_msgs_needed_at_peak": peak / a.partitions,
    }
    if a.per_consumer_msgs:
        need = math.ceil(peak / a.per_consumer_msgs)
        r["consumers_per_group_needed"] = need
        r["partitions_needed"] = max(need, a.partitions)
    if a.producers:
        r["msgs_per_s_per_producer"] = avg / a.producers
    return r


def print_size(r, a):
    f = lambda x: f"{x:,.1f}" if x < 1000 else f"{x:,.0f}"
    print(f"Assumptions: {a.msgs_per_min:,.0f} msgs/min, {a.bytes:,.0f} B each, RF {a.rf}, {a.retention_days:g} days, "
          f"peak {a.peak:g}x, {a.groups} consumer group(s), {a.partitions} partitions. Illustration, not a benchmark.")
    print(f"  average            {f(r['avg_msgs_per_s'])} msg/s   peak {f(r['peak_msgs_per_s'])} msg/s")
    print(f"  ingress            {f(r['ingress_avg_MBps'])} MB/s avg, {f(r['ingress_peak_MBps'])} MB/s peak")
    print(f"  daily volume       {r['daily_logical_TB']:.1f} TB   retained {r['retained_logical_TB']:.1f} TB, "
          f"x RF = {r['retained_replicated_TB']:.1f} TB")
    print(f"  provision          {r['provisioned_TB']:.1f} TB (x{a.overhead:g} overhead, disks at most {a.max_fill:.0%} full)"
          + (f"; {r['replicated_after_compression_TB']:.1f} TB replicated at {a.compression:g}:1 compression"
             if a.compression != 1 else ""))
    print(f"  peak network       in {f(r['peak_network_in_MBps'])} MB/s (produce + replication), "
          f"out {f(r['peak_network_out_MBps'])} MB/s (replication + {a.groups} group(s))")
    print(f"  per partition      {f(r['per_consumer_msgs_needed_at_peak'])} msg/s each consumer must handle at peak "
          f"with {a.partitions} partitions")
    if "consumers_per_group_needed" in r:
        print(f"  consumers          at {a.per_consumer_msgs:,.0f} msg/s each: {r['consumers_per_group_needed']} per group, "
              f"so at least {r['partitions_needed']} partitions (a partition feeds one consumer per group)")
    if "msgs_per_s_per_producer" in r:
        print(f"  per producer       {r['msgs_per_s_per_producer']:.2f} msg/s: batches stay tiny; funnel through fewer producers")
    print("  brokers            >= max(replicated bytes / usable disk per broker, peak egress / NIC budget, "
          "partition replicas / per-broker limit), plus room to lose one broker or zone")


# ---------- main ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    li = sub.add_parser("lint")
    li.add_argument("files", nargs="+")
    li.add_argument("--role", choices=("auto", "producer", "consumer", "topic"), default="auto")
    li.add_argument("--client", choices=("java", "librdkafka", "other"), default="java",
                    help="whose defaults to assume for unset keys: java, librdkafka (confluent-kafka), or other (don't assume)")
    li.add_argument("--ms-per-record", type=float, help="handler time per record, to check max.poll.interval.ms")
    li.add_argument("--json", action="store_true")
    li.add_argument("--fail-on", choices=("error", "warn"), default="error")
    sz = sub.add_parser("size")
    sz.add_argument("--msgs-per-min", type=float, required=True)
    sz.add_argument("--bytes", type=float, required=True, help="average record size in bytes")
    sz.add_argument("--rf", type=int, default=3)
    sz.add_argument("--retention-days", type=float, default=7)
    sz.add_argument("--peak", type=float, default=5, help="peak / average")
    sz.add_argument("--groups", type=int, default=1, help="consumer groups reading everything")
    sz.add_argument("--partitions", type=int, default=12)
    sz.add_argument("--per-consumer-msgs", type=float, help="msgs/s one consumer instance handles (measure it)")
    sz.add_argument("--compression", type=float, default=1, help="expected ratio, e.g. 3 for 3:1")
    sz.add_argument("--overhead", type=float, default=1.1, help="batch headers, indexes")
    sz.add_argument("--max-fill", type=float, default=0.7, help="highest disk fill you accept")
    sz.add_argument("--producers", type=float)
    sz.add_argument("--json", action="store_true")
    de = sub.add_parser("defaults")
    de.add_argument("--role", choices=("producer", "consumer", "topic"))
    de.add_argument("--client", choices=("java", "librdkafka"), default="java")
    a = ap.parse_args(argv)

    if a.cmd == "defaults":
        if a.client == "librdkafka":
            print(f"librdkafka client defaults, from {LIB_SOURCE}. Topic settings are broker-side: see --client java.")
            table = LIBRDKAFKA
        else:
            print(f"Java client and broker defaults, from the {SOURCE}. Other clients differ.")
            table = DEFAULTS
        for role, d in table.items():
            if a.role and role != a.role:
                continue
            print(f"\n{role}")
            for k, v in d.items():
                print(f"  {k:40} {v}")
        return 0
    if a.cmd == "size":
        if min(a.msgs_per_min, a.bytes, a.rf, a.partitions, a.compression, a.max_fill) <= 0 or a.max_fill > 1:
            print("size: values must be positive and --max-fill at most 1", file=sys.stderr)
            return 2
        r = size(a)
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            print_size(r, a)
        return 0
    try:
        configs, findings = lint(a.files, a.role, a.client, a.ms_per_record)
    except (OSError, ValueError) as e:
        print(f"lint: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"files": [{"path": c["path"], "role": c["role"]} for c in configs], "client": a.client,
                          "findings": findings}, indent=2))
    else:
        errs = sum(f["severity"] == "error" for f in findings)
        warns = sum(f["severity"] == "warn" for f in findings)
        print(", ".join(f"{c['path']} ({c['role']})" for c in configs) + f": {errs} error(s), {warns} warning(s)"
              + {"java": "", "librdkafka": "  [librdkafka defaults]", "other": "  [unset keys not assumed: --client other]"}[a.client])
        for f in findings:
            print(f"  [{f['severity']}] {f['where']} {f['rule']}: {f['msg']}\n          fix: {f['fix']}")
    bad = {"error"} if a.fail_on == "error" else {"error", "warn"}
    return 1 if any(f["severity"] in bad for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
