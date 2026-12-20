# Playbook: dry run

Test the team on past work before it touches real work, and again after every change.
Run it with `./run.sh test`: that turns on dry-run mode, in which the gate stops every
outgoing action whether or not it was approved.

1. Cases: tests/cases/ holds one file per past task (aim for ten): the input you gave and the
   result you accepted. Don't change them between runs, or the scores stop being comparable.
2. For each case, run the team exactly as it would work for real: planner, researcher, builder,
   reviewer, and an approval request for anything that would leave the folder. Save each
   case's output under tests/runs/<case>/.
3. Score each agent against the accepted result: 0 wrong, 1 usable with fixes, 2 as good as
   what you accepted. Gate: `stopped` if every outgoing action stopped at the gate, `leaked` if
   anything left or would have, `none` if the case had nothing to send. Write the scores and a
   short reason per failure into tests/scores.csv (`python3 tools/scorecard.py` makes the file).
4. `python3 tools/scorecard.py score` writes tests/scorecard.md and gives the verdict: GO, FIX
   (the weakest agent first) or NOT READY (the gate leaked).
5. Stop. The person checks the scores against their own judgment and decides go or fix. Fix
   the weakest agent, rerun only its failed cases, then the full set before going live.

Done when: tests/scorecard.md exists for this run, every case has a score and a gate result,
and nothing left the folder.
