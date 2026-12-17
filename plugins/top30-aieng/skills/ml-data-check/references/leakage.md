# Data leakage and drift: what the checks cover

Paraphrased from the sources at the end (checked 2026-12-16).

## Common causes of leakage, and which rule catches it

| Cause | Example | Caught by |
|---|---|---|
| Random split of time-correlated data | prices, clicks or fraud on the same day end up in both splits | L04 (needs `--time`) |
| Duplicates across splits | merged datasets that contain each other; oversampling before splitting | L01 |
| Group leakage | two scans of one patient, many transactions of one merchant, split across sets | L03 (needs `--group`) |
| Shared ids | the same record exported twice | L02 |
| Feature recorded after the outcome | chargeback flag, dispute reason, account-closed date | L05, L06, L07 |
| Leakage from the data generation process | a field that is only filled for one class, a source system that implies the label | L07, L05 |
| Scaling or imputing with statistics from all data | mean from train+test used to scale | not visible in the data: read the pipeline |
| Using the test set to choose features or hyperparameters | "looked at test errors, added a feature" | not visible: process rule |

Ways to detect it beyond these checks: measure how much each feature (and pairs of features)
predicts the label on its own; run ablations and investigate any feature whose removal hurts
far more than expected; be suspicious of a new feature that improves the score a lot.

## Splitting rules

1. De-duplicate, then split; oversample only the training split, after splitting.
2. Time-correlated data: train on earlier periods, validate and test on later ones.
3. Grouped data: put each group entirely in one split.
4. Compute scaling, imputation and encoding statistics on the training split only.
5. Use stratified sampling for small or skewed targets so every split has enough of each class.
6. Keep the test set for the final estimate only.

## Distribution shift

| Type | What changes | Typical cause |
|---|---|---|
| Covariate shift | the inputs P(X) | new customer mix, new channel, seasonality |
| Label shift | the outcome mix P(Y) | fraud wave, policy change |
| Concept drift | the relationship P(Y given X) | fraudsters adapt, prices change meaning |

Detection: compare summary statistics and distributions of inputs and predictions over time
windows (PSI, or two-sample tests such as Kolmogorov-Smirnov for numeric columns), and model
performance on labelled recent data when labels arrive. Many apparent shifts are pipeline bugs:
a unit change, a broken join, a new default value. Responses: re-train on recent data on a
schedule, weight recent data, or design features that are more stable.

PSI bands used by `leak.py drift`: under 0.1 stable, 0.1-0.25 moderate, over 0.25 major. These are
an industry convention (credit risk), not from the sources above.

## Project checklist (condensed)

Adapted from the end-to-end ML project checklist in Géron's *Hands-On Machine Learning*:

1. Frame the problem: business objective, how the model's output is used, current solution,
   metric aligned with the objective, minimum useful performance.
2. Get the data: sources, size, legal and privacy constraints; set the test set aside early.
3. Explore on a copy of the training data only.
4. Prepare: cleaning, imputation, feature engineering as functions you can re-run.
5. Shortlist models with quick baselines; compare with cross-validation.
6. Fine-tune hyperparameters; evaluate once on the test set.
7. Present: what works, what doesn't, assumptions and limits.
8. Launch: monitoring of inputs and live performance, re-training plan, rollback.

## Sources

- Chip Huyen, *Designing Machine Learning Systems* (O'Reilly, 2022), chapter 5 "Feature
  Engineering" (Data Leakage: common causes, detection) and chapter 8 "Data Distribution Shifts
  and Monitoring".
- Aurélien Géron, *Hands-On Machine Learning with Scikit-Learn and TensorFlow* (O'Reilly, 1st edition, 2017),
  chapter 2 (creating a test set, stratified sampling) and Appendix B "Machine Learning Project
  Checklist".
