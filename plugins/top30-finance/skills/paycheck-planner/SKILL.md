---
name: paycheck-planner
description: Turn a US W-2 paycheck into a checked federal tax plan for 2027 with exact arithmetic from a sourced IRS limits file - federal income tax with long-term gains stacked on top and NIIT, marginal and effective rates, 401(k) and HSA amounts per paycheck, payroll tax saved with the Social Security wage base and Additional Medicare applied, the Roth-only catch-up rule for high earners, the Roth IRA amount allowed at your income, 401(k) room left after another employer, and the room left in the 0% capital-gains band. Standard library, no network, every figure cites its IRS notice. General information, not tax advice. Use when the user asks how much to put in a 401(k) or HSA per paycheck, what bracket they are in, how much tax a contribution saves, whether they can do a Roth IRA, how much tax-free capital gains room they have, or to check a tax tip, post or playbook against the numbers.
---

# Paycheck planner

The model asks and explains; `scripts/paycheck.py` does every number. A chatbot doing tax math in
its head gets brackets, caps and phase-outs wrong, so this skill never states a tax figure that
the script did not print. Figures live in `data/us-2027.json`, each section naming its IRS source.
Standard library only, no network, nothing about the user leaves the machine.

**General information, not tax advice.** It covers federal tax for W-2 workers taking the
standard deduction. State tax, credits, itemizing, AMT, self-employment and the spouse's own
401(k)/HSA are not modelled; say so when they matter, and point to a tax professional or IRS
Pub. 17 for anything outside the model.

## 1. Check the figures

```bash
python3 scripts/paycheck.py check            # every section names a listed source with an https url
python3 scripts/paycheck.py limits           # print every figure and where it came from
```

Expect "0 errors". If the year asked about has no file, stop and say so: never reuse another
year's limits. To add a year, copy the file, replace every figure from the new IRS notices, and
update each `source` entry before running `check` again.

## 2. Ask only what changes the answer

Filing status (single, mfj, hoh), W-2 wages (and spouse's for mfj), age on Dec 31, pay periods
left, HSA coverage (none, self, family) and any employer HSA money. Ask for last year's Social
Security wages only if the user is 50+ (Roth catch-up rule), money already deferred at another
employer only if they changed jobs, and investment income only if they bring up gains or the
0% band. Never ask for names, employers, SSNs or account numbers; the plan needs none.
Confirm each answer maps to a `plan` flag (`--status`, `--wages`, `--age`, `--remaining-periods`,
`--hsa-coverage`, `--employer-hsa`) before running it; anything with no flag is outside the model.

## 3. Run the plan

```bash
python3 scripts/paycheck.py plan --status single --wages 100000 --age 35 \
  --k401 max --hsa-coverage self --hsa max --pay-periods 26
```

Options: `--spouse-wages`, `--other-income`, `--ltcg` (long-term gains plus qualified dividends),
`--roth-401k`, `--already-deferred`, `--prior-year-fica-wages`, `--employer-hsa`,
`--remaining-periods`, `--json`. Amounts take a number or `max`. Verify the script refuses a
401(k) or HSA amount over the limit left (it exits with the room left) rather than clipping it.

## 4. Explain what it printed

Use the script's numbers only, and say which way each one cuts:

- **Marginal, not a cliff.** Crossing a bracket line taxes only the dollars above it. A pre-tax
  dollar saves the marginal rate only while it comes off that slice; `to_next_bracket` says how
  much is left in it.
- **Payroll tax.** 401(k) deferrals lower income tax, not Social Security or Medicare. Payroll
  HSA contributions lower both, but the 6.2% Social Security part only below the wage base;
  above it, only Medicare (and Additional Medicare above $200k single / $250k joint) is saved.
- **Roth catch-up.** If last year's Social Security wages from this employer were over the
  threshold, catch-ups must be Roth, so they don't lower this year's income tax.
- **Roth IRA.** Not a payroll election at most employers; it's set up at a brokerage, and the
  amount shrinks across the phase-out. MAGI is approximated by AGI here; say so.
- **0% gains band.** Room left is taxable income, not "tax-free money": gains also raise AGI,
  which can move IRA phase-outs, credits and ACA subsidies.
- **Job change.** The 401(k) limit is per person across employers; matches and true-ups vary by
  plan, so front-loading can lose match. Tell the user to check their plan document.

Never pick one choice for the user (pre-tax vs Roth, how much to save). Lay out the trade-off with
the printed numbers and end with "general information, not tax advice".

## 5. Checking someone else's tax tip

Reproduce each number in the post with `plan`. Verify each claim against the script and the
sources in `limits`; list the claims that hold, the ones that hold only under conditions (wage
base, Roth catch-up threshold, phase-outs), and the ones that are wrong, with the corrected figure.

## When it fails

| Symptom | Cause | Fix |
|---|---|---|
| `no limits file for 2028` | that year's figures aren't in the kit | add `data/us-2028.json` from the IRS notices, then `check` |
| `check` reports an error | a section lost its `source`, or brackets don't rise | fix the file; never run `plan` on it until `check` passes |
| `--k401 … is over the … left` | amount above the limit minus deferrals elsewhere | use `max`, or a smaller amount |
| HSA refused | employer money counts toward the same limit | lower `--hsa`, or check `--employer-hsa` |
| Result differs from a paycheck stub | withholding tables, state tax, benefits and timing differ from annual tax | compare annual totals, and say the stub is withholding, not the tax owed |
| User wants self-employment, AMT, credits or itemizing | outside the model | say so and point to IRS Pub. 17 or a tax professional |
