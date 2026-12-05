# Logging and monitoring platform: a study guide (checked November 2026)

Built from a five-sheet "Logging & Monitoring platform — system design series" (hand-drawn
reference sheets, dated 30 November 2026). It's a generic design in the style of Datadog,
Grafana, Prometheus, ELK and Splunk, and its numbers are illustrative assumptions.

**Verdict:** accurate.
- **Every number checks out:** the capacity sums, the cardinality blow-up, the error budget and
  the burn-rate table.
- **So do the protocol details:** `traceparent`, OTLP ports and the Collector's processor order.
- **Two points are out of date, and one technique is missing.** See
  [What's changed since the sheets](#whats-changed-since-the-sheets).

This guide keeps the sheets' order, rewritten as one section per idea. Each section ends with
the mistake people make most often.

## How to use this

| Step | Time | What |
|---|---|---|
| 1. Read this page | 60 min | Sections 1–12 |
| 2. Look at the two [figures](figures/) | 5 min | The incident walk-through and the burn-rate alerts |
| 3. Drill the [flashcards](flashcards/) | 10 min a day | 41 cards. [`deck.html`](flashcards/deck.html) works in a browser (Space to flip, 1/2 to grade) and on the [field guide site](https://venkatesanps.github.io/top30ongithub/observability-platform/flashcards/deck.html); [`deck.anki.txt`](flashcards/deck.anki.txt) imports into Anki; [`deck.md`](flashcards/deck.md) reads anywhere |
| 4. Answer the [self-check](#self-check-8-scenarios) | 20 min | Eight scenarios, answers folded |
| 5. Get tutored | 20 min a session | Ask the [`socratic-tutor`](../../plugins/top30-learn/skills/socratic-tutor/) skill: "teach me observability using guide/observability-platform/README.md". It quizzes you one question at a time and tracks a 0-5 level per section |

## 1. The pipeline and the difference between monitoring and observability

Every signal walks the same eight stops; only the stores differ:

```mermaid
flowchart LR
  I[Instrumentation] --> C[Collection] --> G[Ingestion] -.-> P[Processing] --> S[(Storage)]
  S --> Q[Query engine] --> D[Dashboards] --> A[Alerting]
```

- **Monitoring:** tracking health indicators you chose in advance. It answers questions you knew
  to ask ("is the error rate up?").
- **Observability:** a property of your telemetry. You can ask new questions of data you already
  have ("why are only Android users on v2.3 slow since 10:30?") without shipping new code.

**Mistake:** buying an observability tool and calling it done. Observability depends on what
your services emit, mainly rich context and shared IDs. Section 9 shows why.

## 2. Instrumentation: where telemetry is born

- **The layers inside a process:**
  - **API:** stable and vendor-neutral, and does nothing if no SDK is installed.
  - **SDK:** samplers, batch processors, exporters.
  - **Instrumentation libraries:** HTTP, gRPC, JDBC, Redis and Kafka clients.
  - **Custom spans and metrics:** your own, such as `charge_card` or `payments_failed_total`.
- **Automatic instrumentation:** an agent hooks frameworks at startup, such as the Java agent or
  Python's `opentelemetry-instrument`.
- **Switching backends** means changing exporter config, not application code.
- **Three signals in, one rule:** structured logs (JSON with `trace_id` injected), pre-aggregated
  metrics with small bounded label sets, and one span per unit of work.
- **The rule:** the SDK exports in the background with a bounded queue. When the queue is full,
  it drops and counts the drop. Telemetry must never block or crash the request.

**Mistake:** synchronous export on the request path. A slow collector then becomes a slow
checkout.

## 3. Collection: the OpenTelemetry Collector

| Pattern | Where | Use it for |
|---|---|---|
| **Agent (DaemonSet)** | one per node | local logs, host and kubelet metrics, Kubernetes metadata; cheap first pass |
| **Sidecar** | one per pod | strongest isolation; where DaemonSets aren't allowed |
| **Gateway (Deployment)** | a stateless pool behind a load balancer | central redaction, tail sampling, credentials, routing |

- **Pipeline shape:** receivers (OTLP on 4317 gRPC and 4318 HTTP, Prometheus, filelog), then
  processors, then exporters.
- **Processor order matters:**
  1. `memory_limiter` first, so the collector refuses data before it runs out of memory.
  2. `resourcedetection` and `attributes`.
  3. `filter` and sampling.
  4. `batch` last.
- **Exporters:** each has a bounded sending queue and retry with a maximum elapsed time.

**Mistake:** tail sampling on N gateway replicas without routing. Every span of a trace must
reach the same replica, so put a load-balancing exporter tier in front that routes by
`trace_id`.

## 4. The signals and what each costs

| Signal | Shape | Answers | Cost grows with | Typical stores |
|---|---|---|---|---|
| **Logs** | timestamped events with fields | "what exactly happened here?" | bytes ingested and indexed | Elasticsearch/OpenSearch, Loki |
| **Metrics** | numbers per time series, pre-aggregated | "is it healthy? how much? trend?" | number of active series | Prometheus, Mimir, Thanos, VictoriaMetrics |
| **Traces** | a tree of timed spans across services | "where did this request spend its time?" | spans kept after sampling | Tempo, Jaeger |
| **Profiles** (new, alpha) | sampled stack traces | "which function burns the CPU?" | profiles kept | see [section 12](#whats-changed-since-the-sheets) |

### Logs

- **Processing, in the collector or consumer:**
  - parse (regex, grok, JSON) and decode nested fields;
  - normalize timestamps to UTC;
  - enrich with Kubernetes and deploy metadata;
  - redact PII, tokens and card data;
  - filter debug and health-check lines;
  - dedup retried batches by event ID;
  - route by tenant and retention.
- **Storage choice:**
  - **Elasticsearch** indexes every field, so ad-hoc search is fast, but you pay for index size,
    heap and shards.
  - **Loki** indexes only labels and scans compressed chunks in object storage, so ingest is cheap
    and content search is brute force.
- **Retention:** hot (SSD, indexed), then warm, then cold (object storage), then delete, moved
  automatically by index lifecycle management.

### Metrics

| Type | Behaves | Use for |
|---|---|---|
| Counter | only goes up (resets on restart); read with `rate()` | requests, errors, bytes |
| Gauge | goes up and down | memory, queue depth |
| Histogram | counts per bucket; percentiles at query time, **aggregatable across pods** | latency, payload size |
| Summary | quantiles computed in the client; **can't be aggregated** across instances | legacy, single process |

- **Series count = the product of distinct label values.** 50 routes × 3 methods × 5 statuses ×
  200 pods = 150,000 series. Add `user_id` with a million users and that becomes 150 billion.
- **Never use `user_id`, `request_id`, an email or a raw URL as a label.** Put them in logs, span
  attributes or exemplars.
- **Pull or push:**
  - **Pull** (Prometheus's default) scrapes `/metrics` every 15–60 s, and a failed scrape gives
    `up == 0`, a free health check.
  - **Push** is for OTLP from SDKs, `remote_write` to Mimir or Thanos, and Pushgateway, which is
    for batch jobs only.

### Traces

- **Context propagation:** the W3C `traceparent` header rides along every hop:
  `00-<trace-id: 16 bytes>-<parent span-id: 8 bytes>-<flags: 01 = sampled>`. The SDK injects it
  on outgoing calls and extracts it on incoming ones.
- **Sampling:**
  - **Head sampling** decides at the root span (for example keep 10%). It's cheap and stateless,
    but blind, so it can drop the rare error.
  - **Tail sampling** decides after the trace completes (a wait of about 10–30 s), so it keeps
    all errors and slow traces. It costs buffering and needs trace-ID routing (section 3).

**Mistake:** treating a histogram and a summary as interchangeable. Only histograms give you a
fleet-wide p95.

## 5. Ingestion and the message broker

- **Kafka is optional.** It's one architectural choice, not a requirement.
- **What a broker in the middle buys:**
  - producers are decoupled from storage;
  - deploy storms and incident log floods are absorbed;
  - one stream fans out to an indexer, an archiver and a stream analyzer;
  - you can replay after a parser bug.
- **What it costs:** another stateful cluster and one more hop. Small platforms export straight
  to the stores.
- **How it behaves:**
  - **Partitions** are the unit of parallelism and ordering. Key traces by `trace_id`, so a whole
    trace lands on one consumer.
  - **Consumer groups:** each partition goes to exactly one consumer in a group, so consumers
    beyond the partition count add nothing.
  - **Buffering:** Kafka retention (for example 24–72 h) turns a storage outage into lag.

| Situation | Response |
|---|---|
| Consumers fall behind | scale consumers (≤ partitions), bigger batches, alert on lag in **seconds** |
| Storage unavailable | stop committing offsets, bounded retry with backoff; data waits in Kafka |
| Volume spike | per-tenant rate limits, autoscale gateways, shed debug logs and sample traces first |
| Invalid events | reject at the gateway (400) when cheap; otherwise to a dead-letter queue with the reason |

**Rule from the sheets:** no unlimited buffers and no infinite retries. Every queue has a size,
every retry has a deadline, and every drop is counted.

## 6. Processing and storage

- **Each signal gets its own pipeline:**
  - Logs: parse, enrich, **redact**, index.
  - Metrics: aggregate, validate, store.
  - Traces: sample, enrich, store.
- **Redact before you index.** Once a secret is indexed and replicated, deleting every copy is
  very hard.
- **One job per store, never "all telemetry in one database":**
  - **Prometheus:** an in-memory head plus a write-ahead log, 2-hour blocks on local disk, 15-day
    default retention.
  - **Thanos and Mimir:** ship those blocks to object storage for long retention, high
    availability and a global view.
  - **Tempo:** trace blocks in object storage, trace-ID lookup through bloom filters, and TraceQL
    search over Parquet blocks.
  - **Object storage** is the cheapest per GB but slow per request, so it's always paired with an
    index and a cache.
- **Hot, warm and cold** is the same idea for every signal:
  - hot: memory and SSD, millisecond-to-second queries, the most expensive;
  - warm: cheaper disk, read-mostly;
  - cold: object storage, slow, the cheapest.

**Mistake:** keeping everything forever or dropping too much. Keep 100% of metrics (they're
already aggregated) and every error or slow trace. Sample routine successful traces, drop debug
logs in production, and keep hot retention short and cold retention long.

## 7. Query and visualization

- **One query API in front of every store:** a unified query API authenticates once, scopes to
  the tenant, enforces per-query limits (series, bytes scanned, time range) and caches results.
  It fans out to the log, metric and trace query services.
- **What each query looks like:**
  - Logs: `{service="payment-service"} | json | level="ERROR"` (LogQL).
  - Metrics: `rate(http_requests_total[5m])` (PromQL). For p95:
    `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))`.
  - Traces: `{ resource.service.name = "payment-service" && duration > 1s && status = error }`
    (TraceQL).
- **Why a 30-day dashboard stays fast:** a query frontend splits long ranges by day, runs the
  pieces in parallel and caches the finished ones.

## 8. Correlation: one incident, three signals

![From an elevated latency metric to the slow payment-gateway span in seven steps](figures/incident-walkthrough.svg)

You can only jump between signals because they share the same keys: `service.name`, `trace_id`,
`span_id`, `timestamp`, `service.version` and `deployment.environment`.
- **Metrics to traces:** exemplars attach a sample `trace_id` to a histogram bucket.
- **Logs to traces:** every log line carries the `trace_id`.

**Correlation is engineered, not automatic:**
- use one SDK and resource config per service, so `service.name` is spelled the same in all
  three signals;
- propagate context across every hop, including async ones: copy `traceparent` into Kafka
  message headers;
- make the logging library inject `trace_id` and `span_id`. Sampled-out traces leave log lines
  with dangling IDs.

## 9. Alerting, SLOs and error budgets

- **From expression to page:**
  - The alert evaluator runs rules on an interval (for example 30 s). A rule moves inactive →
    pending (expression true) → firing (still true after its `for:` duration).
  - Alertmanager groups, deduplicates, inhibits, silences and routes the alert to Slack, email,
    PagerDuty, webhooks or SMS, with escalation.
- **An alert is not an incident.** An alert is a rule that held true for its duration. An
  incident is user impact being managed by people. Many alerts can roll into one incident.
- **Avoid alert fatigue:** page only on actionable, user-facing symptoms, and link every page to
  a runbook. Everything else is a ticket or a dashboard. Delete alerts nobody acts on.
- **SLI, SLO, SLA:**
  - **SLI:** what you measure, such as success rate or p95 latency.
  - **SLO:** the internal target, for example 99.9% over a rolling 30 days.
  - **SLA:** the external contract with consequences, deliberately looser than the SLO
    (for example 99.5%).
- **Error budget:** 1 − SLO = 0.1%. With 1B requests in 30 days, 1,000,000 can fail. As time,
  30 × 24 × 60 × 0.001 = 43.2 minutes of full outage. Burn rate = observed error rate ÷ (1 − SLO);
  a burn rate of 1 spends the budget in exactly 30 days.

![Multi-window, multi-burn-rate alerts: page at 14.4x and 6x, ticket at 1x](figures/burn-rate-alerts.svg)

- **Infrastructure exporters** turn each component into `/metrics`: `node_exporter`,
  `kube-state-metrics`, cAdvisor, database and Redis exporters, the Kafka JMX exporter, load
  balancer metrics.
- **USE and RED:** use **USE** (utilization, saturation, errors) per resource and **RED** (rate,
  errors, duration) per endpoint. Alert on RED; debug with USE.

## 10. Security and privacy

- **Telemetry is production data.**
  - TLS on every hop.
  - The ingestion gateway maps the API key to a tenant and rejects cross-tenant writes.
  - Stores are keyed by tenant and encrypted at rest.
  - The query API enforces SSO, role-based access and tenant scope, and audits every query and
    export.
- **Never log:**
  - passwords, auth tokens, API keys, session cookies;
  - full card numbers or CVVs (PCI DSS);
  - personal data such as emails, addresses or national IDs.
- **Redact at the edge** (SDK or collector), before storage:
  - `Authorization: [REDACTED]`;
  - `card=**** **** **** 1111`;
  - `email` replaced with `user_id=u-48213`.

## 11. Scale, failure and capacity

- **A 10× spike is absorbed layer by layer:**
  1. the SDK's bounded queue drops and counts;
  2. the gateway applies per-tenant 429s and autoscales;
  3. Kafka absorbs the rest as lag;
  4. consumers autoscale up to the partition count;
  5. storage keeps writing at its steady, batched rate;
  6. if the platform is still behind, it drops by priority: debug logs first, then routine
     traces, with metrics and errors last.
- **The pipeline must never hurt the application.**
- **Who monitors the monitoring?**
  - Meta-monitoring is a small Prometheus and Alertmanager in another region, and each side
    watches the other.
  - A canary emits a known log, metric and span every minute and alerts if they aren't
    queryable within N seconds.
  - A dead man's switch is an always-firing alert sent to an external heartbeat service, which
    pages when the heartbeat stops.

**Capacity, worked** (the sheets' illustrative inputs: 10,000 instances, 100 log events/s each,
500-byte events, 100,000 series at a 15 s interval, 10,000 traces/s of 10 spans each):

| Quantity | Sum | Result |
|---|---|---|
| Log events | 10,000 × 100/s | 1,000,000 events/s |
| Log bandwidth | 1,000,000 × 500 B | 500 MB/s ≈ 4 Gbit/s |
| Raw logs a day | 500 MB/s × 86,400 s | 43.2 TB/day |
| Metric samples | 100,000 ÷ 15 s | ≈ 6,667/s ≈ 576M/day (≈ 1.2 GB/day at ~2 bytes per sample) |
| Spans | 10,000 traces/s × 10 | 100,000 spans/s = 8.64B spans/day |
| Kafka buffer | 43.2 TB × replication factor 3 | ≈ 130 TB for a 24 h buffer of logs alone |

Raw ingestion isn't what you store: bytes on disk = raw × compression × (1 + index overhead) ×
replicas × retention days. Measure compression and index ratios on your own data.

## 12. Trade-offs (options, not mandates)

| Decision | Choose the first when | Choose the second when |
|---|---|---|
| Pull vs push metrics | targets are discoverable; health for free | short-lived jobs, NAT, browsers, OTLP everywhere |
| Elasticsearch vs Loki | full-text search on any field, security analytics | huge volume, cheap, queried by labels and time |
| Prometheus vs Mimir | one cluster, short retention, simplest | multi-tenant, HA, long retention, a global view |
| Head vs tail sampling | cheap and stateless | you must keep errors and slow traces |
| Kafka vs direct | buffering, replay, fan-out at scale | fewer moving parts, small or medium platform |
| Centralized vs agent-based | fewer deployments, central config | local enrichment, host metrics and files, surviving network blips |

The sheets' one-line summary: instrument once with OpenTelemetry, collect close to the workload,
buffer, keep a store per signal, and query and alert across all three, tied together by
`service.name` and `trace_id`.

## What's changed since the sheets

| The sheets say | What's true now | Why it matters |
|---|---|---|
| "Every span carries … events (exception, retry)" | In March 2026 the OpenTelemetry community announced the **deprecation of the Span Event API**, converging on the Logs API as the one way to emit events | New code should log exceptions and retries as log records linked to the span (they carry `trace_id` and `span_id`) |
| "Three pillars" | **Profiles** entered public alpha as OpenTelemetry's fourth signal in March 2026 (Collector support from v0.148.0). Profiles can carry `trace_id` and `span_id`, so a slow span can open on the code that ran | Useful for "which function?" questions. The Profiling SIG advises against relying on it for anything critical yet |
| Instrumentation is SDKs, libraries and language agents | **eBPF instrumentation** (OpenTelemetry eBPF Instrumentation, OBI) traces services from the kernel without code changes | A fast way to get RED metrics and spans for services you can't change |
| Elasticsearch "indexes every field" | True with default dynamic mapping; you can turn indexing off per field | Big lever on Elasticsearch cost |

## For a data platform or an AI agent

The same design applies to data pipelines and agents; only the SLIs change.

- **Pipeline SLIs:** freshness (minutes since the last good load), completeness (rows in vs rows
  out), the dead-letter rate and consumer lag in seconds. Put a freshness SLO on each gold table,
  just like the canary in section 11.
- **Same keys:** propagate a `run_id` the way services propagate `trace_id`. Put it on every log
  line, metric exemplar and warehouse query tag, so one failed run can be followed end to end.
- **LLM calls:** instrument at the model-call layer with OpenTelemetry, not inside one
  framework. Those spans carry prompts, SQL and rows, so section 10's redaction and tenant rules
  apply to them too. Send traces somewhere you control.

## Self-check: 8 scenarios

<details><summary>1. p95 latency for the fleet is needed. Your service exposes a summary per pod. What's wrong?</summary>

Summaries compute quantiles in each client and can't be aggregated, so averaging per-pod p95s
isn't a fleet p95. Switch to a histogram and use `histogram_quantile` over `sum by (le)`.
</details>

<details><summary>2. Someone adds <code>customer_id</code> as a metric label and the ingester runs out of memory. What happened, and what's the fix?</summary>

Series count multiplies by every distinct customer: a cardinality explosion. Drop or relabel the
label in the collector, enforce per-tenant active-series limits, and put `customer_id` in logs,
span attributes or exemplars instead.
</details>

<details><summary>3. Tail sampling across three gateway replicas keeps only half of each slow trace. Why?</summary>

Spans of one trace landed on different replicas, and each saw a partial trace. Add a
load-balancing exporter tier that routes by `trace_id` before the sampling tier.
</details>

<details><summary>4. Elasticsearch is down for two hours. What should consumers do, and where does the data wait?</summary>

Stop committing offsets and retry with bounded backoff. The data waits in Kafka, bounded by its
retention, and consumers resume from the last committed offset. Alert on lag in seconds against
the retention headroom.
</details>

<details><summary>5. Error logs show a <code>trace_id</code>, but the trace view says "not found". Two likely reasons?</summary>

Head sampling dropped the trace (the log line still has the ID), or context propagation broke on
an async hop, such as `traceparent` not being copied into Kafka message headers. Tail policies
that always keep errors fix the first problem.
</details>

<details><summary>6. Your SLO is 99.9% over 30 days. The error rate has been 1.44% for the past hour. Page or ticket?</summary>

Page. Burn rate = 1.44% ÷ 0.1% = 14.4×, which spends 2% of the monthly budget in an hour. That's
the fast-burn page, if the 5-minute window confirms it's still happening.
</details>

<details><summary>7. During an incident, dashboards look "quiet". What's the first thing to check?</summary>

Pipeline freshness: consumer lag, dropped or refused counts at the collectors, and the canary.
"Quiet" may mean late or missing data, not a healthy service.
</details>

<details><summary>8. Where should card numbers be masked: the SDK, the collector or the log store?</summary>

As early as possible: the SDK or logging library, with the collector as the backstop. Masking at
the store is too late, because the raw value has already crossed the network, sat in Kafka and
may have been replicated.
</details>

## Sources

- The five-sheet "Logging & Monitoring platform — system design series" (30 November 2026),
  shared in chat; not reproduced here.
- OpenTelemetry: [Profiles enters public alpha](https://opentelemetry.io/blog/2026/profiles-alpha/),
  the [profiles concepts page](https://opentelemetry.io/docs/concepts/signals/profiles/) and
  [OpenTelemetry News, March 2026](https://opensource.datadoghq.com/otel-news/2026/03/) (the
  Span Event API deprecation and the profiles alpha).
- [W3C Trace Context](https://www.w3.org/TR/trace-context/).
- [Google SRE Workbook: alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) (the
  burn-rate table).
- [Prometheus storage](https://prometheus.io/docs/prometheus/latest/storage/) (2-hour blocks,
  15-day default retention, 1–2 bytes per sample).
