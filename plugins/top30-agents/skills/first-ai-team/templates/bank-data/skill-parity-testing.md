---
name: parity-testing
description: Build parity tests, data tests and contracts that use the legacy logic as the oracle - synthetic seeds for every rule and edge case, golden outputs, exact comparison for money - before new models or pipelines are written. Use for every pipeline or insights slice.
---

# Parity testing

1. Rules to cases: one row per rule from plan.md plus edge cases: late-arriving and duplicate
   rows, null keys, month and year end, leap day, DST change, FX on a holiday, half-cent rounding,
   negative and zero amounts, SCD changes twice in a day. Check: every rule number has a case.
2. Seeds: a generator script with a fixed seed writes `seeds/synthetic/`; never copy production
   rows. Only published test card numbers. Check: `python3 controls/verify.py scan seeds/` is clean.
3. Golden outputs in `parity/golden/`: legacy logic on the same seeds in non-production, or a
   hand calculation next to the case. Note which.
4. Tests: target vs golden, field by field; amounts as exact decimals or minor units, never
   floats. Data tests: unique and not-null keys, relationships, accepted values, row-count
   ranges. Check: a deliberately wrong golden value fails a test.
5. `parity-report.md`: cases, rules covered, passed/failed, then `Result: PASS|FAIL`.

## When it fails

| Symptom | Fix |
|---|---|
| Legacy can't run outside production | Hand-calculate golden values; a person who knows the rule signs them in plan.md |
| Float differences | Cast to NUMBER/DECIMAL with the legacy scale; never widen a money tolerance |
| A builder wants a test changed | Decide from legacy evidence; record the reason in notes/ |
