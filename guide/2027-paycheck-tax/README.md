# A 2027 paycheck tax playbook, checked (December 2026)

Built from a nine-page "2027 Tax Playbook" carousel posted by a budgeting app in December 2026:
the new 2027 limits, then how to turn them into per-paycheck 401(k), HSA and IRA amounts, with
worked examples and a chatbot prompt at the end. Rewritten here in my own words, every number
re-run against the IRS documents, and built as a calculator:
[`paycheck-planner`](../../plugins/top30-finance/skills/paycheck-planner/).

**General information, not tax advice.** Federal only, for W-2 workers taking the standard
deduction. State tax, credits, itemizing and AMT can change every answer below.

**Verdict:** the figures are right. Every 2027 limit and both worked examples check out against
Rev. Proc. 2026-35, Notice 2026-66 and Rev. Proc. 2026-24. The gaps are in the conditions: who
the Roth-only catch-up applies to, where the HSA payroll-tax saving stops, what "tax-free" capital
gains room means, and asking a chatbot for "exact" math. The carousel is also an ad for the app.
See [Checks and corrections](#checks-and-corrections).

## How to use this

| Step | Time | What |
|---|---|---|
| 1 | 5 min | Read [The 2027 numbers](#the-2027-numbers) |
| 2 | 10 min | Read [Checks and corrections](#checks-and-corrections) |
| 3 | 5 min | Run `paycheck.py plan` with your own wages ([Run your own numbers](#run-your-own-numbers)) |
| 4 | 10 min | Try the [self-check scenarios](#self-check) |

## What the playbook covers

1. **New limits.** The 2027 standard deduction, brackets and contribution limits, next to 2026.
2. **Brackets.** How the seven rates apply, and the 12% to 22% line most earners sit near.
3. **401(k) per paycheck.** Annual limit divided by pay periods, with catch-ups at 50 and 60-63.
4. **HSA.** The triple tax break, the 2027 limits, and payroll-tax savings.
5. **Roth IRA.** The 2027 limit and a monthly amount to set aside.
6. **Worked example, single.** $100,000 salary, before and after maxing contributions.
7. **Worked example, married.** $180,000 household, the same.
8. **Capital gains.** Room left in the 0% long-term gains band.
9. **The prompt.** A chatbot prompt asking for an exact paycheck plan, and the app pitch.

## The 2027 numbers

| Item | Single | Married filing jointly | Head of household | Source |
|---|---|---|---|---|
| Standard deduction | $16,600 | $33,200 | $24,925 | Rev. Proc. 2026-35 |
| 12% bracket ends | $52,025 | $104,050 | $69,650 | Rev. Proc. 2026-35 |
| 22% bracket ends | $109,125 | $218,250 | $109,100 | Rev. Proc. 2026-35 |
| 0% long-term gains up to (taxable income) | $51,050 | $102,100 | $68,350 | Rev. Proc. 2026-35 |
| Roth IRA phase-out (MAGI) | $158k-$173k | $250k-$260k | $158k-$173k | Notice 2026-66 |

| Limit | 2027 | Per paycheck (26) | Source |
|---|---|---|---|
| 401(k) deferral | $25,500 | $980.77 | Notice 2026-66 |
| + catch-up, 50+ | $8,500 ($34,000 total) | $1,307.69 | Notice 2026-66 |
| + catch-up, ages 60-63 | $11,750 ($37,250 total) | $1,432.69 | Notice 2026-66 |
| IRA | $7,500 ($8,600 at 50+) | $625 / $716.67 a month | Notice 2026-66 |
| HSA self / family | $4,500 / $9,000 (+$1,000 at 55+) | $173.08 / $346.15 | Rev. Proc. 2026-24 |
| Social Security wage base | $192,300 | | SSA, via PayrollOrg |

The worked examples, re-run with the calculator:

| Example | Taxable | Tax before | Effective | Shelter | Income tax saved | Payroll tax saved |
|---|---|---|---|---|---|---|
| Single, $100,000 | $83,400 | $12,889.50 | 12.89% | $10,000 401(k) + $4,500 HSA | $3,190 | $344.25 |
| Joint, $180,000 | $146,800 | $21,379 | 11.88% | $25,500 401(k) + $9,000 HSA | $7,590 | $688.50 |

## Checks and corrections

| The playbook says | Check | Verdict |
|---|---|---|
| Catch-up contributions must go in as Roth starting 2027 | Only for people whose prior-year Social Security wages from that employer were over $155,000 (2026 wages, for 2027). Everyone else can still make catch-ups pre-tax. [Notice 2026-66](https://www.irs.gov/pub/irs-drop/n-26-66.pdf) | Holds only for high earners |
| HSA contributions through payroll also save 7.65% FICA | Social Security's 6.2% applies only to wages up to $192,300. Above that, a payroll HSA saves only Medicare's 1.45%, plus the 0.9% Additional Medicare over $200k single / $250k joint. At $250k single, a $9,000 HSA saves $211.50 of payroll tax, not $688.50. [PayrollOrg on the SSA wage base](https://www.payroll.org/news-resources/news/news-detail/2026/10/14/social-security-wage-base-increases-to-$192-300-for-2027), [IRS Pub. 969](https://www.irs.gov/publications/p969) | True below the wage base only |
| Crossing into 22% is a "cliff" | Brackets are marginal: only the dollars past the line are taxed at 22%. One extra dollar costs 22 cents more, not a jump on the whole income. A pre-tax dollar saves 22% only while it comes off the 22% slice. [IRS tax rates](https://www.irs.gov/filing/federal-income-tax-rates-and-brackets) | Wrong word, misleading |
| After 65, HSA money can be used for anything | Non-medical withdrawals at 65+ avoid the 20% penalty but are taxed as ordinary income, like a traditional IRA. Only qualified medical costs come out tax-free. [IRS Pub. 969](https://www.irs.gov/publications/p969) | Half true |
| Couples have $135,300 of "tax-free" capital gains room | The 0% band tops at $102,100 of taxable income; the larger figure only works if nearly all income is long-term gains. Wages fill the band first, and gains also raise AGI, which moves IRA phase-outs, credits and ACA subsidies. A $95k-salary couple has $40,300 of room. [Rev. Proc. 2026-35](https://www.irs.gov/pub/irs-drop/rp-26-35.pdf) | Holds only in a narrow case |
| Paste this prompt and a chatbot gives you an exact plan | Language models get bracket, cap and phase-out arithmetic wrong without a calculator. The prompt also leaves out the Roth IRA income limit, the wage base and the Roth catch-up rule, and most Roth IRAs aren't payroll elections. Run the numbers in code, as `paycheck-planner` does. (design) | Don't rely on it |
| Divide the 401(k) limit by your paychecks | The $25,500 limit is per person across every employer in the year. After a job change, subtract what the old plan took. Front-loading can also lose the employer match if the plan has no true-up. [IRS excess deferrals](https://www.irs.gov/retirement-plans/consequences-to-a-participant-who-makes-excess-deferrals-to-a-401k-plan) | Incomplete |
| The 2027 limits and brackets | All match Rev. Proc. 2026-35, Notice 2026-66 and Rev. Proc. 2026-24, including head of household. [Rev. Proc. 2026-24](https://www.irs.gov/pub/irs-drop/rp-26-24.pdf) | Correct |

## Run your own numbers

```bash
cd plugins/top30-finance/skills/paycheck-planner
python3 scripts/paycheck.py plan --status single --wages 100000 --k401 10000 \
  --hsa-coverage self --hsa max
python3 scripts/paycheck.py limits      # every figure and its IRS source
```

No network, standard library only. It refuses contributions over the limit left and prints a
not-tax-advice line with every plan.

## Self-check

<details><summary>You earn $210,000 single and put $4,500 in a payroll HSA. Payroll tax saved?</summary>

$4,500 x (1.45% + 0.9%) = $105.75. You're past the $192,300 Social Security wage base and over the
$200k Additional Medicare threshold, so the 6.2% part saves nothing.
</details>

<details><summary>You're 52, earned $170,000 last year at the same job, and max your 401(k). How much lowers this year's income tax?</summary>

$25,500. The $8,500 catch-up must be Roth because last year's wages were over $155,000, so it's
taxed now and grows tax-free instead.
</details>

<details><summary>Single, MAGI $165,500. How much can go in a Roth IRA?</summary>

$3,750: halfway through the $158k-$173k phase-out, so half of $7,500, rounded up to the next $10.
</details>

<details><summary>You switched jobs in July after deferring $15,000. 12 paychecks left. Max per paycheck at the new job?</summary>

($25,500 - $15,000) / 12 = $875. Check whether the new plan trues up the match before front-loading.
</details>

## Sources

- IRS, [2027 inflation adjustments, IR-2026-133 / Rev. Proc. 2026-35](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts)
- IRS, [Rev. Proc. 2026-35 (PDF)](https://www.irs.gov/pub/irs-drop/rp-26-35.pdf)
- IRS, [Notice 2026-66, 2027 retirement limits](https://www.irs.gov/pub/irs-drop/n-26-66.pdf) and [IR-2026-136](https://irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500)
- IRS, [Rev. Proc. 2026-24, 2027 HSA limits](https://www.irs.gov/pub/irs-drop/rp-26-24.pdf)
- IRS, [Pub. 969 (HSAs)](https://www.irs.gov/publications/p969) and [Pub. 590-A (IRAs)](https://www.irs.gov/publications/p590a)
- PayrollOrg, [SSA's 2027 Social Security wage base](https://www.payroll.org/news-resources/news/news-detail/2026/10/14/social-security-wage-base-increases-to-$192-300-for-2027)

General information, not tax advice.
