---
name: streaming-parity
description: Test and reconcile event-driven pipelines (Kafka, Kafka Streams, Pub/Sub, Spark Structured Streaming, Dataflow) - replayable event fixtures with duplicates, out-of-order and late events, schema evolution checks, windowed aggregate parity and idempotent sinks. Use when a pipeline is streaming or near-real-time.
---

# Streaming parity

1. Event fixtures in `fixtures/events/` from a generator with a fixed seed: in-order, duplicated
   (same key and event id), out of order within the watermark, late beyond it, poison messages
   (bad schema), and a key with high volume (skew). Check: each case is labelled in the file.
2. Schema: the schema files (Avro, Protobuf or JSON Schema) live in `schemas/`; check a change is
   backward compatible with the registry's compatibility mode before code depends on it.
   Check: a test loads every fixture with the current schema and the previous one.
3. Run the pipeline against an embedded or containerised broker (localhost or the compose
   broker), never a shared cluster. Feed the fixtures, wait for the watermark, read the sink.
4. Assert: exactly the expected rows in the sink after duplicates (idempotent writes keyed by
   event id); windowed aggregates equal the batch computation over the same events; late events
   go where plan.md says (dropped, side output, or correction); poison messages land in the
   dead-letter topic or table with a reason.
5. Restart test: stop mid-stream, restart from the checkpoint or committed offsets, and check the
   sink has no gaps and no duplicates. Check: the counts match the no-restart run.
6. Write the results into parity-report.md with `Result: PASS|FAIL`.

## When it fails

| Symptom | Fix |
|---|---|
| Totals differ only around window edges | Event time vs processing time, or the time zone of the window boundary; align with the legacy batch cut-off |
| Duplicates after restart | Sink isn't idempotent: MERGE on event id, or transactional writes with the broker's exactly-once setting |
| Test flaky on timing | Drive time with the framework's test clock or watermark control, not `sleep` |
