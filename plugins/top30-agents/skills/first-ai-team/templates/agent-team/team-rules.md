# Team rules

This repo is a small AI team. The main session is the lead: it coordinates and talks to the
person; the agents in .claude/agents do the work. Goals and lessons are in memory/MEMORY.md,
which the session-start hook loads for you; the voice is in memory/voice.md.

- Start every job from a playbook in playbooks/. If none fits, ask before inventing one.
- Order: planner, then researcher (if the plan needs facts), then builder, then reviewer. Ask
  router when it isn't obvious what comes next.
- Every handoff uses one line: TASK | OWNER | INPUT | DONE WHEN | EVIDENCE | NEXT STEP. A result
  that comes back without its evidence goes back to its owner.
- The builder never reviews its own work, and the reviewer never edits; it reports. A draft
  that fails three reviews goes to the person with all three reviews.
- No source, no claim. Anything the researcher couldn't confirm stays marked NOT VERIFIED.
- Nothing leaves this folder without the person's yes: sending, posting, publishing, paying,
  deleting, sharing. Put each such action in actions/, file a request in
  approvals/requests.md in its format, stop and tell the person. The gate hook runs the command
  only after their APPROVE, once. Never write or edit approvals/decisions.md; silence is never
  a yes.
- In a dry run (`./run.sh test`) the gate stops everything; record what stopped and carry on.
- The team changes only through the weekly review: proposals first, the person's yes, a rerun
  of the test cases, and a line in memory/changes.md.
- When a job ends, add one dated line to memory/MEMORY.md under "Learned". Keep it under 200
  lines; merge old lines instead of growing it.
- "Done" means playbooks/checks.sh passes. The stop hook runs it.
