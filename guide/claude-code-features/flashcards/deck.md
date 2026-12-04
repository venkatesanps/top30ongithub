# 40 Claude Code features

Claude Code features in eight chapters, from CLAUDE.md to /ship, checked against the Claude Code docs in December 2026.

1. **The three phases of Claude Code's agentic loop?**
   - Gather context, take action, verify results
   - _tags: basics; source: README.md, 1_
2. **What writes a first CLAUDE.md?**
   - /init
   - _tags: basics; source: README.md, 1_
3. **Key that cycles permission modes, including plan mode?**
   - Shift+Tab
   - _tags: basics; source: README.md, 1_
4. **Two ways to undo Claude's edits?**
   - /rewind, or Esc twice
   - _tags: basics; source: README.md, 1_
5. **What does /rewind not undo?**
   - Side effects of commands Claude ran, such as pushes or database writes
   - _tags: basics; source: README.md, 1_
6. **Flags that pick up an earlier session?**
   - --continue (latest) and --resume (pick one)
   - _tags: basics; source: README.md, 1_
7. **Which docs page simulates what fills the context window?**
   - Explore the context window (context-window)
   - _tags: context; source: README.md, 2_
8. **When should you run /compact?**
   - Between tasks, saying what must survive; it costs an uncached turn
   - _tags: context; source: README.md, 2_
9. **Where do you set model and effort level?**
   - Model configuration: /model and /effort
   - _tags: context; source: README.md, 2_
10. **What does /fast do?**
   - Faster Opus and Fable responses (fast mode)
   - _tags: context; source: README.md, 2_
11. **What is the advisor?**
   - A stronger model the main model consults at key moments (research preview)
   - _tags: context; source: README.md, 2_
12. **When does a skill's content load?**
   - Only when it's used; its description decides when
   - _tags: extend; source: README.md, 3_
13. **What are hooks?**
   - Shell commands that run on events: edits, finishing, needing input
   - _tags: extend; source: README.md, 3_
14. **What connects Claude Code to your tools and data?**
   - MCP (Model Context Protocol) servers
   - _tags: extend; source: README.md, 3_
15. **What is a subagent?**
   - A specialist that works in its own context and returns a summary
   - _tags: extend; source: README.md, 3_
16. **What can one plugin bundle?**
   - Skills, agents, hooks and MCP servers, in one install
   - _tags: extend; source: README.md, 3_
17. **How do parallel sessions avoid colliding edits?**
   - Git worktrees (--worktree)
   - _tags: parallel; source: README.md, 4_
18. **Command that opens agent view?**
   - claude agents
   - _tags: parallel; source: README.md, 4_
19. **Is agent view generally available?**
   - No: research preview, Claude Code v2.1.139+
   - _tags: parallel; source: README.md, 4_
20. **Agent teams vs subagents?**
   - Teams are sessions sharing a task list and messaging each other; subagents report to one parent
   - _tags: parallel; source: README.md, 4_
21. **What is a dynamic workflow?**
   - A JavaScript script Claude writes that a runtime executes to orchestrate many subagents
   - _tags: parallel; source: README.md, 4_
22. **The cost catch with dynamic workflows?**
   - They use far more tokens than a normal session; start scoped
   - _tags: parallel; source: README.md, 4_
23. **What does cross-session messaging do?**
   - Lets one of your sessions send a finding to another mid-task
   - _tags: parallel; source: README.md, 4_
24. **How do you run Claude Code from a script?**
   - claude -p (headless), or the Agent SDK from Python or TypeScript
   - _tags: automate; source: README.md, 5_
25. **What does /loop do, and its limit?**
   - Repeats a prompt on an interval, only while the session stays open
   - _tags: automate; source: README.md, 5_
26. **Three triggers for cloud scheduled tasks?**
   - A schedule, an API call, a GitHub event
   - _tags: automate; source: README.md, 5_
27. **What were cloud scheduled tasks called before?**
   - Routines
   - _tags: automate; source: README.md, 5_
28. **What makes a /goal condition work?**
   - A stated check command and a bound; a model judges it from the chat
   - _tags: automate; source: README.md, 5_
29. **What do channels push into a running session?**
   - Messages, alerts and webhooks (CI results, chat) via an MCP server; research preview
   - _tags: automate; source: README.md, 5_
30. **How do you apply /code-review findings?**
   - /code-review --fix
   - _tags: ship; source: README.md, 6_
31. **How do you run ultrareview?**
   - /code-review ultra (multi-agent, in the cloud)
   - _tags: ship; source: README.md, 6_
32. **Code Review (GitHub PRs) vs /code-review?**
   - The PR reviewer is for Team and Enterprise; /code-review reviews your branch locally
   - _tags: ship; source: README.md, 6_
33. **What does /ship do?**
   - Opens the PR, gets a review, then works on feedback and failing checks
   - _tags: ship; source: README.md, 6_
34. **/steward vs /ship?**
   - /steward skips the review and starts watching an open PR
   - _tags: ship; source: README.md, 6_
35. **How do you trigger Claude in GitHub issues and PRs?**
   - @claude, via Claude Code GitHub Actions
   - _tags: ship; source: README.md, 6_
36. **The security-guidance plugin vs /security-review?**
   - The plugin reviews Claude's own changes as it writes; /security-review is a read-only pass over the diff
   - _tags: ship; source: README.md, 6_
37. **What does Remote Control let you do?**
   - Continue a local session from your phone or a browser; it still runs on your computer
   - _tags: anywhere; source: README.md, 7_
38. **Flags that move a session to or from the cloud?**
   - --cloud and --teleport
   - _tags: anywhere; source: README.md, 7_
39. **Permissions vs sandbox?**
   - Permissions: allow and deny rules per tool. Sandbox: which files and hosts shell commands can reach
   - _tags: settings; source: README.md, 8_
40. **The two best-practice habits the docs lead with?**
   - Tell Claude what it can't see; give it a check to run
   - _tags: settings; source: README.md, 8_
