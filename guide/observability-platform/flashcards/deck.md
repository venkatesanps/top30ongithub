# Logging and monitoring platform

Observability platform design: instrumentation, collection, the signals, Kafka ingestion, storage, correlation, alerting and SLOs, security, capacity. Checked November 2026.

1. The pipeline: instrumentation → _____ → ingestion → processing → storage → query → dashboards → alerting.
   - The pipeline: instrumentation → **collection** → ingestion → processing → storage → query → dashboards → alerting.
   - _tags: pipeline; source: README.md, 1_
2. **Monitoring vs observability, in one line each?**
   - Monitoring tracks indicators chosen in advance; observability lets you ask new questions of existing telemetry
   - _tags: pipeline; source: README.md, 1_
3. **What should an SDK do when its export queue is full?**
   - Drop and count the drop; never block or crash the request
   - _tags: instrumentation; source: README.md, 2_
4. **What does the OpenTelemetry API do with no SDK installed?**
   - Nothing: it's a no-op
   - _tags: instrumentation; source: README.md, 2_
5. **Switching observability vendor means changing what?**
   - Exporter config, not application code
   - _tags: instrumentation; source: README.md, 2_
6. **OTLP default ports?**
   - 4317 gRPC, 4318 HTTP
   - _tags: collection; source: README.md, 3_
7. **Which Collector processor goes first, and which last?**
   - memory_limiter first, batch last
   - _tags: collection; source: README.md, 3_
8. **Agent, sidecar or gateway: which one does tail sampling and central redaction?**
   - Gateway (a Deployment behind a load balancer)
   - _tags: collection; source: README.md, 3_
9. **Tail sampling on N gateways needs what in front?**
   - A load-balancing exporter tier that routes by trace_id
   - _tags: collection, traces; source: README.md, 3_
10. **What drives the cost of logs, metrics and traces?**
   - Bytes ingested and indexed; active series; spans kept after sampling
   - _tags: signals, cost; source: README.md, 4_
11. **Elasticsearch vs Loki: what does each index?**
   - Elasticsearch every field; Loki only labels (content is scanned)
   - _tags: logs, storage; source: README.md, 4_
12. **Read a counter with which PromQL functions?**
   - rate() or increase()
   - _tags: metrics; source: README.md, 4_
13. **Histogram or summary for a fleet-wide p95?**
   - Histogram: summaries can't be aggregated across instances
   - _tags: metrics; source: README.md, 4_
14. **50 routes × 3 methods × 5 statuses × 200 pods = how many series?**
   - 150,000
   - _tags: metrics, cardinality; source: README.md, 4_
15. **Name four things never to use as metric labels.**
   - user_id, request_id, email, raw URL
   - _tags: metrics, cardinality; source: README.md, 4_
16. **What does a failed Prometheus scrape give you for free?**
   - up == 0, a health check
   - _tags: metrics; source: README.md, 4_
17. **What is Pushgateway for?**
   - Batch jobs only
   - _tags: metrics; source: README.md, 4_
18. traceparent = version - _____ - _____ - flags.
   - traceparent = version - **trace-id (16 bytes)** - **parent span-id (8 bytes)** - flags.
   - _tags: traces; source: README.md, 4_
19. **Head vs tail sampling: the main trade-off?**
   - Head is cheap and stateless but blind; tail keeps errors and slow traces but needs buffering
   - _tags: traces; source: README.md, 4_
20. **Why key trace topics by trace_id in Kafka?**
   - So a whole trace lands on one consumer
   - _tags: ingestion, traces; source: README.md, 5_
21. **Consumers beyond the partition count add what?**
   - Nothing: each partition goes to one consumer per group
   - _tags: ingestion; source: README.md, 5_
22. **Storage is down: what do consumers do?**
   - Stop committing offsets and retry with bounded backoff; data waits in Kafka
   - _tags: ingestion, failure; source: README.md, 5_
23. **Alert on consumer lag in what unit?**
   - Seconds, compared with retention headroom
   - _tags: ingestion, failure; source: README.md, 5_
24. **The rule about buffers and retries?**
   - Every queue has a size, every retry a deadline, every drop is counted
   - _tags: ingestion, failure; source: README.md, 5_
25. **Redact before or after indexing?**
   - Before: an indexed, replicated secret is very hard to purge
   - _tags: processing, security; source: README.md, 6_
26. **Prometheus local storage: block size and default retention?**
   - 2-hour blocks, 15 days
   - _tags: storage, metrics; source: README.md, 6_
27. **How does Tempo find a trace by ID?**
   - Bloom filters over trace blocks in object storage
   - _tags: storage, traces; source: README.md, 6_
28. **Which metrics should you keep at 100%?**
   - All of them: they're already aggregated
   - _tags: storage, cost; source: README.md, 6_
29. **How does a 30-day dashboard stay fast?**
   - The query frontend splits by day, runs pieces in parallel and caches them
   - _tags: query; source: README.md, 7_
30. **What attaches a trace_id to a histogram bucket?**
   - An exemplar
   - _tags: correlation; source: README.md, 8_
31. **How does trace context cross a Kafka hop?**
   - Copy traceparent into the message headers
   - _tags: correlation; source: README.md, 8_
32. **Alert rule states, in order?**
   - Inactive → pending → firing (after the for: duration)
   - _tags: alerting; source: README.md, 9_
33. **Alert vs incident?**
   - An alert is a rule that held true; an incident is user impact managed by people
   - _tags: alerting; source: README.md, 9_
34. **SLO 99.9% over 30 days: error budget as time?**
   - 43.2 minutes of full outage
   - _tags: slo; source: README.md, 9_
35. **Burn rate formula?**
   - Observed error rate ÷ (1 − SLO)
   - _tags: slo; source: README.md, 9_
36. **Fast-burn page: burn rate and windows?**
   - 14.4× over 1 h AND 5 m (2% of budget)
   - _tags: slo; source: README.md, 9_
37. **Which method do you alert on, and which do you debug with?**
   - Alert on RED (rate, errors, duration); debug with USE
   - _tags: alerting; source: README.md, 9_
38. **What is a dead man's switch?**
   - An always-firing alert to an external heartbeat that pages when it stops
   - _tags: meta; source: README.md, 11_
39. **10,000 instances × 100 events/s × 500 B is how much a day?**
   - 43.2 TB (500 MB/s)
   - _tags: capacity; source: README.md, 11_
40. **What replaced the Span Event API in 2026?**
   - Emitting events through the Logs API
   - _tags: changes, traces; source: README.md, What's changed_
41. **What's OpenTelemetry's fourth signal, and its status?**
   - Profiles, public alpha since March 2026
   - _tags: changes; source: README.md, What's changed_
