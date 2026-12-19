# Playbook: build or migrate a streaming pipeline

For: event-driven ingestion and processing with Kafka, Kafka Streams, Pub/Sub, Spark Structured
Streaming or Dataflow, often replacing a batch job. Type: `pipeline`.

1. discovery: the batch logic being replaced (if any), event sources and their schemas, ordering
   and keys, volumes and peaks, consumers and their latency needs.
2. planner: topics and partitioning key, delivery guarantee, event-time windows and watermark,
   late-event rule, dead-letter handling, idempotent sink key, schema compatibility mode, how
   the stream's results reconcile to the batch, cutover with a parallel run, Rollback.
3. test-engineer: event fixtures and tests with the `streaming-parity` skill (duplicates, out of
   order, late, poison, skew, restart); tests fail first.
4. data-engineer: the pipeline against a local or compose broker; schemas in `schemas/`.
5. reconciler: windowed aggregates against the batch computation over the same events, and sink
   counts against source counts by key.
6. reviewer, risk-reviewer, documenter (runbook: lag alerts, replay procedure, DLQ handling).
7. Person: approvals, evidence, pull request; topics, ACLs and deployments go through the
   platform's change process.

Done when: restart and duplicate tests pass, the stream reconciles to batch, and the evidence is
COMPLETE.
