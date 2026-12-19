---
name: report-parity
description: Prove a migrated report, dashboard or metric shows the same numbers as the legacy one - field inventory, single metric definitions, cell-by-cell comparison over several periods - and write report-parity.md with PASS or FAIL. Use for every insights change.
---

# Report parity

1. Inventory the legacy report: fields, filters, parameters, groupings, subtotals, totals,
   footnotes, each with its query or formula. Check: the count matches the legacy layout.
2. Metric definitions in `metrics/`: name, one-sentence business definition, formula, grain,
   filters, owner, CDEs. Check: `grep -rn "<metric name>" reports/ dashboards/` shows the report
   using the definition, not a copy of the formula.
3. Run both on the same synthetic data for at least three periods, including a month end and a
   period with no activity, and for each parameter combination users run (each merchant
   hierarchy level the report offers, for instance).
4. Compare cell by cell, including subtotals and totals. Check: every cell is listed with legacy
   value, new value and match.
5. `report-parity.md`: the comparison table, each accepted difference with who accepted it, then
   `Result: PASS` or `Result: FAIL`.

## When it fails

| Symptom | Fix |
|---|---|
| Totals differ but rows match | Check the total's grain: legacy may sum after rounding, or exclude a status |
| Two legacy reports define the metric differently | Stop; list both in plan.md Open questions for the data owner |
| Dashboard tool can't run headless | Compare the dashboard's underlying query output, and say so in the report |
