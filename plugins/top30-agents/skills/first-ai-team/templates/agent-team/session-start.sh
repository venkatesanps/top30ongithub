#!/bin/bash
# SessionStart: whatever this prints becomes context for Claude. Loads goals and lessons, so the
# team doesn't start from zero each time. Runs at startup, resume, /clear and after compaction.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
echo "Today is $(date +%Y-%m-%d)."
if [ -f memory/MEMORY.md ]; then
  echo "Team memory (memory/MEMORY.md), first 200 lines:"
  head -n 200 memory/MEMORY.md
else
  echo "No memory/MEMORY.md yet; create it with sections Goals, Decisions, Learned."
fi
if ls playbooks/*.md >/dev/null 2>&1; then
  echo "Playbooks: $(cd playbooks && ls *.md | sed 's/\.md$//' | tr '\n' ' ')"
fi
exit 0
