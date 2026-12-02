import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from figkit import Figure
from common import W, X0, R, src, section, say
fig = Figure("Born: from a receipt to a database", "Why one spreadsheet stops working, and what replaces it.",
             kicker="Data engineering, explained · 1 of 5", source=src("ch. 1-5"), width=W, height=2400)
y = section(fig, 142, "1 · Who needs the data")
y = say(fig, y, ["Analysts: what happened.", "Data scientists: what might happen next.",
                 "Reporting team and managers: reports and decisions.", "AI systems: the boring tasks."], 16)
y = section(fig, y + 18, "2 · One sale is born as one line")
_, y = fig.table(X0, y + 4, ["what", "how many", "how much", "when"], [["Bananas", "3", "$1.20", "Mon"]],
                 [170, 120, 120, 110], row_h=40, size=17, head_size=14)
y = section(fig, y + 34, "3 · Spreadsheet: copies drift")
y = say(fig, y, ["Totals go into a spreadsheet every night. Then Emma, Sam and Alex each keep a copy, and “how much did we sell this month?” gets three answers.",
                 "One shared copy gives everyone the same answer."], 16)
y = section(fig, y + 18, "4 · Database: change one row, not millions")
fig.box(X0, y + 4, 190, 70, "Products", "101 = Bananas", "teal", id="p", title_size=17, sub_size=15)
fig.box(R - 190, y + 4, 190, 70, "Sales", "101, 101, 101", "ink", id="s", title_size=17, sub_size=15)
fig.connect("s", "p", "product id", sides=("left", "right"), label_size=14)
y = say(fig, y + 88, ["Renaming Bananas to Fairtrade Bananas changes one row in Products; millions of sales just point at 101.",
                      "You ask it questions in SQL: SELECT ... FROM sales WHERE product = 101."], 16)
y = section(fig, y + 18, "5 · Sources: don't ask the checkout")
y = say(fig, y, ["Every shop, the website and the stock system is a separate source.",
                 "A big question (bananas on Mondays, every shop, two years) run on the checkout database slows the checkouts. So copy the sales data somewhere else first."], 16)
fig.fit_height(y)
