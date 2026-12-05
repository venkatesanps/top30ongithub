"""Tests for kafka-design-check (kafka_kit.py) and the kafka-reviewer agent: each rule fires on a
config that breaks it and stays quiet on a safe one, defaults match the Kafka 4.x reference,
--client other doesn't assume Java defaults, secrets are never printed, and size reproduces the
worked capacity example from the sheets.

python3 tests/kafka_check/test_kafka_kit.py   (no dependencies, no network, no cluster)
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-data/skills/kafka-design-check"
SCRIPT = SK / "scripts/kafka_kit.py"
EX = SK / "examples"


def kk_defaults_lib():
    sys.path.insert(0, str(SCRIPT.parent))
    import kafka_kit as kk
    p, c = kk.LIBRDKAFKA["producer"], kk.LIBRDKAFKA["consumer"]
    return (p["enable.idempotence"] == "false" and p["acks"] == "-1" and p["partitioner"] == "consistent_random"
            and p["delivery.timeout.ms"] == "300000" and p["batch.size"] == "1000000"
            and c["isolation.level"] == "read_committed" and c["partition.assignment.strategy"] == "range,roundrobin"
            and c["auto.offset.reset"] == "latest" and c["session.timeout.ms"] == "45000")


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL)


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    td = Path(tempfile.mkdtemp())

    def lint(text, *extra, name="c.properties"):
        f = td / name
        f.write_text(text)
        r = run("lint", f, "--json", *extra)
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = {"findings": [], "files": []}
        return r.returncode, {x["rule"] for x in out["findings"]}, out, r

    # ---- producer ----
    _, rules, _, _ = lint("acks=0\nkey.serializer=x\n")
    check("acks-0" in rules, "acks=0 is flagged")
    rc, rules, _, _ = lint("acks=1\nkey.serializer=x\n")
    check("acks-1" in rules and "idempotence-silently-off" in rules, "acks=1 flagged and idempotence silently off")
    rc, rules, _, _ = lint("acks=1\nenable.idempotence=true\nkey.serializer=x\n")
    check(rc == 1 and "idempotence-conflict" in rules, "explicit idempotence with acks=1 is an error")
    _, rules, _, _ = lint("max.in.flight.requests.per.connection=6\nkey.serializer=x\n")
    check("idempotence-silently-off" in rules and "reorder-on-retry" in rules, "6 in flight: idempotence off, reordering")
    _, rules, _, _ = lint("enable.idempotence=false\nkey.serializer=x\n")
    check("idempotence-off" in rules and "reorder-on-retry" in rules, "idempotence off: duplicates and reordering")
    _, rules, _, _ = lint("enable.idempotence=false\ntransactional.id=t1\nkey.serializer=x\n")
    check("transactions-need-idempotence" in rules, "transactions without idempotence")
    rc, rules, _, _ = lint("delivery.timeout.ms=20000\nkey.serializer=x\n")
    check(rc == 1 and "delivery-timeout" in rules, "delivery.timeout.ms < linger + request timeout is an error")
    _, rules, _, _ = lint("delivery.timeout.ms=35005\nkey.serializer=x\n")
    check("delivery-timeout" not in rules, "delivery.timeout.ms = 5 + 30000 + 5 is fine")
    rc, rules, out, _ = lint((EX / "safe-producer.properties").read_text())
    check(rc == 0 and not [f for f in out["findings"] if f["severity"] != "info"], "safe producer: no errors or warnings")
    check("acks-1" not in rules and "idempotence-off" not in rules, "Java defaults (acks=all, idempotence on) pass")

    # ---- client other: no assumed defaults ----
    _, rules, out, _ = lint("key.serializer=x\nlinger.ms=10\n", "--client", "other")
    unset = {f["key"] for f in out["findings"] if f["rule"] == "unset-key"}
    check({"acks", "enable.idempotence"} <= unset and "reorder-on-retry" not in rules,
          "--client other reports unset acks/idempotence instead of assuming Java's")

    # ---- librdkafka (confluent-kafka) defaults ----
    _, rules, out, _ = lint("bootstrap.servers=localhost:9092\nkey.serializer=x\n", "--client", "librdkafka")
    check({"idempotence-off", "reorder-on-retry", "partitioner-mismatch"} <= rules and "unset-key" not in rules,
          "librdkafka: idempotence off by default, reordering, CRC-32 partitioner")
    check(any("librdkafka's default" in f["msg"] for f in out["findings"]), "says the default is librdkafka's")
    _, rules, _, _ = lint("enable.idempotence=true\npartitioner=murmur2_random\nkey.serializer=x\n", "--client", "librdkafka")
    check(not rules & {"idempotence-off", "idempotence-conflict", "reorder-on-retry", "partitioner-mismatch"},
          "librdkafka: idempotence on lowers in-flight itself; murmur2 matches Java")
    rc, rules, _, _ = lint("enable.idempotence=true\nacks=1\nkey.serializer=x\n", "--client", "librdkafka")
    check(rc == 1 and "idempotence-conflict" in rules, "librdkafka: idempotence with acks=1 won't start")
    rc, rules, _, _ = lint("enable.idempotence=true\nmax.in.flight.requests.per.connection=10\nkey.serializer=x\n", "--client", "librdkafka")
    check("idempotence-conflict" in rules, "librdkafka: explicit in-flight above 5 conflicts")
    _, rules, _, _ = lint("delivery.timeout.ms=20000\nkey.serializer=x\n", "--client", "librdkafka")
    check("delivery-timeout" not in rules, "the Java-only delivery timeout rule stays off for librdkafka")
    _, rules, _, _ = lint("group.id=g\n", "--client", "librdkafka")
    check({"eager-rebalance", "auto-commit", "offset-reset-latest"} <= rules and "read-uncommitted" not in rules,
          "librdkafka consumer: range,roundrobin is eager; read_committed is its default")
    _, rules, _, _ = lint("group.id=g\npartition.assignment.strategy=cooperative-sticky\n", "--client", "librdkafka")
    check("eager-rebalance" not in rules, "cooperative-sticky passes")
    check(kk_defaults_lib(), "librdkafka defaults match CONFIGURATION.md (checked Dec 2026)")

    # ---- consumer ----
    rc, rules, _, _ = lint("group.id=g\nenable.auto.commit=true\n", "--ms-per-record", "800")
    check(rc == 1 and "auto-commit" in rules and "poll-interval" in rules, "auto-commit and a poll budget over 5 min")
    _, rules, _, _ = lint("group.id=g\nenable.auto.commit=false\n", "--ms-per-record", "1")
    check("auto-commit" not in rules and "poll-interval" not in rules, "manual commit and a fast handler pass")
    _, rules, _, _ = lint("group.id=g\nsession.timeout.ms=10000\nheartbeat.interval.ms=5000\n")
    check("heartbeat-vs-session" in rules, "heartbeat over a third of the session timeout")
    _, rules, _, _ = lint("group.id=g\ngroup.protocol=consumer\nsession.timeout.ms=10000\n")
    check("not-with-consumer-protocol" in rules and "heartbeat-vs-session" not in rules,
          "session.timeout.ms with group.protocol=consumer")
    _, rules, _, _ = lint("group.id=g\npartition.assignment.strategy=org.apache.kafka.clients.consumer.RangeAssignor\n")
    check("eager-rebalance" in rules, "eager-only assignor")
    _, rules, _, _ = lint("group.id=g\n")
    check("eager-rebalance" not in rules and "offset-reset-latest" in rules,
          "default assignors include cooperative; default offset reset is latest")

    # ---- topic ----
    rc, rules, _, _ = lint("replication.factor=1\ncleanup.policy=delete\n")
    check(rc == 1 and "rf-1" in rules, "replication factor 1 is an error")
    rc, rules, _, _ = lint("replication.factor=3\nmin.insync.replicas=3\n")
    check(rc == 1 and "min-isr-vs-rf" in rules, "min.insync.replicas = RF is an error")
    _, rules, _, _ = lint("replication.factor=3\nmin.insync.replicas=2\nretention.ms=604800000\n")
    check(not rules & {"rf-1", "rf-2", "min-isr-vs-rf", "min-isr-1", "short-retention"}, "RF 3, min ISR 2, 7 days pass")
    _, rules, _, _ = lint("replication.factor=3\nunclean.leader.election.enable=true\nretention.ms=3600000\n")
    check({"unclean-election", "short-retention", "min-isr-1"} <= rules, "unclean election, 1 h retention, default min ISR 1")
    _, rules, _, _ = lint("replication.factor=3\nmin.insync.replicas=2\ncleanup.policy=compact\ndelete.retention.ms=60000\n")
    check({"compaction-needs-keys", "short-tombstones"} <= rules, "compaction notes and short tombstone retention")

    # ---- across files ----
    p, t = td / "p.properties", td / "t.properties"
    p.write_text("acks=1\nkey.serializer=x\n")
    t.write_text("replication.factor=3\nmin.insync.replicas=2\n")
    out = json.loads(run("lint", p, t, "--json").stdout)
    check(any(f["rule"] == "acks-ignores-min-isr" for f in out["findings"]), "min ISR on the topic is useless with acks=1")

    # ---- secrets ----
    r = run("lint", EX / "risky-producer.properties")
    check("not-a-real-password" not in r.stdout + r.stderr and "plaintext-secret" in r.stdout, "plaintext secret flagged, value never printed")
    check("no-tls" in r.stdout, "SASL_PLAINTEXT to a remote cluster flagged")
    r = run("lint", EX / "safe-producer.properties")
    check("plaintext-secret" not in r.stdout, "${env:...} placeholders are not secrets")
    _, rules, out, _ = lint("schema.registry.url=https://sr.example.com\nbasic.auth.user.info=svc:hunter2\nkey.serializer=x\n")
    check("plaintext-secret" in rules and "hunter2" not in json.dumps(out), "Schema Registry credentials flagged, not echoed")
    _, rules, _, _ = lint("sasl.oauthbearer.token.endpoint.url=https://idp.example.com/token\nkey.serializer=x\n")
    check("plaintext-secret" not in rules, "a token endpoint URL is not a secret")

    # ---- input handling ----
    rc, _, _, r = lint("foo=bar\n")
    check(rc == 2 and "--role" in r.stderr, "unknown role asks for --role")
    rc, rules, out, _ = lint('{"acks": "0", "key.serializer": "x"}', name="c.json")
    check("acks-0" in rules and out["files"][0]["role"] == "producer", "JSON configs work")
    rc, rules, out, _ = lint("acks=all\n", "--role", "producer")
    check(out["files"][0]["role"] == "producer", "--role overrides detection")

    # ---- defaults match the Kafka 4.4 reference (checked Dec 2026) ----
    sys.path.insert(0, str(SCRIPT.parent))
    import kafka_kit as kk
    d = kk.DEFAULTS
    check(d["producer"]["linger.ms"] == "5" and d["producer"]["acks"] == "all" and d["producer"]["enable.idempotence"] == "true"
          and d["producer"]["delivery.timeout.ms"] == "120000" and d["producer"]["batch.size"] == "16384",
          "producer defaults")
    check(d["consumer"]["session.timeout.ms"] == "45000" and d["consumer"]["group.protocol"] == "classic"
          and d["consumer"]["max.poll.interval.ms"] == "300000" and d["consumer"]["auto.offset.reset"] == "latest",
          "consumer defaults")
    check(d["topic"]["min.insync.replicas"] == "1" and d["topic"]["delete.retention.ms"] == "86400000", "topic defaults")
    check("4.4" in run("defaults").stdout, "defaults name their source version")

    # ---- size reproduces the sheets' worked example ----
    r = run("size", "--msgs-per-min", 10_000_000, "--bytes", 1000, "--rf", 3, "--retention-days", 7, "--peak", 5,
            "--groups", 3, "--partitions", 20, "--per-consumer-msgs", 5000, "--compression", 3, "--producers", 1_000_000, "--json")
    s = json.loads(r.stdout)
    check(round(s["avg_msgs_per_s"]) == 166_667 and round(s["peak_msgs_per_s"]) == 833_333, "166,667 and 833,333 msg/s")
    check(round(s["daily_logical_TB"], 1) == 14.4 and round(s["retained_logical_TB"], 1) == 100.8
          and round(s["retained_replicated_TB"], 1) == 302.4, "14.4 TB/day, 100.8 TB, 302.4 TB replicated")
    check(round(s["provisioned_TB"]) == 475 and round(s["replicated_after_compression_TB"], 1) == 100.8, "475 TB provisioned, 100.8 at 3:1")
    check(round(s["peak_network_in_MBps"]) == 2500 and round(s["peak_network_out_MBps"]) == 4167, "2.5 GB/s in, 4.2 GB/s out")
    check(round(s["per_consumer_msgs_needed_at_peak"]) == 41_667 and s["consumers_per_group_needed"] == 167,
          "41.7k msg/s per consumer with 20 partitions; 167 consumers")
    check(round(s["msgs_per_s_per_producer"], 2) == 0.17, "0.17 msg/s per producer")
    check(run("size", "--msgs-per-min", 1, "--bytes", 1, "--max-fill", 1.5).returncode == 2, "bad sizing input refused")

    # ---- skill and agent files ----
    skill = (SK / "SKILL.md").read_text()
    check("never connects to a cluster" in skill.lower() and "--client other" in skill and "Queues for Kafka" in skill,
          "SKILL.md: no cluster, client caveat, share groups")
    agent = (ROOT / "plugins/top30-data/agents/kafka-reviewer.md").read_text()
    m = re.match(r"---\n(.*?)\n---\n", agent, re.S)
    fm = dict(l.split(": ", 1) for l in m.group(1).splitlines())
    check(fm["name"] == "kafka-reviewer" and {t.strip() for t in fm["tools"].split(",")} == {"Read", "Grep", "Glob", "Bash"},
          "agent is read-only")
    check("**No cluster.**" in agent and "Never repeat a secret" in agent and "kafka_kit.py" in agent
          and "where exactly-once stops" in agent, "agent rules: no cluster, no secrets, uses the linter, EOS boundary")
    for ex in EX.iterdir():
        check("Example only" in ex.read_text().splitlines()[0], f"{ex.name} is marked as an example")

    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
