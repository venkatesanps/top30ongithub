import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Cleaned: layers, shape, tests", "Raw rows become trustworthy answers in three moves.",
             kicker="Data engineering, explained · 4 of 5", source=src("ch. 8, 9, 11"), width=W, height=2000)
y = section(fig, 142, "1 · Layers: transform the data")
y = say(fig, y, ["Transformation is any change that makes data useful: “St. Mary’s Rd” becomes “St. Mary’s Road”."], 17)
for row, (label, steps, tn) in enumerate([("ETL", ["Extract", "Transform", "Load"], "orange"), ("ELT", ["Extract", "Load", "Transform"], "teal")]):
    yy = y + row * 60
    fig.text(X0, yy + 32, label, 18, tn, "mono", bold=True)
    for i, s in enumerate(steps):
        fig.box(110 + i * 160, yy + 8, 120, 42, s, tn=tn if s == "Transform" else "ink", id=f"{label}{i}", title_size=16)
        if i:
            fig.connect(f"{label}{i-1}", f"{label}{i}")
y = say(fig, y + 130, ["ELT keeps a raw copy, so you can transform again when the rules change."], 16, "muted")
y += 6
fig.box(40, y, 150, 68, "Bronze", "raw copy", "orange", id="b", title_size=18, sub_size=14)
fig.box(225, y, 150, 68, "Silver", "cleaned", "muted", id="s", title_size=18, sub_size=14)
fig.box(410, y, 150, 68, "Gold", "ready answers", "good", id="g", title_size=18, sub_size=14)
fig.connect("b", "s"); fig.connect("s", "g")
y = say(fig, y + 80, ["Silver: remove duplicate rows, make names match, fill in or flag missing values.",
                      "Gold: tables shaped for one question, like sales by shop."], 16)
y = section(fig, y + 22, "2 · Shape: facts and dimensions") + 8
cx = W / 2
fig.box(cx - 75, y + 72, 150, 56, "Sales", "the fact", "blue", id="f", title_size=19, sub_size=14)
fig.box(cx - 60, y, 120, 42, "Product", id="p", title_size=16)
fig.box(cx - 60, y + 158, 120, 42, "Day", id="d", title_size=16)
fig.box(40, y + 79, 120, 42, "Shop", id="sh", title_size=16)
fig.box(W - 160, y + 79, 120, 42, "Staff", id="st", title_size=16)
for b, sd in (("p", ("top", "bottom")), ("d", ("bottom", "top")), ("sh", ("left", "right")), ("st", ("right", "left"))):
    fig.connect("f", b, sides=sd, head=False)
fig.text(R, y + 192, "star schema", 15, "muted", "mono", "end")
y = say(fig, y + 214, ["Fact: a number that measures an event (3 bananas, $1.20).",
                       "Dimension: context for the fact (which product, shop, day, staff).",
                       "When Sam moves from High Street to Leeds, keep from/to dates so his old sales stay with the old shop (a slowly changing dimension)."], 16)
y = section(fig, y + 22, "3 · Tests: check before anyone uses it")
y = say(fig, y, ["Did we sell bananas today? Does every sale have a price?"], 17)
y = fig.cards(X0, y + 4, R - X0, [("better", "Crashes loudly", "good"), ("worse", "Quietly wrong", "bad")], h=76, label_size=14, value_size=23)
fig.fit_height(y)
