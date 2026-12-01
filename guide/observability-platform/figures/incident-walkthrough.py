"""One incident, three signals: from a latency metric to the slow dependency."""
from figkit import Figure

fig = Figure("One incident, three signals", "“Payment requests are slow”: seven hops from a metric to the cause.",
             kicker="Observability · correlation", width=720, height=1100,
             source="5-sheet system design series, sheet 4 §8 (illustrative timeline)")
steps = [
    ("1 · Metric", "payment-service latency is over its SLO line", "blue"),
    ("2 · Dashboard", "p95 180 ms → 2.1 s at ~10:28; errors 0.2% → 3.8%", "blue"),
    ("3 · Error logs", '{service="payment-service"} | json | level="ERROR"', "teal"),
    ("4 · trace_id in the log line", "trace_id=abc123: click through to the trace", "teal"),
    ("5 · Open the trace", "the waterfall for that one failed request", "purple"),
    ("6 · Slow dependency", "payment → acme POST /charge: 1,640 ms of 1,900 ms", "bad"),
    ("7 · Root cause", "acme gateway degraded; our 5 s timeout lets requests pile up", "good"),
]
y = 140
for i, (title, sub, tn) in enumerate(steps):
    fig.box(40, y, 640, 76, title, sub, tn, id=f"s{i}", align="start", title_size=18, sub_size=14)
    if i:
        fig.connect(f"s{i-1}", f"s{i}", sides=("bottom", "top"))
    y += 106
y = fig.notes(40, y - 10, ["Fix: a tighter timeout and a circuit breaker, then alert on dependency latency.",
                           "Every hop works only because the signals share keys: service.name and trace_id."], 640, size=16)
fig.fit_height(y)
