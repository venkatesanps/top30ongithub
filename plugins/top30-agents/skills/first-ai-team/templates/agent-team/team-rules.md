# Team rules

This repo is a small AI team. The main session is the lead: it coordinates and talks to the
person; the agents in .claude/agents do the work. Goals and lessons are in memory/MEMORY.md,
which the session-start hook loads for you; the voice is in memory/voice.md.

- Start every job from a playbook in playbooks/. If none fits, use playbooks/task.md: Goal,
  Look at, Done when (with a check in it), Never.
- Order: planner, then researcher (if the plan needs facts), then builder, then reviewer. Ask
  router when it isn't obvious what comes next.
- Every handoff uses one line: TASK | OWNER | INPUT | DONE WHEN | EVIDENCE | NEXT STEP. A result
  that comes back without its evidence goes back to its owner.
- The builder never reviews its own work, and the reviewer never edits; it reports. The gate
  hook holds the reviewer's Bash to reading, the checks and tests, and its review log line. A draft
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
- Each agent's effort is set in its file (low for finding and routing, medium for planning,
  building and reviewing). Don't raise one for a whole team because one task was hard: a step
  that fails twice goes to the person, and a lasting change goes through the weekly review.
- When a job ends, ask the person for its line in reviews/numbers.md, and add one dated line to
  memory/MEMORY.md under "Learned". Keep it under 200
  lines; merge old lines instead of growing it.
- "Done" means playbooks/checks.sh passes. The stop hook runs it.
