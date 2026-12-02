import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Moved: pipeline, orchestrator, streaming", "How copies of the data get where they're needed, and when.",
             kicker="Data engineering, explained · 2 of 5", source=src("ch. 6, 10, 15"), width=W, height=2400)
y = section(fig, 142, "1 · Pipeline: copy to one place")
fig.box(X0, y + 6, 140, 60, "Sources", "shops, web", "ink", id="src", title_size=17, sub_size=14)
fig.box(220, y + 6, 140, 60, "Pipeline", "ingestion", "orange", id="pl", title_size=17, sub_size=14)
fig.box(R - 160, y + 6, 160, 60, "Central place", "", "teal", id="cp", title_size=16)
fig.connect("src", "pl"); fig.connect("pl", "cp")
y = say(fig, y + 80, ["A batch pipeline waits, then moves the day's data in one go, usually once a night."], 16)
y = section(fig, y + 18, "2 · Orchestrator: the nightly run")
steps = ["Bring in", "Clean", "Shape", "Check"]
for i, s in enumerate(steps):
    fig.box(X0 + i * 133, y + 6, 115, 44, s, tn="ink", id=f"o{i}", title_size=16)
    if i:
        fig.connect(f"o{i-1}", f"o{i}")
fig.text(300, y + 72, "one step fails at 3 a.m.", 14, "bad", "mono", "middle")
y = say(fig, y + 88, ["The orchestrator runs the steps in order every night and retries what fails.",
                      "But rerunning Monday must not count Monday twice (a fake “record day”)."], 16)
fig.cards(X0, y + 2, R - X0, [("idempotence", "Run it 3 times, same Monday", "good")], h=72, label_size=14, value_size=20)
y = say(fig, y + 84, ["Like a lift button: press it 10 times and the lift still comes once."], 16, "muted")
y = section(fig, y + 18, "3 · Streaming: when a night is too late")
y = say(fig, y, ["On Christmas Eve, a stock report fed once a night is one night behind the shops.",
                 "Streaming moves each sale as it happens, day and night, so Leeds gets a live report. It costs more to run."], 16)
fig.cards(X0, y + 4, R - X0, [("nightly batch", "Can wait", "orange"), ("streaming", "Live", "teal")], h=72, label_size=14, value_size=22)
y = say(fig, y + 88, ["Last month's sales report can wait for the nightly batch."], 16, "muted")
fig.fit_height(y)
