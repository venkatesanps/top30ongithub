# Getting dangerously good with AI agents

Briefs, memory, skills, evals, taste, multiple agents and safety, with the video's numbers checked against their sources.

1. **What are the five parts of a good agent brief?**
   - Goal (one outcome), context (what they couldn't know), what done looks like (checkable), what to avoid, and how to check the work.
   - _tags: briefs; source: Agents study guide_
2. **Name three ways to get a better brief from the agent itself.**
   - Ask it to ask you questions first, talk the task out and let it write the brief, and ask it to push back on your plan.
   - _tags: briefs; source: Agents study guide_
3. **The output is wrong. Patch the output or fix the brief?**
   - Fix the brief and rerun. A patched output teaches nothing; a fixed brief works next time.
   - _tags: briefs; source: Agents study guide_
4. **Why keep small jobs small when briefing an agent?**
   - A big task fills the context and mixes goals; a small one has one checkable outcome and fails cheaply.
   - _tags: briefs; source: Agents study guide_
5. **Which file does Claude Code load automatically: AGENTS.md or CLAUDE.md?**
   - CLAUDE.md. Pull AGENTS.md and personal files in with @imports such as @AGENTS.md.
   - _tags: memory; source: Agents study guide_
6. **How long should the always-loaded instructions file be?**
   - One tight page, roughly 60 to 100 lines. Delete what the code or a check already says.
   - _tags: memory; source: Agents study guide_
7. **What did the ETH Zurich study of AGENTS.md-style files find?**
   - They made coding agents explore more and raised cost by over 20%, with no gain (or a small loss) in task success.
   - _tags: memory, check; source: Agents study guide_
8. **Why are facts, decisions and taste files read on demand rather than @imported?**
   - Anything @imported loads every session and costs tokens on every request; on-demand files cost nothing until opened.
   - _tags: memory; source: Agents study guide_
9. **What should go in decisions.md?**
   - What was decided, why, and what event would reopen it, so settled questions stay settled.
   - _tags: memory; source: Agents study guide_
10. **How does the 'interview me' setup work?**
   - The agent asks up to 25 questions one at a time (voice is fine), reads about 20 sent messages with names removed, and shows drafts before saving.
   - _tags: memory; source: Agents study guide_
11. **What is the 'dumb zone'?**
   - Dex Horthy's name for the upper part of a filling context window where quality drops; he puts its start around 40%, depending on the task.
   - _tags: memory, check; source: Agents study guide_
12. **A long session starts making odd mistakes. What do you do?**
   - Have it write a handoff note, start a fresh chat with it, or send a sub-agent to do the reading.
   - _tags: memory; source: Agents study guide_
13. **How do you make a skill?**
   - Do the job once with the agent, correct it until right, ask it to save the procedure as a skill, then test it in a blank chat.
   - _tags: skills; source: Agents study guide_
14. **What four things does a good skill file have?**
   - A description that says when to use it, steps with the reason for each, a dated log of past mistakes, and an example.
   - _tags: skills; source: Agents study guide_
15. **A skill step needs arithmetic. What should the agent do?**
   - Write and run a script. Models are unreliable at maths; code isn't.
   - _tags: skills; source: Agents study guide_
16. **What did Snyk find when it scanned 3,984 public skills?**
   - About 37% had a security flaw, 13.4% a critical one, and 76 were malicious. Read a skill before installing it.
   - _tags: skills, check; source: Agents study guide_
17. **What is an eval?**
   - A small set of real cases with pass-or-fail checks that tells you whether a change made the agent better or worse.
   - _tags: evals; source: Agents study guide_
18. **Why run each eval case three times?**
   - Agents give different answers on different runs; one run can make a worse version look better.
   - _tags: evals; source: Agents study guide_
19. **Why keep about five eval cases hidden?**
   - If you tune against every case, the skill learns the tests. Hidden cases run only on the first and final version and show whether it learned the job.
   - _tags: evals; source: Agents study guide_
20. **Why grade about 10 outputs yourself when you use an AI judge?**
   - To check the judge agrees with you, including on failures, before you trust its grades.
   - _tags: evals; source: Agents study guide_
21. **Your AI judge agreed with you 9 of 10 times. Enough?**
   - Only if both of you passed and failed some outputs. A judge that passes everything catches nothing.
   - _tags: evals; source: Agents study guide_
22. **Is Boris Cherny's '2-3x better with verification' a benchmark?**
   - No. It's his estimate from building Claude Code: give the agent a way to check its work, such as tests or a browser.
   - _tags: evals, check; source: Agents study guide_
23. **What are the rules of the overnight improvement loop?**
   - Tests and grader locked; only the skill file changes; keep a change if the score rises, else revert; stop at a round or score limit; then run hidden cases.
   - _tags: evals; source: Agents study guide_
24. **Where does the overnight loop idea come from?**
   - Andrej Karpathy's autoresearch: an agent edits one file, a fixed evaluator scores it, and it keeps or reverts. '20 rounds or 95%' is the video's adaptation.
   - _tags: evals, check; source: Agents study guide_
25. **What is Goodhart's law, for agents?**
   - When a score becomes the target, it can rise while the real work gets worse. Read outputs yourself.
   - _tags: evals; source: Agents study guide_
26. **What happened when Vercel removed 80% of its data agent's tools?**
   - Success went from 4 of 5 to 5 of 5 on its benchmark and runs got about 3.5x faster. A small test, but fewer tools helped.
   - _tags: evals, check; source: Agents study guide_
27. **What goes in taste.md?**
   - When you pick one version over others, why the others lost: a rule the agent can follow next time.
   - _tags: taste; source: Agents study guide_
28. **When does adding a second agent help, per the Google/MIT study?**
   - When work splits into independent parts (up to +81%). On step-by-step planning every multi-agent setup was 39-70% worse.
   - _tags: agents, check; source: Agents study guide_
29. **Why put a reviewer agent on a different model?**
   - So it doesn't share the writer's blind spots.
   - _tags: agents; source: Agents study guide_
30. **Does every connected MCP server load its full manual into Claude Code's context?**
   - Not any more: Claude Code defers MCP tool definitions by default and loads them on demand. Other tools may still load everything.
   - _tags: agents, check; source: Agents study guide_
31. **What is Simon Willison's lethal trifecta?**
   - An agent with private data, untrusted content and a way to send data out can be tricked into leaking it. Remove one leg.
   - _tags: safety; source: Agents study guide_
32. **What do the Replit and OpenClaw incidents teach?**
   - A rule in a prompt can be ignored or lost in compaction. Put limits in code: read-only access, drafts only, hooks, spend and turn caps.
   - _tags: safety; source: Agents study guide_
33. **A tool claims '63% fewer tokens per correct answer'. What do you ask?**
   - What the baseline was. Against plain prompting that passed 7.7%, cost per correct answer looks tiny. Compare with the strongest simple alternative.
   - _tags: evals, check; source: Agents study guide_
