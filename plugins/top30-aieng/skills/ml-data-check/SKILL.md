---
name: ml-data-check
description: Catch data leakage and distribution drift in tabular ML data before a model's numbers are trusted. Checks a train/test split for duplicate rows across splits, shared ids, shared groups (customers, merchants, patients), test rows older than train rows, single features that predict the target almost perfectly, columns named like post-outcome fields, missingness that tracks the label, id-like features and target shift; and compares a reference and a current dataset with PSI per column, new categories, null-rate and median changes. Use when "the model is too good to be true", "offline great, production bad", "check my split", "data leakage", "feature drift", "PSI", "training-serving skew", before a model review, "/ml-data-check". Not for LLM fine-tuning datasets (finetune-planner).
---

# ml-data-check

When a model scores far better offline than it ever does in production, the usual cause is not
the algorithm but the data: the test set shares rows, people or time with training, or a feature
is recorded after the outcome it predicts. And after launch, the inputs drift away from what the
model learned on. Both are checkable from the CSVs alone, in seconds.

From Chip Huyen's *Designing Machine Learning Systems* (O'Reilly, 2022) chapter 5 (common causes
and detection of data leakage) and chapter 8 (distribution shifts and monitoring), and Aurélien
Géron's *Hands-On Machine Learning with Scikit-Learn and TensorFlow* (O'Reilly, 2017) on test-set
construction and its end-to-end project checklist. Original text and code; details in
[references/leakage.md](references/leakage.md).

Script: `L="python3 ${CLAUDE_PLUGIN_ROOT}/skills/ml-data-check/scripts/leak.py"` (standard library,
reads CSVs, trains nothing).

## 1. Export the splits

Ask for the train and test (or validation) sets exactly as the training code sees them, as CSV,
plus the names of the target, row id, timestamp and grouping columns (customer, merchant,
patient, session). Sample big tables: the script reads the first `--sample` rows (default
200,000). Check both files have the same header: `head -1 train.csv; head -1 test.csv`.

## 2. Check the split

```bash
$L split train.csv test.csv --target is_fraud --id txn_id --time txn_date --group merchant_id
```

Errors (exit 1): L01 identical feature rows in both splits, L02 shared ids, L03 shared groups,
L05 a single feature predicting the target with >98% accuracy (or Spearman >0.95 for a numeric
target). Warnings: L04 test rows older than train rows, L05b strong single features, L07 blanks
that track the label, L08 id-like features. Info: L06 post-outcome names, L09 target shift.
`examples/train.csv` and `test.csv` (synthetic card transactions) trip all of these.

## 3. Confirm each finding with the data owner

For every L05, L06 and L07, ask one question: "at the moment we make the prediction, is this
value already known?" Find where the column is written in the pipeline, for example
`grep -rn "dispute_reason" models/ sql/`, and read the job that fills it. If it is filled by the process that produces the outcome (a chargeback flag, a dispute
reason, a closed date), drop it or rebuild it as of prediction time. Check: each kept feature
has a one-line note on when it becomes available.

## 4. Re-split and re-score

Fix the split (de-duplicate first, split by time for time-correlated data, by group when rows of a
group share outcomes), drop the leaking features, retrain and re-run
`$L split train_v2.csv test_v2.csv --target is_fraud --id txn_id --time txn_date --group merchant_id`
until it exits 0. Expect the offline score to fall; the new score is the honest one. Report old and new
side by side.

## 5. Monitor drift after launch

```bash
$L drift reference.csv current.csv --cols amount,mcc,country --fail-psi 0.25
```

Compare the training data (or last month's scoring inputs) with recent scoring inputs. Expect
PSI per column with a band (under 0.1 stable, 0.1-0.25 moderate, over 0.25 major), new categories
with their share, null-rate changes and median shifts. Exit 1 above `--fail-psi`, so it can run
on a schedule. Check the pipeline before blaming the world: units, joins, defaults and new
upstream codes cause most sudden shifts.

## When it fails

| Symptom | Fix |
|---|---|
| `column ... missing from one of the files` | The files have different headers; export both from the same query |
| L05 on a legitimate strong feature | Keep it if it is known at prediction time; note why in the model card |
| L04 though data isn't time-related | Fine to ignore; say so in the report |
| Drift on every column at once | Usually a pipeline change (new source, unit, join); diff the two queries first |
| Script slow on a big file | Pass `--sample 100000` or export a random sample |

## Don'ts

- Don't tune on the test set; once it has guided a decision it is a validation set.
- Don't paste production data with personal fields into a chat; drop or hash them first.
- Don't treat PSI as a verdict on model quality; it says the inputs moved, not that predictions
  are wrong. Check performance on labelled recent data when labels arrive.
