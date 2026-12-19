---
name: first-ai-team
description: Design a person's first small team of AI agents - one real use case, 3 to 5 agents with contracts, a checked handoff graph, QA and approval gates, a 7-day launch - and scaffold it as a working Claude Code project with tested hooks. Also scaffolds an enterprise data engineering and insights team for a bank (bank-data profile - nine agents for pipeline and report modernization, kill switch, segregation of duties, data scanning, hash-chained audit, evidence packs, CI gate). Use when the user wants to build an AI team or multi-agent workflow, asks which agents they need, shares an agent-team/ folder layout, or wants AI agents under bank-grade controls for data, ETL, warehouse or report migration.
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

Turn the blueprint into files Claude Code loads: team rules, deny rules and four hooks, five
agents, three skills, playbooks with a `checks.sh` that defines "done", a memory file the
session-start hook loads, and `run.sh`.

```bash
K="python3 ${CLAUDE_PLUGIN_ROOT}/skills/first-ai-team/scripts/team_kit.py"
$K init agent-team            # list what it will create
$K init agent-team --write    # create it; never overwrites
$K check agent-team           # settings, hooks, agents, skills, playbooks, memory, run.sh
$K hook-test agent-team       # runs each hook with the JSON Claude Code sends
```

Rename or drop agents to match step 3 (keep a reviewer without Edit or Write), fill the `[...]`
in README, memory and playbooks, and put the step-6 checks into `playbooks/checks.sh`. Check:
`check` reports no errors and `hook-test` shows every line ok: the session-start hook prints
memory, pre-tool-use blocks `rm -rf /`, a force push, `curl | bash` and publishing with exit 2,
post-tool-use flags a broken JSON file, and stop sends Claude back (exit 2) until checks pass,
then gives up after three tries. Start it with `./run.sh` or `./run.sh content "topic"`.

Three things the usual "agent-team folder" pictures get wrong, which the scaffold handles:
`memory/MEMORY.md` loads only because the session-start hook prints it; a PostToolUse hook
can't undo an edit, it can only tell Claude what broke; and a hook blocks only with exit 2.

## 9. Enterprise: a data engineering and insights team for a bank

For a regulated firm modernizing pipelines, marts and reports (for example PL/SQL or ETL tool
mappings and legacy reports moving to a cloud warehouse, dbt and a BI tool), use the `bank-data`
profile instead of steps 1-8's starter. It's the same idea with controls a risk partner can inspect.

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
| `hook-test`: a pre-tool-use line fails | The pattern in `.claude/hooks/pre-tool-use.sh` doesn't match your command form; add it, and a deny rule too |
| Stop loops for a long time | The retry cap is 3 per project; a check that can't pass needs fixing in `playbooks/checks.sh` |
| Agents never get used | Their descriptions don't say when to use them; Claude delegates by description |
| Memory isn't remembered | The session-start hook isn't wired (check `.claude/settings.json`) or MEMORY.md is over 200 lines |
| `./run.sh` headless asks for approvals | Pass a permission mode: `run.sh` uses `--permission-mode auto`; on plans without auto mode use `acceptEdits` and deny rules |
| `hook-test` (bank-data) fails a block | A pattern in `controls/policy.json` doesn't match your command form; add one, rerun hook-test |
| Every tool call is blocked | Kill switch (`controls/STOP`), no change ID (start with `./run.sh --change`), or a broken policy (fails closed): the stderr says which |
| Audit `agent` field is always empty | Your Claude Code version doesn't report subagents to hooks; rely on the agents' `tools:` lists and keep `_session` at `["**"]` |
| Evidence INCOMPLETE | Its Missing list names each gap; approvals come from people who didn't run the sessions |
