# Judge rubric patterns

Four shapes cover most uses. Each skeleton is original; adapt the wording to your domain.

## Reference-based (correctness)

Use when a gold answer, a policy, or retrieved context exists. The judge compares claims, it does
not decide truth from its own knowledge.

```
Compare the answer with the reference. Judge one thing: does the answer contradict or go beyond
the reference?

<reference>{reference}</reference>
<answer>{answer}</answer>

List each factual claim in the answer, mark it supported / unsupported / contradicted, then give
{"claims": [...], "verdict": "pass" | "fail" | "cannot_judge"}.
pass = no claim is contradicted or unsupported.
```

Claim extraction first, verdict second, is the cheapest fix for verbosity bias: a long answer
gets more claims checked, not more credit.

## Pointwise, one criterion

Use for qualities with no reference. One judge call per criterion, or one call that returns a
verdict per criterion; never one blended score.

```
Criterion: the reply tells the customer the next step they must take.
3 = names the step and where to do it. 2 = names the step, not where. 1 = no next step.
Return {"reasoning": "...", "evidence": "<quote>", "score": 1|2|3}.
```

## Pairwise

Use to choose between two prompts, models or versions. Humans and models are both more
consistent comparing than scoring.

```
Which reply better answers the question for this user? Length and order are not quality;
the replies were shuffled. If they are equally good, say tie.
<question>...</question>
<first>...</first>
<second>...</second>
Return {"reasoning": "...", "winner": "first" | "second" | "tie"}.
```

Run every pair in both orders (`judge.py swap`). A pair whose winner flips with order is a tie.
Report win rate with ties split half and half, and the number of pairs.

## Binary gate for CI

Use for regression checks. Pass/fail with an evidence quote, the cheapest model that calibrates
at kappa 0.8 or better, temperature 0 where the API allows it, and a fixed seed set of 50-200
items. A gate that flaps is worse than none: check run-to-run stability with `judge.py repeat`.

## Scale choice

| Scale | When | Watch for |
|---|---|---|
| pass/fail | gates, correctness, policy | lose nuance; split criteria instead of adding levels |
| 1-3 anchored | quality where "ok" exists | anchors must describe observable features |
| 1-5 anchored | only with written anchors and 100+ labels | judges cluster on 3-4 |
| 1-10, 0-100 | avoid | uneven spread, low agreement, false precision |

## Choosing the judge model

Start with a strong model to find the ceiling, then try cheaper ones and keep the cheapest whose
kappa stays within 0.05 of it. A small fine-tuned evaluator can replace a large general model for
one narrow check (groundedness, toxicity) once you have a few thousand labels; it is faster and
cheaper per call but has to be re-validated whenever the product's outputs change shape.
