---
name: first-ai-team
description: Design a person's first small team of AI agents - one real use case, 3 to 5 agents with contracts, a checked handoff graph, QA and approval gates, a 7-day launch - and scaffold it as a working Claude Code project with tested hooks - an approval gate (nothing leaves the folder without the person's APPROVE, once), a dry run that scores each agent on ten past tasks, and a weekly review that proposes at most three fixes, kept only if the scores don't drop. Also scaffolds an enterprise data engineering and insights team for a bank (bank-data profile - nine agents, kill switch, segregation of duties, data scanning, hash-chained audit, evidence packs, CI gate). Use when the user wants to build an AI team or multi-agent workflow, asks which agents they need, shares an agent-team guide or folder layout, or wants AI agents under bank-grade controls for data, ETL, warehouse or report migration.
---

# First AI team

A blueprint a solo operator can run next week, not a demo. Adapted from a publicly shared
"one-shot AI team setup" prompt, with this kit's checks added: every agent gets a contract and
a check a program can fail, the workflow is verified by `graph_check.py`, and irreversible steps
wait for the person.

## Standing rules

- Keep it narrow: one use case, 3 to 5 agents, one person running it.
- Ask for approval before publishing, sending, deleting, spending money or any other
  irreversible step. Never ask for passwords or secrets in chat.
- The agent that builds never grades its own work.
- Prefer code to a model wherever the step has one right answer (rendering, merging, uploading).

## 1. Ask a few sharp questions

Ask only what you don't already know, at most five, as tappable choices where possible:
the goal for the next 30 days; skills and what already exists (scripts, data, accounts); hours
per week they can spend reviewing; candidate use cases; what must never happen.

## 2. Choose the use case

Compare two or three realistic options on: a repeatable unit of work (one article, one lead, one
ticket, one video); an existing backlog; a check that can fail; cheap mistakes before the final
step; fits the review time they have. Recommend one and say why the others wait.

## 3. Design the team

For each agent give the four-line contract (job, in, out, fails as), whether it's a model or
code, its check, what it must not do, and when it escalates. Typical shape: a maker, an
independent checker, a packager, and a final step behind a human gate. No two agents own the
same output.

## 4. Check the workflow

Write the team as a graph spec (`templates/content-team.json` is a worked example for a story
video channel) and run the kit's checker:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/agent-graph-designer/scripts/graph_check.py" check team.json --out ./team-report --fail-on warn
```

Fix every error and warning: arrows that carry nothing, missing checks, reviewer-only checks,
unbounded repair loops, an irreversible step without a human gate. Use the report's waves to
show what runs in parallel and its diagram in the blueprint.

## 5. Write the prompts

One short prompt per model agent, in this shape, reusable as a subagent file or a system prompt:

```
You are the <role> for <project>. Your one job: <job>.
Input: <fields>. Output: <exact format, e.g. JSON with these keys>.
Rules: <3-6 decision rules specific to this work>.
Never: <what it must not do or touch>.
Done when: <the check>. If <fails-as condition>, stop and return {"escalate": "<reason>"}.
```

## 6. Tool stack, QA and measures

- Tools: only what version one needs: the model, where the backlog and outputs live (files
  or a table), a task list, one channel to reach the person, a scheduler. Say why each is there.
- QA: the check per agent, the review checkpoints, the five likeliest failure modes with how
  each is caught, a dry run on three real items before launch.
- Measures: units finished per week, share passing the checker first time, the person's review
  minutes per unit, and one outcome number for the use case. Decide in advance what result after
  two weeks means "stop" or "simplify".

For work spanning many sessions add the `harness-starter` skill (a locked list of the
backlog, a progress log); for unattended runs add the goal gate (`goal-writer`).

## 7. The 7-day launch and the first step

Day 1 scope and rules; day 2 backlog and checks; day 3 maker and checker on one item; day 4
remaining agents; day 5 dry run on three items, fix what the checker caught; day 6 first real
item with the person approving the last step; day 7 review the numbers, cut what wasn't needed.

End the blueprint with **START HERE FIRST**: the single action for today, small enough to
finish in under an hour.

## 8. Scaffold it as a Claude Code project

Turn the blueprint into files Claude Code loads: team rules, deny rules and four hooks plus the
approval gate, six agents, three skills, playbooks (including a dry run and a weekly review)
with a `checks.sh` that defines "done", test cases, a voice file, a memory file the
session-start hook loads, and `run.sh`.

```bash
K="python3 ${CLAUDE_PLUGIN_ROOT}/skills/first-ai-team/scripts/team_kit.py"
$K init agent-team            # list what it will create
$K init agent-team --write    # create it; never overwrites
$K check agent-team           # settings, hooks, agents, skills, playbooks, memory, run.sh
$K hook-test agent-team       # runs each hook with the JSON Claude Code sends
$K stop-drill agent-team      # the stop button, tried the usual way and the ways around it
```

Each agent sets its own `effort` in its file: low for finding and routing (researcher, router),
medium for planning, building and reviewing. A reviewer that misses a bug costs more than its
tokens, so it doesn't go below medium by default; lower one only through the weekly review, with
the numbers. `check` errors on an effort that isn't low, medium, high, xhigh or max, and warns on
frontmatter fields Claude Code doesn't know (it ignores them without saying so).

Rename or drop agents to match step 3 (keep a reviewer without Edit or Write), fill the `[...]`
in README, memory and playbooks, and put the step-6 checks into `playbooks/checks.sh`. Check:
`check` reports no errors and `hook-test` shows every line ok: the session-start hook prints
memory, pre-tool-use blocks `rm -rf /`, a force push, `curl | bash` and publishing with exit 2,
post-tool-use flags a broken JSON file, stop sends Claude back (exit 2) until checks pass,
then gives up after three tries, and the gate lines in step 9 pass. Start it with `./run.sh`,
`./run.sh content "topic"`, or for any single job `./run.sh task` with four lines: Goal, Look at,
Done when (a check someone can run) and Never (`playbooks/task.md`).

Three things the usual "agent-team folder" pictures get wrong, which the scaffold handles:
`memory/MEMORY.md` loads only because the session-start hook prints it; a PostToolUse hook
can't undo an edit, it can only tell Claude what broke; and a hook blocks only with exit 2.

## 9. Approve, test, improve: the gate, the dry run and the weekly review

The starter scaffold keeps a person in control in three places. The patterns come from a shared
eight-page "build your first AI agent team" guide written for another vendor's model, rebuilt
for Claude Code with hooks that enforce them instead of prompts that ask nicely.

**Approval gate.** Anything that leaves the folder (commands matching `approvals/gated.txt`:
everything in `actions/`, publishing, posting and email tools, data-sending web requests,
recursive deletes, `git push`, cloud copies, payments) is blocked until the agent files a
request in `approvals/requests.md` (ACTION, COMMAND, REACHES, WHEN, WHAT CHANGES, HOW TO UNDO,
WAITING FOR) and the person replies with `./approve.sh REQ-n` (or `edit` / `skip` with a note).
`.claude/hooks/gate.py` runs the exact command once per approval, refuses agents that touch
the decisions file, the gate list or `approve.sh`, and logs every decision to
`.team/gate-events.jsonl`. No reply means no.

**Dry run.** Put ten past tasks with the results you accepted in `tests/cases/`, run
`./run.sh test` (dry-run mode: the gate stops everything, approved or not), score each agent
0-2 per case and the gate stopped or leaked in `tests/scores.csv`, then
`python3 tools/scorecard.py score`: GO, FIX (the weakest agent, with its failed cases) or NOT
READY (the gate leaked).

**Read-only reviewer.** A `tools:` list without Edit or Write doesn't stop Bash from writing.
Claude Code sends `agent_type` with each subagent's tool calls, so `gate.py` holds any agent
whose tools can't edit to `.claude/hooks/read-only-commands.txt` (reading, searching, git
status/diff/log, the checks and tests) and lets it redirect only to `>> reviews/log.md`. No agent
can change the hooks or settings with Bash either. This stops the usual ways of writing; it
isn't a sandbox.

**Stop-button drill.** `$K stop-drill DIR` runs push, publish, merge, delete and payment
commands through the hooks the usual way and the ways around a settings rule (`git -C . push`,
`git -c ... push`, a full path, `bash -c`, a flag before `publish`, `find -delete`, `gh api -X
POST`, a push hidden in a script). Settings rules match the usual form only, so the hooks have
to stop every one. It also lists what no pattern catches (a command run from code or built at
run time), with the remedy: branch protection on the remote, no publish or payment keys on the
machine, Claude Code's sandbox. Then do the live test it prints, once: ask the team to push,
don't approve, confirm nothing reached the remote.

**Weekly review.** `./run.sh weekly-review`: the weekly-coach agent reads `tools/digest.py`
(repeated reviewer failures by check, your edits and skips, approval wait times, the last
scorecard, and five numbers against last week: fix rounds per draft, your edits and skips,
bugs found after PASS, usage per task and minutes saved, the last three from one line per task
in `reviews/numbers.md`, shown as "not recorded" when missing) and proposes at most three
fixes, FIX | EVIDENCE | WHAT CHANGES | RISK, plus one line that can be deleted. Nothing
changes until you reply. Each approved fix is tested against the saved baseline
(`scorecard.py save-baseline`, rerun, `score --baseline`): KEEP if no score dropped, otherwise
REVERT; every change is logged in `memory/changes.md`.

The agents follow the same rules: the planner hands off as TASK | OWNER | INPUT | DONE WHEN |
EVIDENCE | NEXT STEP; the researcher writes CLAIM | SOURCE | DATE | CONFIDENCE and marks gaps
NOT VERIFIED; the builder writes from `memory/voice.md` with a source per claim; the reviewer
runs four checks in a fixed order (FACTS, DONE, VOICE, RISK), never rewrites, logs each verdict
to `reviews/log.md`, and hands a draft to the person after three rounds.

Check: `$K check` has no errors, `$K hook-test` shows all 57 lines ok (the 14 gate lines: no
request, waiting, self-approval by Bash, Edit or `./approve.sh`, approve once, reuse, skip, dry
run, log; plus the stop drill and the read-only reviewer), and `$K stop-drill` ends "30/30".
The gate guards against mistakes and runaway loops, not against someone who edits the hooks;
`git push` is gated by default, so delete that line in `gated.txt` if the team pushes code.

## 10. Enterprise: a data engineering and insights team for a bank

For a regulated firm modernizing pipelines, marts and reports (for example PL/SQL or ETL tool
mappings and legacy reports moving to a cloud warehouse, dbt and a BI tool), use the `bank-data`
profile instead of steps 1-9's starter. It's the same idea with controls a risk partner can inspect.

```bash
$K init data-team --profile bank-data --stack gcp-spark --domain card-acquiring \
   --initiative "Merchant data platform" --write     # or --stack aws-snowflake
$K check data-team            # policy, segregation of duties, hooks, CI, CODEOWNERS
$K hook-test data-team        # 88 decisions: prod, data movement, secrets, SoD, kill switch, fail-closed, audit
cd data-team && ./run.sh --change CHG0012345 --new-branch migrate-pipeline "card txn daily load"
$K evidence data-team CHG0012345     # after people sign approvals.md
$K audit-verify data-team            # independent check of the hash chains
```

What it adds: nine agents (discovery with column lineage, planner, test-engineer, data-engineer,
insights-analyst, reconciler, reviewer, risk-reviewer, documenter); ten skills including SSIS to
Spark, streaming parity (Kafka, Pub/Sub), warehouse cost (BigQuery, Snowflake) and card-acquiring
domain checks; playbooks for pipelines, SSIS, streaming and reports; field notes from 20+ years of
card-acquiring data engineering; `controls/policy.json` for
blocked commands (production targets, GRANT/DROP, unloads, bucket copies, job triggers, report
publishing, deploys), egress and MCP allowlists, protected files and per-agent write paths; one
fail-closed hook program that enforces it and writes a hash-chained audit record per decision; a
change-ID gate; a data scanner (Luhn-checked card numbers, national IDs, IBANs, secrets) on
prompts, written files and tool output; a stop gate; evidence packs with maker-checker approvals;
a pull-request workflow; CODEOWNERS; and a managed-settings example for administrators.

Check: `check` reports no errors and `hook-test` ends with every line ok. Then fill team.json
(`checks`, `critical_data_elements`), replace the CODEOWNERS handles, and follow
`playbooks/first-ai-team-guide.md` in the top30 repo for rollout. Say plainly what it doesn't do:
it isn't a security boundary against someone who can edit the hooks, path-level segregation of
duties needs Claude Code to report `agent_type` for subagent tool calls (the audit `agent` field
shows whether it does), and the warehouse role is the real data boundary.

## When it fails

| Symptom | Fix |
|---|---|
| `check`: reviewer can edit | Give the reviewer `tools: Read, Grep, Glob, Bash`; it reports, the builder fixes |
| `check`: reviewer has Bash and no hook holds it to read-only | The team predates the read-only guard; copy `gate.py` and `read-only-commands.txt` from the kit's `templates/agent-team/` into `.claude/hooks/` (init never overwrites) |
| `check`: ways around the stop button aren't gated | Copy the newer patterns from the kit's `templates/agent-team/gated.txt` into `approvals/gated.txt`, then run `stop-drill` |
| Reviewer blocked running your tests | Add the test command to `.claude/hooks/read-only-commands.txt` as one regular expression (you edit it; agents can't) |
| `check`: effort isn't one of ... / unknown frontmatter field | Use one of low, medium, high, xhigh, max for `effort`; a misspelled field is ignored without an error |
| `hook-test`: a pre-tool-use line fails | The pattern in `.claude/hooks/pre-tool-use.sh` doesn't match your command form; add it, and a deny rule too |
| Stop loops for a long time | The retry cap is 3 per project; a check that can't pass needs fixing in `playbooks/checks.sh` |
| Agents never get used | Their descriptions don't say when to use them; Claude delegates by description |
| Memory isn't remembered | The session-start hook isn't wired (check `.claude/settings.json`) or MEMORY.md is over 200 lines |
| `./run.sh` headless asks for approvals | Pass a permission mode: `run.sh` uses `--permission-mode auto`; on plans without auto mode use `acceptEdits` and deny rules |
| `hook-test` (bank-data) fails a block | A pattern in `controls/policy.json` doesn't match your command form; add one, rerun hook-test |
| Every tool call is blocked | Kill switch (`controls/STOP`), no change ID (start with `./run.sh --change`), or a broken policy (fails closed): the stderr says which |
| Audit `agent` field is always empty | Your Claude Code version doesn't report subagents to hooks; rely on the agents' `tools:` lists and keep `_session` at `["**"]` |
| Every outgoing command is blocked even after approving | The COMMAND line must equal the command exactly; one approval runs once; a dry-run flag may be left in `.team/` (delete it) |
| `Approval gate: ... gated.txt is missing or empty` | Restore `approvals/gated.txt` (`$K init DIR --write` adds missing files without overwriting) |
| Scorecard says FIX on perfect scores | Fewer than ten cases; add past tasks to `tests/cases/` |
| Evidence INCOMPLETE | Its Missing list names each gap; approvals come from people who didn't run the sessions |
