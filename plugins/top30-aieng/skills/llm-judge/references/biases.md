# Judge biases: how to measure each and what fixes it

| Bias | What it looks like | Measure | Fix, strongest first |
|---|---|---|---|
| Position | prefers the first (or second) answer shown | `judge.py swap` + `position`: consistency, first-slot win rate | run both orders and count flips as ties; state that order is random; stronger judge |
| Verbosity | longer answers score higher regardless of content | `judge.py length`: Spearman(words, score) vs the same for humans | extract claims and judge claims; state that length is not quality; cap answer length shown |
| Self-preference (nepotism) | rates its own model family higher | calibrate per source model (`--segment source_model`) | judge from a different family; average two judges from different families |
| Authority | trusts answers that cite sources or sound certain, even fake ones | seed items with fabricated citations, check the judge fails them | give the judge the real sources; require it to verify each citation |
| Beauty / formatting | rewards markdown, headings, emoji | same answers with and without formatting | strip formatting before judging, or judge content and format separately |
| Fallacy oversight | accepts a right-looking conclusion reached by bad reasoning | seed items with a correct answer and a broken derivation | judge the steps, not only the final answer; ask for the first wrong step |
| Attention / long context | misses details deep in long inputs | items with the decisive fact placed early, middle, late | judge chunks or extracted claims; use a model with better long-context recall |
| Inconsistency | the same item gets different verdicts on re-runs | `judge.py repeat`: all-runs-agree rate | temperature 0, majority vote of 3, tighter anchors |
| Leniency | almost everything passes | judge label distribution vs human (`calibrate`) | evidence quote before verdict; include a failing example in the prompt |

## Seeded probes

A small probe set catches most of these in an afternoon: 10 pairs where the shorter answer is
better, 10 answers with a fabricated citation, 10 right answers with a wrong derivation, 10 items
with the key fact buried mid-context. Label them yourself; the right verdict is known by
construction. Run them whenever you change the judge model or prompt.

## Reporting

Next to every judge-derived number, report: judge model id, prompt version, calibration kappa and
n, position consistency for pairwise, and the date it was last calibrated. A number without these
can't be compared with next month's.
