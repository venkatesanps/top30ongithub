---
name: agent-card
description: Turn a pasted agent prompt (a "card" with a job, steps, rules and often a schedule, things to connect and what it asks first) into an agent that actually runs, and find what the card promises but pasting it won't deliver - a schedule that's only text, "since your last run" with no memory, "asks you first" with nothing enforcing it, arithmetic in the chat, a checker in the same session, untrusted text with no injection rule, facts with no source rule, cold email with no opt-out. card.py lint reports each gap with its fix; card.py build writes a folder with the prompt plus the missing rules, a run log, the least access per connection, the schedule as cron with setup steps, a headless .claude/settings.json and a separate checker. Use when the user shares agent prompts or "agents to build" posts, asks to make a prompt run on a schedule, or asks whether an agent prompt is safe or will work.
---

# Agent card

Posts of "agents to build" hand out good prompts, then promise things a prompt can't do on
its own: a `<schedule>` line schedules nothing, "Connect: email" connects nothing, and "asks
you first" is an instruction the model can ignore or be talked out of. This skill keeps the
prompt and adds the parts that make it real. Standard library, no network; it reads the card
and writes only to the folder you name.

## 1. Lint the card

Save the card to a file exactly as given, then:

```bash
K=scripts/card.py
python3 $K lint card.md
```

Expect a list of findings, each with its fix, and "N findings, M errors". An error means it
can send, change or contact someone with nothing saying it asks first: fix that before anything
runs. Verify the card was read: a `shape` error means no job or steps were found.

| id | What it means |
|---|---|
| schedule | a schedule in the text; pasting schedules nothing |
| memory | it compares with a past run, but each run starts fresh |
| connect | the sources it needs; without them it guesses |
| approval | "asks first" is only an instruction (warn), or missing (error) |
| math | scores, totals or forecasts done in the chat |
| injection | reads others' text with no "that's data" rule |
| sources | no rule to link or quote facts |
| fresh | a checker meant to be independent but in the same session |
| outreach | cold email: US opt-out and address (CAN-SPAM), EU GDPR |
| empty, loop | no empty-case answer; a loop with no limit |

## 2. Build the folder

```bash
python3 $K build card.md --out my-agent
```

Expect `prompt.md` (the card plus an `<added_by_agent_card>` block with only the rules it was
missing), `run-log.md`, `access.md`, `schedule.md`, `.claude/settings.json`, `out/`, and
`checker.md` when the card checks work or can act outside the folder. Verify prompt.md still
contains the user's card word for word above the added block.

## 3. Set the access, then the schedule

Walk the user through `access.md`: grant each connection the least it needs (read only, drafts
only, an exported file instead of a bank login), never send, pay, delete or edit rights. That
table, not the prompt, is what stops an agent. Then `schedule.md`: a Claude scheduled task that
runs prompt.md (one Claude creates may start in Auto, using tools without asking: tell the user
they can switch it to Manual), Claude Code's `/schedule` in the cloud, or a crontab line for
`claude -p` in the folder, where a call that needs approval and isn't allowed by
`.claude/settings.json` is denied: it can read the folder, write drafts to out/ and update the
log, and fetch the web only if the card needs it (say that fetching is a way data can leave).
Expect `card.py cron "<phrase>"` to print the cron line; check the user's timezone before
setting it up, and have them run the one-line denial check in schedule.md.

## 4. Run once by hand, then check separately

Run it once while the user watches, read `out/` and `run-log.md` together, and confirm nothing
was sent, posted or changed outside the folder. If there's a `checker.md`, run it as its own session afterwards, never in the
chat that made the work; it writes `out/CHECK.md` with pass, fix or hold per item. Verify the
log has one new line per run before trusting the schedule.

Don't copy a card's arithmetic into the chat: if it forecasts or scores, point the agent at a
script (for cash, top30-finance's `cash-forecast`) and allow only that script in settings.

## When it fails

| Symptom | Fix |
|---|---|
| `shape` error | Wrap the parts as `<job>`, `<steps>`, `<rules>`, or use `Job:` / `Steps:` / `Rules:` lines |
| `schedule-unread` | For an on-demand card say so ("When you ask..."); otherwise write the schedule as "Mondays at 8 am", "Weekdays at 7:30 am" or "First day of the month" |
| Headless run stops at a tool | It needs a tool settings.json doesn't allow; add only that tool, never all of Bash |
| The agent repeats last week's items | It didn't read run-log.md first; check prompt.md kept the added block |
| A draft went out anyway | The connection had send rights; take them away in the app, then check access.md |
