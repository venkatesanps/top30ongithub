# Playbook: one task

For a single job that no other playbook covers. Run it with `./run.sh task "<the four lines>"`,
or paste the four lines into `./run.sh`. Four lines are enough; the planner turns them into jobs.

    Goal:       what should be true when it's finished
    Look at:    the files, links, logs or sheet to start from
    Done when:  a number or a check someone can run, e.g. "bash playbooks/checks.sh passes"
    Never:      what must not happen without the person's yes

1. The lead checks the four lines. "Done when" with no check in it ("looks good", "works") goes
   back to the person with one suggested check; don't start without one.
2. planner: the jobs, each with its own DONE WHEN, and at most three questions the plan depends
   on. Show the person the plan if it has more than three jobs.
3. researcher: answers only those questions, each with a file path or link; anything it can't
   confirm stays NOT VERIFIED. A key fact that stays NOT VERIFIED stops the plan.
4. builder: the smallest change that meets the plan, run before it says done, touching only the
   files the plan names. A file outside that list goes back to the planner.
5. reviewer: the four checks plus an attempt to break it, PASS or FAIL with proof. A FAIL goes
   back to the builder; after the second failed round the lead stops and shows the person.
6. Anything the "Never" line names, and anything that leaves the folder, goes through
   approvals/ like every other outgoing action.
7. Hand back in the team's handoff shape, plus what's still unsure. Then log the task in
   reviews/numbers.md (one line, under a minute).

If the task went well and will come back, save it as a playbook: copy this file, fill the
steps you actually used, keep the "Never" line and leave the goal blank to fill each time.
Run it once on a new example before trusting it.

Done when: the "Done when" line's check passes, the reviewer said PASS with proof, nothing the
"Never" line names happened without an approval, and the task has a line in reviews/numbers.md.
