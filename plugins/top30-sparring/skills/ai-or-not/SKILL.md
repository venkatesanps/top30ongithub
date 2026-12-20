---
name: ai-or-not
description: Decide whether AI should do a task at all, and if so how much - automate it, let AI do it with a spot-check, let AI draft while you decide, use AI only as a critic, or do it yourself - from eight quick questions (data rules, what's lost by not doing it yourself, task kind, whether you'd spot a wrong answer, how long checking takes, what a mistake costs, how often, minutes by hand). Gives a verdict with the main reason, how to use AI for it and the check to do; triages a whole task list from a CSV and names what to automate first. Grounded in the jagged-frontier and METR studies. Use when the user asks "should I use AI for this", "is this a good use of Claude", "when shouldn't I use AI", wants to sort their tasks by what to hand over, or before building an automation or agent for a task.
---

# AI or not

Most people pick up AI by habit: either for everything or for nothing. This skill makes the
call per task, explains it, and says what checking the result looks like. It pushes back both
ways: on handing over what shouldn't be handed over, and on doing by hand what should be
automated.

```bash
A="python3 ${CLAUDE_PLUGIN_ROOT}/skills/ai-or-not/scripts/ai_or_not.py"   # or this folder's scripts/
```

Standard library Python 3.9+; it reads only the CSV you give it and sends nothing anywhere.

## Steps

### 1. Get the task and answer the eight questions

Get the task in one line and what the result is used for, if the user hasn't said.
`$A questions` lists the questions with their allowed answers; `$A kinds` lists task kinds by frontier
zone. Infer what the user has already told you and ask only for the rest, one question at a
time, at most four. Always ask about `data` when the material is a client's, a customer's,
regulated or someone else's: never assume it's allowed.
*Check:* you can name the deliverable and who sees it, and you have `kind`, `check`, `stakes`
and `judge`; `own`, `data` and `repeat` default to
`none`, `ok` and `once` only when nothing suggests otherwise.

### 2. Get the verdict

`$A check --kind draft --check minutes --stakes medium --judge yes --own voice --repeat once --minutes 20`
(`--json` for machine-readable output).
*Check:* the output has a verdict, a main reason and a "how". Read the reasons: if one rests on
an answer you guessed, confirm it with the user and run it again.

### 3. Tell the user, in this order

The verdict in one line; the main reason in plain words; how to use AI for it (or not); the
check to do on the result. If the verdict is `automate`, offer to write the skill or schedule
it. If it's `yourself` because they can't judge the answer, say who could. Don't soften a "do
it yourself" into "AI could help a bit"; that's the failure this skill exists to prevent.
*Check:* the user knows what to do next with this task.

### 4. For a whole list, triage

Put the tasks in a CSV with the header
`task,kind,check,stakes,judge,own,data,repeat,minutes` (the last four optional), then
`$A triage tasks.csv`. It prints a table sorted from "automate" to "ask first" and lists what to
automate first.
*Check:* every row has a verdict; start with the "Double down" line.

### 5. Re-check after a few runs

For anything handed over, the first few runs are the test: time them against doing it by hand,
and keep the failures. If checking takes longer than expected, or a wrong answer got through,
run `check` again with the new answers.
*Check:* the verdict still holds with what you've now seen.

## How the verdict is made

A fit score adds up the task kind (inside the frontier 2, on the edge 1, outside 0), how cheap
checking is (instant 2, minutes 1, hard 0) and whether you'd spot a wrong answer (yes 2, partly
1, no 0), minus what a mistake costs (low 0 to irreversible 3). Then hard limits apply, whatever
the score:

| Condition | Most AI it allows |
|---|---|
| Data not allowed in this tool / unknown | Not in this tool / Ask first |
| Task kind outside the frontier | AI as critic |
| You can't judge the answer and mistakes cost something | Do it yourself |
| Mistake is irreversible | AI drafts, a second person reads it |
| Personal message, or you're learning the skill | AI as critic |
| Carries your name, or the decision is yours | AI drafts, you decide |
| Quicker by hand than prompting and checking, and it's one-off | Do it yourself |

Repeated weekly or daily, low or medium stakes, not hard to check, and safe to hand over:
**automate**. [references/evidence.md](references/evidence.md) says which study each rule
comes from and how far to trust it.

## When it fails

| Failure | Fix |
|---|---|
| `kind '...' isn't one of` | `$A kinds`; use `other` if nothing fits (treated as on the edge) |
| `stakes is missing` in triage | Every row needs kind, check, stakes and judge |
| Verdict feels wrong | Read the "also" lines: usually one answer was guessed. Fix that answer, not the rules |
| The user wants AI anyway | It's their call. Give the check step for the riskiest part and say what to watch for |
| Data rules unclear | Verdict stays "Ask first"; point to their AI policy or the data owner |

## Don't

- Don't skip the data question because the task looks harmless.
- Don't present the score as precise: it's a structured way to ask the right questions.
- Don't treat a study's numbers as true for today's models; they say where to look, and the
  user's own first runs say what's true for them.
