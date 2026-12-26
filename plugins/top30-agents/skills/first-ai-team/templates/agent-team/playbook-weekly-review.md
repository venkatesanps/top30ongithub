# Playbook: weekly review

Once a week, the team gets better only with the person's yes. Run it with
`./run.sh weekly-review`.

1. weekly-coach reads the digest (`python3 tools/digest.py`), including the five numbers against
   last week, and writes proposals/<YYYY-MM-DD>.md: at most three fixes, each FIX | EVIDENCE |
   WHAT CHANGES | RISK, biggest first, plus one line that can be deleted. Fewer than ten reviews
   in the week: it proposes nothing.
2. Stop and wait. Nothing in .claude/, playbooks/ or memory/voice.md changes until the person
   replies, e.g. "apply 1 and 3", "delete" or "skip". An effort change is a fix like any other:
   one agent, one level, tested against the baseline.
3. For each approved fix, one at a time: save the current scorecard as the one to beat
   (`python3 tools/scorecard.py save-baseline`), make the change, rerun the test cases with
   `./run.sh test`, then `python3 tools/scorecard.py score --baseline tests/scorecard-baseline.json`.
   KEEP: leave it in. REVERT: undo the change.
4. Log every applied fix in memory/changes.md with the date, the fix, the scores before and
   after, and kept or reverted. Skipped fixes are logged in the proposal file, not applied.

Done when: the proposal file exists, every fix the person approved was tested against the
baseline and logged in memory/changes.md, and nothing was changed without a yes.
