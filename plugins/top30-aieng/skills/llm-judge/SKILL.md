---
name: llm-judge
description: Build an LLM-as-a-judge you can trust. Writes the rubric (one criterion per verdict, pass/fail or a 3-point anchored scale, evidence quote, a cannot-judge option), lints judge prompts, calibrates the judge against 30-100 human labels (agreement, Cohen's kappa, weighted kappa, precision/recall, AUROC, per-segment, human-vs-human ceiling), and measures position bias (every pair judged both ways), verbosity bias and run-to-run stability. Use when someone says "LLM as a judge", "auto-grade outputs", "eval my chatbot", "can I trust this judge", "judge prompt", "pairwise eval", "is the judge biased", "/llm-judge". Not for scoring Claude Code skills (skill-evals) or retrieval quality (rag-eval).
---

# llm-judge

A judge is a model you are deploying to make decisions about other models, so it needs the same
treatment: a spec, labelled test data, a metric, and a check for known failure modes. The known
ones are favouring its own model family, favouring longer or more confident answers, favouring
whichever answer comes first, missing flawed reasoning behind a right-looking conclusion, and
drifting between runs. This skill builds the judge, then measures each of those before anyone
trusts its numbers.

Ideas from "Mastering LLM as a Judge" (Galileo e-book), Chip Huyen's *AI Engineering* (O'Reilly,
2025) chapter 3, and the Daily Dose of DS *AI Engineering* guide. Original text and code; see
[references/sources.md](references/sources.md).

Script: `J="python3 ${CLAUDE_PLUGIN_ROOT}/skills/llm-judge/scripts/judge.py"` (standard library,
never calls a model; the user runs the judge with their own model and keys).

## 1. Write the spec before the prompt

Ask for: what decision the judge feeds (ship/no-ship, regression alarm, ranking), the criteria,
5-10 real outputs that are clearly good and clearly bad, and whether a reference answer or source
exists. Then pick the shape from [references/rubric-patterns.md](references/rubric-patterns.md):

| Situation | Shape |
|---|---|
| Correctness with a gold answer or retrieved source | reference-based, pass/fail per claim |
| Quality with no reference (tone, helpfulness) | pointwise, one criterion per verdict, 3-point anchored |
| Choosing between two prompts or models | pairwise, both orders, ties allowed |
| Regression check in CI | pass/fail with an evidence quote, cheapest model that calibrates |

Start from the template and edit it:
`cp ${CLAUDE_PLUGIN_ROOT}/skills/llm-judge/examples/good-judge.md judge_prompt.md`.
Check: every criterion has its own verdict field, and you can name the output field that a
dashboard will read.

## 2. Lint the judge prompt

```bash
$J lint judge_prompt.md
```

Rules J01-J10: wide scales, scores with no anchors, no evidence quote, several criteria in one
score, no output format (error), verdict before reasoning, pairwise with no length or order rule,
no way to abstain, the judged text not delimited (error), correctness with no reference. Exit 1 on
an error. Compare with `examples/bad-judge.md` (8 findings) and `examples/good-judge.md` (clean).
Drop a finding only with a one-line reason.

## 3. Label a calibration set

30 items is a floor, 100 is comfortable. Cover the quality range and each segment you care about
(product area, language, query type). Two people label 20+ of them independently so you know the
human ceiling. The user runs the judge on the same items and saves one CSV: `id, segment, human,
human2, judge, judge_score, output`. Check: no item's human label was decided by looking at the
judge's verdict.

## 4. Calibrate

```bash
$J calibrate labels.csv --human human --judge judge --positive pass --segment segment --human2 human2 --id id --min-kappa 0.6
$J auroc labels.csv --human human --score judge_score --positive pass      # when the judge also gives a score
```

Expect agreement, Cohen's kappa with its band, precision and recall for the positive label, a
confusion matrix, kappa per segment, the human-vs-human ceiling and the first disagreements by id.
`--ordinal` adds quadratic weighted kappa for 1-3 or 1-5 scales. Exit 1 when kappa is below
`--min-kappa`. Read every listed disagreement: each is either a rubric gap (fix the prompt, go
back to step 2) or a labelling mistake (fix the label). A segment far below the others means the
judge needs that segment's context or a different rubric there.

Rules of thumb: kappa 0.6+ is usable for trend dashboards; for gating releases aim for 0.8 or the
human ceiling, whichever is lower. If the judge says "pass" too often, precision for pass drops:
that is the failure that ships bad outputs.

## 5. Measure the biases

```bash
$J swap pairs.jsonl --out cases.jsonl          # each pair in both orders
$J position cases.jsonl results.jsonl --min-consistency 0.9
$J length labels.csv --text output --score judge_score --human human_score
$J repeat runs.csv --id id --judge judge       # same items judged 3+ times
```

Expect: position consistency of 0.9+ and a first-slot win rate near 0.5; Spearman(length, judge
score) close to Spearman(length, human score); most items stable across runs. Fixes per bias are in
[references/biases.md](references/biases.md): randomise and run both orders, count flips as ties,
say length is not quality, extract claims and judge those, use a judge from a different model
family than the one judged, majority-vote unstable items, check reasoning not just conclusions.

## 6. Ship it with a re-check

Record the judge model id, prompt version and calibration numbers next to every score it produces.
Re-run step 4 when the judge model, the prompt or the product changes, and monthly on 20 fresh
human labels. Before trusting a new judge, run the read-only `judge-auditor` agent on the prompt
and the calibration output.

## When it fails

| Symptom | Fix |
|---|---|
| Kappa low everywhere | Rubric is vague: add anchors and an evidence quote, split criteria, re-label 10 items together to agree on meaning |
| Kappa fine overall, one segment poor | Give the judge that segment's reference material or write a segment rubric |
| Human-vs-human kappa also low | The task is subjective; judge narrower criteria, or report pairwise win rates instead of absolute scores |
| Judge passes almost everything | Ask for the evidence quote first and a fail example in the prompt; check precision for pass |
| Position consistency below 0.9 | Count flips as ties, add the order rule, try a stronger judge model |
| `calibrate` says a column is missing | It prints the columns it found; pass those names with `--human` and `--judge` |
| `auroc` finds no numeric rows | The score column has text; ask the judge for a number or use `calibrate` instead |

## Don'ts

- Don't report a judge's scores without its calibration numbers and the judge model id.
- Don't let the same model family judge its own outputs when ranking models.
- Don't tune the judge prompt on the same items you report calibration on; hold 20+ back.
- Don't put real customer data in example files; write synthetic examples.
