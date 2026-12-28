---
name: cash-forecast
description: A 13-week cash forecast for a small business or household, computed in code from exported CSVs (invoices owed to you, bills, recurring items, past bank transactions), never from a bank login - week-by-week money in, money out and what's left, a normal case and a bad case where the biggest customer pays 30 days late, the tightest week, late payers, price rises, double charges and subscriptions nobody uses, and three ways to fix the tightest week with the amount next to each. Moves and cancels nothing, refuses account-number columns, masks long digit runs, and lists its assumptions for an accountant. General information, not financial advice. Use when the user asks when cash gets tight, wants a 13-week or weekly cash forecast, a runway check, or to find late payers, price rises or unused subscriptions in their exports.
---

# Cash forecast

The model asks and explains; `scripts/cash.py` does every number. A chat window adding up 13
weeks of bills gets it wrong, so this skill never states a balance the script didn't print.
It reads exported files only; it never needs, asks for or stores a bank login or account
number, and it moves or cancels nothing. Standard library, no network.

**General information, not financial advice.** It forecasts only what's in the files: taxes,
payroll and sales count only if they're listed. Say so when they matter.

## 1. Get the exports

```bash
F=scripts/cash.py
python3 $F template cash-data      # example CSVs with made-up rows, to show the columns
```

Ask for: money owed to them (`invoices.csv`: customer, amount, due, paid), bills (`bills.csv`:
vendor, amount, due, movable), recurring items (`recurring.csv`: name, amount, every, next,
direction, last_used) and, optionally, a few months of bank transactions (`bank.csv`: date,
description, amount) for spotting price rises and double charges. Plus today's balance.
Expect the script to refuse any column named like account, routing, IBAN or card number:
remove it from the export rather than working around the check.

## 2. Run the forecast

```bash
python3 $F forecast --dir cash-data --opening 42000 --start 2027-01-04 --floor 10000
```

Expect a 13-row table (week, starts, in, out, left, left if the biggest customer is late), the
tightest week in both cases, up to three fixes with the amount each adds by the tightest week,
the flags, and the assumptions. Options: `--late-days 30` (the bad case), `--overdue-lag 14`
(when overdue invoices are assumed to arrive), `--weeks`, `--unused-days 60`, `--json`.
Verify the opening balance and the start date with the user before reading the table out.

## 3. Explain it

Lead with the tightest week and how much is left, in both cases (`--json` gives the same numbers
under `tightest` and `fixes` if you need to quote them exactly). Then the fixes as options
with their amounts, never as a decision: chasing invoices helps the tightest week only if
the money would otherwise arrive after it, moving a bill needs the vendor's agreement, and
cancelling a tool is theirs to decide. Name the price rises and possible double charges as
things to check, not conclusions. Read out the assumptions and suggest their accountant check
them. End with "general information, not financial advice".

## 4. Run it weekly

To run it every week, use agent-card (top30-agents) to make a scheduled task that reads fresh
exports, runs this script and writes the table to a folder, with only this script allowed:
`Bash(python3 scripts/cash.py *)`. Verify the first scheduled run's table against a manual one.

## When it fails

| Symptom | Fix |
|---|---|
| "looks like account details" | Delete that column from the export; nothing here needs it |
| "needs columns ..." | Rename the export's headers to the ones listed in step 1 |
| "isn't a date" | Use YYYY-MM-DD in the date columns |
| Tightest week looks too good | Payroll, tax or a big annual bill isn't in the files; add it to bills or recurring |
| A fix shows +0 | That money lands after the tightest week; it still saves the yearly amount shown |
