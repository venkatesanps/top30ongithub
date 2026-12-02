import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Stored: warehouse, lake, lakehouse", "Where the copies live, and the rules that keep them honest.",
             kicker="Data engineering, explained · 3 of 5", source=src("ch. 7, 13, 14"), width=W, height=2400)
y = section(fig, 142, "1 · Warehouse: organised for questions")
y = say(fig, y, ["Products, shops, sales and days, arranged so questions are fast. It runs on rules, not too few and not too many:"], 16)
y = say(fig, y, ["Only valid data gets in: a price must be a price.",
                 "A load appears all at once: a report sees all five shops or none.",
                 "Two changes at once (a pipeline update and a price fix) don't clash."], 16, x=X0 + 16)
y = section(fig, y + 18, "2 · Lake: everything else")
y = say(fig, y, ["Product photos, website clicks and angry reviews don't fit tables. A data lake keeps any format, cheaply, with no rules."], 16)
y = say(fig, y + 4, ["Keeping both causes trouble: the warehouse and lake reports disagree on the same day's banana sales, and a half-finished save in the lake shows half a day."], 16, "bad")
y = section(fig, y + 18, "3 · Lakehouse: lake files plus a rulebook")
y = say(fig, y, ["One copy of the files, plus a rulebook that records which files make the table, what each column holds and every change ever made. So no half-finished or clashing saves."], 16)
_, y = fig.table(X0, y + 6, ["", "format", "rules", "cost"],
                 [["Warehouse", "tables", ("yes", "good"), ("more", "bad")],
                  ["Lake", "any", ("no", "bad"), ("cheap", "good")],
                  ["Lakehouse", "any", ("yes", "good"), ("cheap", "good")]],
                 [160, 120, 120, 120], row_h=42, size=16, head_size=14)
fig.fit_height(y + 4)
