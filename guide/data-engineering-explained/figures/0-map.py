import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Data engineering on one page", "Follow one banana sale from the checkout to AI, in five stages.",
             kicker="Data engineering, explained · map", source=src("ch. 1-17"), width=W, height=2400)
stages = [
 ("Born", "blue", [("Lines", "every scan, web order and app tap writes a line of data"),
                   ("Born", "a line records what, how many, how much and when"),
                   ("Sources", "each shop, the website and the stock system is a source")]),
 ("Moved", "orange", [("Pipeline", "copies data from its sources to one central place, in batches"),
                      ("Orchestrator", "runs the steps in order every night and reruns them safely"),
                      ("Streaming", "moves each sale as it happens, for things that can't wait")]),
 ("Stored", "teal", [("Spreadsheet", "fine for one shop; copies drift into different answers"),
                     ("Database", "tables linked by IDs, so a rename changes one row"),
                     ("Warehouse", "a central store with rules, built for questions"),
                     ("Lake", "any format, cheap, but no rules"),
                     ("Lakehouse", "lake files plus a rulebook: cheap and trustworthy")]),
 ("Cleaned", "purple", [("Layers", "bronze (raw) to silver (clean) to gold (answers)"),
                        ("Shape", "facts in the middle, dimensions around them"),
                        ("Tests", "check the data before anyone uses it")]),
 ("Used", "good", [("Metrics", "one agreed definition per number, stored once"),
                   ("AI", "needs gold data, tests, and the asker's access limits")]),
]
y = 140
for name, tn, items in stages:
    fig.box(X0, y, R - X0, 34, name.upper(), tn=tn, title_size=16, mono=True, align="start")
    y += 46
    for concept, line in items:
        fig.text(X0 + 4, y + 17, concept, 17, "ink", bold=True)
        y = say(fig, y, [line], 15, "muted", w=R - 190, x=190, bullet="") + 2
    y += 12
y = section(fig, y + 8, "Three jobs", "ink")
y = say(fig, y, ["Collect, clean, deliver: so analysts, data scientists, reports, managers and AI get the right numbers."], 16)
y = section(fig, y + 14, "Tools named at the end", "ink")
y = say(fig, y, ["Airflow, Spark, Snowflake, Databricks."], 16)
fig.fit_height(y)
