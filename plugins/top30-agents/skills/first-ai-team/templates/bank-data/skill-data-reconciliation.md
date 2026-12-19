---
name: data-reconciliation
description: Reconcile legacy and target outputs at the data level - counts per partition, keyed full outer join, control totals by business date and currency, SCD history - and report differences with PASS or FAIL. Use after a slice builds.
---

# Data reconciliation

1. Key per output: the business key. Check: unique on both sides
   (`select key, count(*) from t group by key having count(*) > 1` returns nothing).
2. Counts per business date and partition. Check: equal, or each difference explained.
3. Full outer join on the key; list only-legacy, only-target and column mismatches by column.
   Check: zero unexplained rows.
4. Control totals: `sum(amount)` by currency and business date, counts by type, and for SCD2
   the number of versions per key. Check: equal to the minor unit.
5. `reconciliation.md`: rerun commands, the table side by side, explained differences, then
   `Result: PASS` or `Result: FAIL`.

## When it fails

| Symptom | Fix |
|---|---|
| Ordering-only differences | Sort both sides by key; ordering matters only if a consumer relies on it |
| Padding, case or trailing spaces | Normalise both sides the same way and say so in the report |
| Timestamps differ by the session time zone | Compare in UTC; note the legacy session time zone in discovery.md |
| One minor unit off | A defect until plan.md records who accepted the tolerance |
