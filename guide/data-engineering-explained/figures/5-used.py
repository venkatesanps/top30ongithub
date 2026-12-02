import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Used: metrics and AI", "Clean data only pays off if people and AI read it the same way.",
             kicker="Data engineering, explained · 5 of 5", source=src("ch. 12, 16"), width=W, height=2400)
y = section(fig, 142, "1 · Metrics: one definition")
fig.box(X0, y + 6, 245, 70, "Finance", "checkout minus refunds", "orange", id="fi", title_size=17, sub_size=13)
fig.box(R - 245, y + 6, 245, 70, "Shop managers", "sales at the checkout", "blue", id="sm", title_size=17, sub_size=13)
y = say(fig, y + 90, ["Two teams, two meanings of “sales”, two different numbers.",
                      "Agree one definition, write it down once, and have every report use it."], 16)
y = section(fig, y + 18, "2 · AI: an intern with millions of receipts")
y = say(fig, y, ["A forecasting tool learns from millions of receipts. Feed it bad data and it gives confident garbage.",
                 "Give it gold tables that pass validation tests.",
                 "Give each metric a name and a description (“sale total in dollars after refund”) so it reads them right."], 16)
y = section(fig, y + 18, "3 · Same limits as the person asking")
_, y = fig.table(X0, y + 6, ["product", "stock", "home address"],
                 [["Bananas", ("in stock", "good"), ("hidden", "bad")], ["Apples", ("in stock", "good"), ("hidden", "bad")]],
                 [180, 160, 180], row_h=40, size=16, head_size=14)
y = say(fig, y + 8, ["A shelf stacker's question gets stock numbers, never customers' addresses."], 16, "muted")
y = section(fig, y + 18, "4 · Governance and agents")
y = say(fig, y, ["Data governance: who owns the data, who can see it, how it's used. The owner decides who may open it and looks after fixing it.",
                 "An AI agent is an assistant that takes actions, like booking a meeting with the banana supplier from email and files. So the rules above matter even more."], 16)
fig.fit_height(y)
