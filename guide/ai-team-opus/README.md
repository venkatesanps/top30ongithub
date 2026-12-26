# Building an AI team with Opus 5.6, checked (December 2026)

Built from an eight-page "Build your AI team with Opus 5.6" series (an independent guide,
December 2026): pick an effort level, see what it costs, set up a boss with scout, builder and
critic subagents, guard it with permission rules, and improve it weekly. Rewritten here in my
own words, each claim checked against the Claude Code docs, and built into
[`first-ai-team`](../../plugins/top30-agents/skills/first-ai-team/).

**Verdict:** the shape is right and most facts hold: the model's price, context and default
effort, the benchmark scores by effort, per-agent `effort` in agent files, and the order Claude
Code reads permission rules in. Two safety claims are weaker than the pages suggest. The critic
gets Bash, so "can't edit" is only an instruction. The ask rules stop a push or a delete typed
the usual way, not every way. The per-task dollar figures and two benchmark tables couldn't be
confirmed. See [Checks and corrections](#checks-and-corrections).

## How to use this

| Step | Time | What |
|---|---|---|
| 1 | 10 min | Read the eight parts below |
| 2 | 10 min | Read [Checks and corrections](#checks-and-corrections) before you copy any settings |
| 3 | 20 min | `team_kit.py init` a team, then `check`, `hook-test` and `stop-drill` ([Build it](#build-it-with-first-ai-team)) |
| 4 | a week | One real task a day with the four-line template; log the numbers; one weekly review |

## The eight parts

1. **Effort.** Same model, five effort levels. Start at the default (medium) or low, move up one
   level only when a task fails. On the benchmark shown, low and medium score the same.
2. **Cost.** Higher effort means more thinking tokens and a higher bill. On a coding benchmark,
   max costs about ten times low for no better score; on a broad index, max buys about six points
   for about seven times the price.
3. **Team.** You give one goal to a boss (the main session) that plans and hands work to three
   subagents: a scout that finds facts, a builder that makes the change, and a critic that tries
   to break it. You keep the stop button for push, publish, delete and pay.
4. **Setup.** Twelve steps, each with what you should see: switch model and effort, paste one
   setup prompt, answer its questions, list the agents, open the permissions, try a tiny task, ask
   it to push and say no, then commit the `.claude` folder.
5. **Files.** Three agent files with tools, model and effort; a settings file with deny rules
   for secrets and ask rules for push, publish, merge and delete; six team rules in CLAUDE.md.
6. **Flow.** Nine moves from goal to your yes, with what each handoff carries and when to stop,
   and the order permission rules are read in: deny, then ask, then the mode decides.
7. **Run.** A four-line task template (goal, where to look, done when, never) with three filled
   examples, six quick fixes, a Friday prompt that proposes changes without making them, and a
   first-30-minutes checklist.
8. **Improve.** A weekly loop (work, collect corrections, find the three that repeat, suggest one
   line each, your yes, retest), a first week day by day, when to move effort up, five numbers to
   track, and saving your best task as a skill.

## Checks and corrections

| The guide says | Check | Verdict |
|---|---|---|
| Opus 5.6 costs $4 / $20 per million tokens, has a 1M context and starts at medium effort | Matches published write-ups of the model page. [SmartScope](https://smartscope.blog/en/blog/claude-opus-5-6-4-20-api-pricing-2026/), [ClaudeLog](https://claudelog.com/faqs/what-is-claude-opus-5-6/) | Correct |
| Index scores by effort: 59 low, 59 medium, 61 high, 62 xhigh, 65 max; 34.4K tokens at medium, 199K at max | Same figures in a write-up that cites the Artificial Analysis effort breakdown. [OrcaRouter](https://www.orcarouter.ai/blog/how-to-use-claude-opus-5-6) | Correct |
| Cost per task $1.69 (low) to $12.39 (max); FrontierCode scores; the Opus 5.5 to 5.6 table | Another write-up of the same chart reads $1.44 to $11.56; I found no source for the coding scores or the 5.5 to 5.6 table. The ratio (max about 7-8x low) holds either way. [GEO Toolbox](https://geotoolbox.ai/blog/claude-opus-5-6) | Not verified |
| Each agent file can set its own effort | `effort` is a documented frontmatter field for subagents. [Subagents docs](https://code.claude.com/docs/en/sub-agents) | Correct |
| The critic has "no edit tools" and only reports | Its file gives it Bash, and Bash can write files, run git and delete. "Do not fix anything" is an instruction, not a control. A hook can hold it to read-only commands: Claude Code sends `agent_type` with each subagent's tool calls. [Hooks docs](https://code.claude.com/docs/en/hooks) | Wrong as written |
| Ask rules for push, publish, merge and delete are the stop button; steps 10-11 prove it | A Bash rule matches the way Claude usually types the command; the docs list forms it misses, such as `git -C . push`, `git -c ... push`, a full path or `bash -c`. Steps 10-11 test only the usual form. A hook has to stop the other forms, and branch protection on the remote stops what no pattern catches. [Permissions docs](https://code.claude.com/docs/en/permissions) | Usual form only |
| The stop button covers push, publish, delete and pay | The settings file has no rule for paying or for web requests that send data. (design) | Missing |
| Deny rules keep `.env` and `secrets/` away from Claude's file tools | Read deny rules apply to the built-in file tools (best effort for Grep and Glob), not to a program Bash runs. The guide's own "not a wall" note says so. [Permissions docs](https://code.claude.com/docs/en/permissions) | Holds for file tools |
| An ask rule prompts every time, even in auto mode | Correct, including when the command is part of a longer one joined with `&&` or inside a subshell. [Permissions docs](https://code.claude.com/docs/en/permissions) | Correct |
| Rules are read deny first, then ask, then auto mode decides | Deny, then ask, then allow; the first match wins and specificity doesn't change the order. With no match, the permission mode decides. The guide leaves out allow rules. [Permissions docs](https://code.claude.com/docs/en/permissions) | Correct, incomplete |
| Paste one prompt and Claude writes the agents, rules and settings | Writes to `.claude/` are protected and aren't auto-approved in any mode but bypassPermissions, so you're asked each time. Read the settings Claude wrote before you say yes: it is writing its own limits. [Permission modes docs](https://code.claude.com/docs/en/permission-modes) | Read before yes |
| The critic runs at low effort | Low and medium score the same on the index, but the critic is the last check before you; a missed bug costs more than its tokens. Start it at medium and lower it only if bugs found after PASS stay at zero. (design) | Judgment call |
| "Four Opus agents" | Three agent files; the fourth, the boss, is your main session. (design) | Minor |

## Build it with first-ai-team

The kit's starter team has a planner, researcher (scout), builder, reviewer (critic), router and
weekly coach, an approval gate for anything that leaves the folder, a dry run on past tasks and a
weekly review. From this guide it gained:

- `effort` in every agent file: low for the researcher and router, medium for the rest.
- A read-only reviewer that holds: the gate allows its Bash only for reading, searching, git
  status/diff/log, the checks and tests, and its one line in `reviews/log.md`.
- `team_kit.py stop-drill`: push, publish, merge, delete and payment commands tried the usual way
  and the ways around a rule, a push hidden in a script, and the known gaps with their remedy.
- `playbooks/task.md`: the four lines (Goal, Look at, Done when, Never) and the order the team
  follows them in.
- The five numbers in the weekly digest, compared with the week before, and one line to delete
  in each weekly review.

```bash
K="python3 plugins/top30-agents/skills/first-ai-team/scripts/team_kit.py"
$K init my-team --write && $K check my-team && $K hook-test my-team && $K stop-drill my-team
```

## Self-check

<details><summary>Your critic's file lists Read, Grep, Glob and Bash. Can it change a file?</summary>

Yes: `sed -i`, `echo > file` or `git commit` all run through Bash. Only a hook that checks its
commands, or taking Bash away, keeps it read-only.
</details>

<details><summary>Your settings ask before `git push *`. Claude runs `git -C . push origin main`. What happens?</summary>

The rule doesn't match that form, so it runs without the prompt you expected. A hook pattern that
covers the forms, plus branch protection on the remote, is what stops it.
</details>

<details><summary>Low and medium score the same. Should every agent run at low?</summary>

Not by default. Finding and routing can; the agent whose misses reach you (the critic) shouldn't
until the numbers show it isn't missing anything.
</details>

<details><summary>Bugs found after PASS went from 0 to 2 this week. What's the usual first fix?</summary>

Give the critic the exact test that would have caught them, then rerun last week's tasks.
</details>

## Sources

- Claude Code docs: [subagents](https://code.claude.com/docs/en/sub-agents), [permissions](https://code.claude.com/docs/en/permissions), [permission modes](https://code.claude.com/docs/en/permission-modes), [hooks](https://code.claude.com/docs/en/hooks)
- Write-ups of the model and benchmarks: [OrcaRouter](https://www.orcarouter.ai/blog/how-to-use-claude-opus-5-6), [GEO Toolbox](https://geotoolbox.ai/blog/claude-opus-5-6), [SmartScope](https://smartscope.blog/en/blog/claude-opus-5-6-4-20-api-pricing-2026/), [ClaudeLog](https://claudelog.com/faqs/what-is-claude-opus-5-6/)
