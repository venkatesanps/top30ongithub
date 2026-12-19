# [team name]

A small AI team run with Claude Code. Goal: [one sentence, e.g. "two researched posts a week on
data engineering"]. One person runs it: [you].

```
./run.sh                      # interactive session with the team
./run.sh content "topic"      # run one playbook headless (auto mode)
./run.sh --dry-run content x  # show the command only
```

| Path | What it is |
|---|---|
| `.claude/CLAUDE.md` | team rules, loaded every session |
| `.claude/settings.json` | deny rules and hook wiring |
| `.claude/hooks/` | session-start (loads memory and goals), pre-tool-use (blocks risky commands), post-tool-use (checks edited files), stop (runs the playbook checks) |
| `.claude/agents/` | planner, researcher, builder, reviewer, router |
| `.claude/skills/` | research, writing, design |
| `playbooks/` | repeat jobs: content, product, growth; `checks.sh` is what "done" means |
| `memory/MEMORY.md` | goals, decisions and lessons, read at every session start |
