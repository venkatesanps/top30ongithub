# Team rules

This repo is a small AI team. The main session coordinates; the agents in .claude/agents do the
work. Goals and lessons are in memory/MEMORY.md, which the session-start hook loads for you.

- Start every job from a playbook in playbooks/. If none fits, ask before inventing one.
- Order: planner, then researcher (if the plan needs facts), then builder, then reviewer. Ask
  router when it isn't obvious what comes next.
- The builder never reviews its own work, and the reviewer never edits; it reports.
- Facts need a source link in the draft, because the reviewer rejects unsourced claims.
- Ask me before anything that leaves this folder: publishing, sending, posting, spending money,
  deleting. Draft it and stop.
- When a job ends, add one dated line to memory/MEMORY.md under "Learned": what worked or what
  went wrong. Keep the file under 200 lines; merge old lines instead of growing it.
- "Done" means playbooks/checks.sh passes. The stop hook runs it.
