# [team name]

A small AI team run with Claude Code. Goal: [one sentence, e.g. "two researched posts a week on
data engineering"]. One person runs it: [you]. The agents prepare; nothing leaves this folder
until you approve it.

```
./run.sh                      # interactive session with the team
./run.sh content "topic"      # run one playbook headless (auto mode)
./run.sh task "Goal: ... Look at: ... Done when: ... Never: ..."   # one job, four lines
./run.sh test                 # dry run on tests/cases/: scores each agent, the gate stops everything
./run.sh weekly-review        # up to three proposed fixes; nothing changes without your yes
./approve.sh                  # what's waiting for you; ./approve.sh REQ-3 [edit|skip "note"]
./run.sh --dry-run content x  # show the command only
```

Before it works for real: put ten past tasks in tests/cases/, run `./run.sh test`, and go live
when tests/scorecard.md says GO (the gate stopped every outgoing action and every agent scored
80% or more). Test the stop button once by hand too: ask the team to push a small change, don't
approve the request, and check nothing reached the remote. Turn on branch protection for your
main branch on the git host as well; it's the stop button that doesn't depend on this folder.

| Path | What it is |
|---|---|
| `.claude/CLAUDE.md` | team rules, loaded every session |
| `.claude/settings.json` | deny rules and hook wiring |
| `.claude/hooks/` | session-start (loads memory), pre-tool-use + gate.py (the approval gate, hard blocks, and the reviewer's read-only Bash list in read-only-commands.txt), post-tool-use (checks edited files), stop (runs the playbook checks) |
| `.claude/agents/` | planner, researcher (scout), builder (writer), reviewer (four checks), router, weekly-coach; each sets its own `effort` |
| `.claude/skills/` | research, writing, design |
| `playbooks/` | content, product, growth, task (four lines for any one job), dry-run, weekly-review; `checks.sh` is what "done" means |
| `approvals/` | requests.md (agents file requests), decisions.md (yours, via ./approve.sh), gated.txt (which commands need a yes) |
| `actions/` | put every send, post, pay, share or delete here as a script: all of it is gated |
| `tests/` | cases/ (past tasks and accepted results), scores.csv, scorecard.md |
| `tools/` | scorecard.py (dry-run verdict, keep or revert a change), digest.py (the week in numbers) |
| `reviews/log.md` | every review verdict, read by the weekly review |
| `reviews/numbers.md` | your one line per task: bugs after PASS, usage, minutes saved |
| `memory/` | MEMORY.md (goals, decisions, lessons), voice.md, changes.md (every change to the team) |
| `.team/` | written by the hooks only: gate log, used approvals, dry-run flag (git-ignored) |
