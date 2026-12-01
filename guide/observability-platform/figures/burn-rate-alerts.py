"""Multi-window, multi-burn-rate SLO alerts (Google SRE Workbook values)."""
from figkit import Figure

fig = Figure("Page on burn rate, not on a threshold", "SLO 99.9% over 30 days: three alerts that each spend a set share of the budget.",
             kicker="Observability · SLOs", width=720, height=800,
             source="Google SRE Workbook, alerting on SLOs; 5-sheet series, sheet 4 §10")
fig.cards(40, 140, 640, [("error budget", "0.1% of requests", "blue"), ("as time", "43.2 min / 30 d", "blue")],
          h=76, label_size=14, value_size=22)
fig.table(40, 244, ["burn rate", "long AND short window", "budget used", "action"],
          [[("14.4×", "bad"), "1 h AND 5 m", "2%", ("page", "bad")],
           [("6×", "bad"), "6 h AND 30 m", "5%", ("page", "bad")],
           [("1×", "orange"), "3 d AND 6 h", "10%", ("ticket", "orange")]],
          [130, 250, 130, 130], row_h=48, size=17, head_size=13)
y = fig.notes(40, 452, [
    "Burn rate = observed error rate ÷ (1 − SLO). At 99.9%, 14.4× means 1.44% of requests failing.",
    "The long window says it's significant; the short window says it's still happening, so the alert clears soon after the fix.",
    "A burn rate of 1 spends the whole budget in exactly 30 days.",
], 640, size=16)
fig.fit_height(y)
