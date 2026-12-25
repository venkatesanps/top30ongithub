---
name: skill-evals
description: Test agent instructions and skills on real cases scored pass or fail instead of judging by feel - cases from runs you corrected (about a third of them hard), simple checks (must say, must not say, word limits, a script), three replicates per case with tokens and turns recorded, a prune rule locked before the first run, a hidden holdout set run only on the first and final version, before/after and ablation comparisons, blinded outputs for a separate judge plus a check that the judge grades like you, a locked overnight improve loop (only SKILL.md may change, keep or revert on score, stop at 20 rounds or 95%), which instruction files the agent opened, and an inventory of what loads every session. Live runs need the user's approval. Use when a skill or CLAUDE.md/AGENTS.md changed and you need to know if it got better, when asked which instructions earn their context, to improve a skill against tests, or to run evals on a skill.
---

# Skill evals

Agents don't give the same answer twice, and a skill that looks better on one run can be worse
on the next. This skill replaces "it feels better" with a small, honest test: real cases, pass or
fail checks, three replicates, a rule decided before you see the results.

`scripts/evals.py` is standard-library Python. It sends nothing anywhere itself; the **runner**
you give it does. A runner that calls a model (`claude`, `codex`, `gemini` ...) is refused unless
you pass `--approved`, because every case runs three times on the user's plan or key. Ask first,
with the count: "5 cases x 3 reps x 2 conditions = 30 runs".

```bash
E=plugins/top30-agents/skills/skill-evals/scripts/evals.py   # or wherever the skill is installed
```

## 1. Measure what's loaded

```bash
python3 $E inventory . --exclude 'sources/*'
```

Lists every agent-facing file (CLAUDE.md and its `@imports`, AGENTS.md, cursor rules, skills and
their references, subagents, commands), its size, how it loads, and how many lines read like
rules. Check the first line: the tokens that load **in every session** are the ones that must
earn their place. For each rule-like line decide: it restates the code (delete it), a tool can
enforce it (write the lint, type or test, then delete the line), or it's a judgment call no check
can make (keep it, short). Do the enforceable ones before any eval.

## 2. Collect real cases

```bash
python3 $E init evals/weekly-status.json
python3 $E lint evals/weekly-status.json
```

Each case is a prompt from a run the user had to correct, with one check per correction:

| Check | Passes when |
|---|---|
| `contains` / `not_contains` | the output has (or lacks) the text, ignoring case |
| `regex` / `not_regex` | the pattern matches (or doesn't) |
| `max_words` / `min_words` | the length is in range |
| `command` | a script given the output on stdin exits 0; it runs in the replicate's folder (`$EVAL_WORKDIR`), so it can test files the agent built |

Give every check a `why` (the correction it encodes) and every case a `source`. Five to twenty
real cases beat a hundred invented ones; mark about a third `"hard": true` (the edge cases it got
wrong), or a high score means little. Expect `lint` to report 0 errors before moving on.

**Hidden cases.** Put about five more real cases in a second file with `"holdout": true` at the
top, and keep it, its `.lock` and its results **outside** the folder the agent works in (for
example `--out ../hidden-runs`). Nobody tunes against it: `run` refuses the file or its `--out`
inside `--workdir`, allows two runs per set of hidden cases (the starting version and the final
one), and `compare` won't mix it with tuning runs. If the tuned score rises and the hidden
score doesn't, the skill learned the tests, not the job.

## 3. Pre-register, then run

```bash
python3 $E lock evals/weekly-status.json          # writes .lock; commit both now
python3 $E run evals/weekly-status.json --condition before --workdir . --text .claude/skills/weekly-status \
  --runner "claude -p --output-format stream-json --verbose --permission-mode acceptEdits" --approved
```

`lock` records the cases and the prune rule (`keep_larger_if_median_beats_by`, default 2 points)
before any results exist; `run` refuses if either changed since. Each replicate runs in a fresh
copy of `--workdir`, so one can't leave state for the next. `--text` names the instructions under
test, so the scorecard knows each condition's size.

- **Before/after a skill edit:** run `before`, edit the skill, run `after`.
- **Ablation:** make worktrees that differ **only** in the text under test and run each as a
  condition, e.g. `A` full instructions and skills, `B` domain-only, `C` minimal root CLAUDE.md.
  User-level memory and installed plugins load in every condition; they don't bias the
  comparison, but check the transcript's first `init` line to confirm what each condition loaded.

Confirm each run printed a pass count per replicate; a replicate that exits non-zero fails.

## 4. Score and decide

```bash
python3 $E score runs/after --why
python3 $E compare runs/before runs/after --mode before-after --cases evals/weekly-status.json
python3 $E compare runs/A runs/B runs/C --cases evals/weekly-status.json
```

`score` shows checks passed per replicate and flags cases that vary between runs. With a runner
that prints stream-json or json (`claude -p --output-format stream-json --verbose`), each
replicate also records its tokens and turns, and both appear in `score` and the scorecard.
`compare` prints the scorecard and the verdict: in `before-after` mode keep the change only if
the median didn't drop and no case got worse, and on a tied score revert it if tokens rose more
than 25% (set `"max_token_increase_on_tie"` in the `prune_rule` before locking to change that); in `prune` mode the smallest text set wins unless a larger one
beats it by the locked margin, and it lists which cases each extra text helped or hurt. Report the
verdict as printed; don't override it after seeing the numbers.

When someone else claims "X% fewer tokens", ask what the baseline was. Google reported 63% fewer
tokens per correct answer for its Gemini docs MCP plus skills, against plain prompting that passed
7.7% of its cases: per-correct-answer cost is huge when the baseline is almost never right.
Compare against the strongest simple alternative, not the weakest.

## 5. Blind a judge (when checks can't capture quality)

```bash
python3 $E blind runs/A runs/B runs/C --out blind --key ../eval-key.json --strip main feature-x
python3 $E unblind blind/GRADES.json --key ../eval-key.json
```

`blind` shuffles every output under neutral labels and removes condition names, SHAs and any
`--strip` words; the key must stay outside the folder. Give the judge (a different model or a
person) only that folder and a rubric; it fills `GRADES.template.json`. Verify every label got a
grade before `unblind`, which gives judge points per condition.

**Check the judge before trusting it.** Add `--human 10` to `blind`: it writes
`HUMAN.template.json` beside the key, outside the judged folder, with 10 labels for the user to
grade without seeing the judge's grades. Then:

```bash
python3 $E agree blind/GRADES.json ../HUMAN.json          # --pass-at 3 if grades are scores
```

It prints agreement, Cohen's kappa and every disagreement, split into "judge too lenient" and
"judge too strict". It refuses (exit 1) under 10 labels, under `--min` agreement (0.8 by
default), or when the judge or the user passed or failed everything, because agreement means
nothing then. Fix the rubric on the disagreements and regrade.

## 6. See what was actually opened

```bash
python3 $E opened runs/A --text CLAUDE.md docs/architecture.md .claude/skills
```

From stream-json transcripts: how many replicates opened each file and which skills were invoked.
A file that sits on disk and is never opened costs nothing but helps nothing; a file in CLAUDE.md
costs tokens every session whether or not it helps. Check the never-opened list before deleting.

## 7. Improve a skill overnight, safely

The idea comes from Karpathy's autoresearch (one editable file, a fixed evaluator, keep a change
only if the score improves, otherwise revert). Here the tests and grader stay locked and only the
skill file may change:

```bash
python3 $E run evals/cases.json --condition r0 --workdir . --text .claude/skills/x/SKILL.md --runner "..." --approved
python3 $E loop-start evals/cases.json --workdir . --edit .claude/skills/x/SKILL.md --baseline runs/r0 \
  --holdout ../hidden.json --max-rounds 20 --target 0.95
# each round: an agent edits only SKILL.md using the failing checks, then
python3 $E run evals/cases.json --condition r1 --workdir . --text .claude/skills/x/SKILL.md --runner "..." --approved
python3 $E loop-step loop runs/r1
```

`loop-start` prints the worst-case run count (rounds x cases x reps, plus one edit a round): ask
the user with that number before any round that calls a model. `loop-step` keeps the edit if
the median rose, otherwise puts the best version back; it fails if **any other file** in the
workdir changed (tests, grader scripts, data), and refuses a run made before the latest edit. It
stops at the round limit, the target pass rate or `--max-minutes`, then points to the hidden cases:
run them once, with `--out` outside the workdir. Every version tried is saved in the state folder. Before accepting the result,
diff it against the starting version and read three outputs yourself: a score can climb while the
work gets worse in ways no check measures.

## 8. Act on it

Delete what failed the locked rule, add a case for every new correction, and turn a recurring
failure into a check, lint or test rather than another paragraph of instructions. Then confirm
the score held on a fresh run of the kept condition:

```bash
python3 $E compare runs/kept runs/after-prune --mode before-after --cases evals/weekly-status.json
```

## When it fails

| Failure | Fix |
|---|---|
| `not pre-registered` | `evals.py lock CASES.json`, commit it, then run |
| `changed after it was locked` | Undo the edit, or start a new round: delete the `.lock`, lock again and rerun every condition |
| `calls a model ... Rerun with --approved` | Ask the user with the run count; add `--approved` only after a yes |
| `no transcript.jsonl files` for `opened` | Use a runner that prints stream-json: `claude -p --output-format stream-json --verbose` |
| Every replicate fails with `runner exited 1` | Open `stderr.txt` in the replicate folder; usually a permission prompt in `-p` mode, so add `--permission-mode acceptEdits` |
| Medians tie and cases flip between runs | The cases are too few or too loose: add real cases or sharper checks before trusting a verdict |
| `these runs used different cases files` | Rerun the older condition with the current locked file |
| `tokens and turns: not recorded` | Use a runner that prints stream-json or json; plain text has no usage |
| `same score but ... more tokens` | The change bought nothing and costs more: revert it, or lock a higher limit before the next round |
| `holdout file inside --workdir` | Move the hidden cases and their `.lock` outside the folder the agent sees |
| `--out ... is inside --workdir` (holdout) | Write holdout results outside: `--out ../hidden-runs` |
| `already run 2 times with these cases` | The hidden set is used up: write fresh hidden cases and lock them |
| `agree` says don't rely on the judge | Read the listed disagreements, add a passing and a failing example to the rubric, regrade |
| `files other than SKILL.md changed` | Undo them (`git checkout`/`git stash`), then rerun the round; the loop never edits tests |
| `changed after ... ran` | The run tested an older version: run the current file again before `loop-step` |
