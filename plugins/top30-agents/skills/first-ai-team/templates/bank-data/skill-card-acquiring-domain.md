---
name: card-acquiring-domain
description: Domain checks for merchant services and card acquiring data - merchant hierarchy, the transaction lifecycle from authorization to funding, fees and interchange, chargebacks, and card data handling - so pipelines, metrics and reports keep business meaning. Use when a change touches merchant, transaction, settlement, fee or dispute data.
---

# Card acquiring domain checks

1. Hierarchy. Merchants roll up through several levels (for example corporate or chain → legal
   entity or business unit → location/outlet → terminal), each with its own identifier, and
   reports aggregate at different levels. Check: discovery.md names the levels, their keys and
   which level every report and metric aggregates at; hierarchy changes over time are an SCD2
   dimension, and facts join to the version valid on the transaction date.
2. Lifecycle. A transaction moves through authorization → capture → clearing → settlement →
   funding, with possible reversals, refunds, chargebacks and representments. Each stage has its
   own date and amount. Check: every metric states which stage and which date (transaction,
   settlement, funding) it uses; "sales" on transaction date and "funded" on funding date are
   different numbers and both are right.
3. Money. Store amounts in minor units or exact decimals with the currency; keep the original and
   the settlement currency and the FX rate source and date. Fees (interchange, scheme fees,
   processing markup, per-item fees) are separate lines, not netted early. Check: control totals
   per currency per settlement date tie gross = net + fees + adjustments.
4. Disputes. Chargebacks carry a reason code and a lifecycle of their own and land weeks after the
   sale; metrics like chargeback ratio need the denominator period stated. Check: late-arriving
   disputes update the right period by the rule in plan.md.
5. Card data. Analytics never needs a full card number: use tokens, or first six and last four at
   most where policy allows; the scanner blocks full numbers in code, prompts and outputs. Check:
   `python3 controls/verify.py scan-changes` is clean, and no model selects a raw PAN column.

## When it fails

| Symptom | Fix |
|---|---|
| Report totals differ by a few days of volume | Different date basis (transaction vs settlement vs funding) or cut-off time zone |
| Merchant counts jump after a hierarchy change | Facts joined to the current hierarchy instead of the version valid on the transaction date |
| Net doesn't tie to gross minus fees | A fee type netted in one source and itemised in the other; reconcile by fee line |
