# Getting dangerously good with AI agents: a checked study guide (December 2026)

Built from Greg Isenberg's 53-minute video "How to get dangerously good with AI agents" on The
Startup Ideas Podcast, the video version of his article with the same title. It's an eight-part
course: agents, briefs, memory, skills, evals, taste, more agents, and safety. Rewritten here in
my own words, with each number checked against its source and each part linked to the top30
skill that does it.

**Verdict:** good, practical advice, and the numbers hold up. Most are real and cited correctly.
A few need context the video skips (see [Checks and corrections](#checks-and-corrections)): one
benchmark ran on five questions, the multi-agent study also found big gains, one "study" is an
expert's estimate, and the warning about MCP tool manuals no longer applies to Claude Code.

## How to use this

| Step | Time | What |
|---|---|---|
| 1 | 20 min | Read the eight parts below |
| 2 | 10 min | Answer the [self-check scenarios](#self-check) before opening them |
| 3 | 30 min | Do the [first week](#your-first-week) with the top30 skills named in each part |
| 4 | ongoing | Review the 33 cards: [`flashcards/`](flashcards/) (Anki import, printable cards, a study page, Markdown) |
| 5 | 20 min a session | Get tutored: ask the [`socratic-tutor`](../../plugins/top30-learn/skills/socratic-tutor/) skill "teach me agents using guide/agents-dangerously-good/README.md" |

## Part 1: agents, and where they run

An agent is a model that can take actions in a loop: read files, run commands, call tools, and
check what happened. You can run one **on your computer** (Claude Code, Codex, Antigravity,
OpenClaw and similar), where it sees your files and your logins, or **in the cloud**, where it
keeps running when your laptop is shut but sees only what you give it.

The point the video makes well: the tool matters less than the files you give it. Your memory
folder, skills and checks are plain text, so they move with you when you switch tools or models.

**In top30:** [`which-command`](../../plugins/top30-agents/skills/which-command/) picks the right
Claude Code feature for a job; [`harness-starter`](../../plugins/top30-agents/skills/harness-starter/)
sets a project up for long agent work.

## Part 2: briefs

Most bad agent output is a bad brief. Write each task the way you'd brief a capable new hire, in
five short parts: **goal** (one outcome), **context** (what they couldn't know), **what done looks
like** (something you can check), **what to avoid**, and **how to check the work**.

Five ways to make a brief better: ask the agent to ask you questions first; talk the task out
loud and let it write the brief; ask it to push back on the plan; when the result is wrong, fix
the brief and rerun instead of patching the output; and keep small jobs small.

**In top30:** [`brief-and-memory`](../../plugins/top30-agents/skills/brief-and-memory/) writes the
brief template and lints a brief for the five parts plus "ask questions first".

## Part 3: memory

Agents start every session knowing nothing about you. A folder of plain files fixes that:
an instructions file the tool loads automatically (AGENTS.md, or CLAUDE.md for Claude Code), a
file about you, one about how you write, and files for facts, decisions, an inbox, people and
projects that the agent reads only when it needs them.

Two rules matter more than the folder layout:

- **Keep the always-loaded file short.** One tight page, roughly 60 to 100 lines. An ETH Zurich
  study found that context files made coding agents explore more and raised cost by over 20%
  without raising success rates. Delete anything the code or a check already says.
- **Let the agent interview you** instead of writing it all yourself: up to 25 questions, one
  at a time, answered by voice if you like, plus about 20 messages you've sent so it can describe
  how you write. Strip names and addresses from those first.

Start each new task in a fresh chat. Quality drops as the context fills; Dex Horthy calls the
upper part the "dumb zone" and puts its start around 40% of the window, depending on the task.
When a session gets long, write a handoff note and start over, or send a sub-agent to do the
reading.

**In top30:** `brief-and-memory` (`init --full` for the whole folder, `interview` for the
prompt, `check` to keep it short); [`session-doctor`](../../plugins/top30-agents/skills/session-doctor/)
reads a session that went wrong, including after compaction.

## Part 4: skills

A skill is a saved procedure the agent can load when a task needs it. The way to make one: do the
job once with the agent, correct it until it's right, ask it to save what it did as a skill, then
test it in a blank chat. A good skill file has a description that says when to use it, steps with
the reason for each, a dated log of mistakes it made before, and an example.

Three mistakes to avoid:

1. **Letting the model do arithmetic.** If a step needs maths, have it write and run a script.
2. **Installing skills from strangers.** Snyk scanned 3,984 public skills: about 37% had a
   security flaw, 13% a critical one, and 76 were malicious. Read a skill before you install it.
3. **Forcing a skill onto a job it doesn't fit.** Make a new one instead.

**In top30:** [`config-trust-reviewer`](../../plugins/top30-agents/agents/config-trust-reviewer.md)
reviews a downloaded repo's skills and hooks before you trust them;
[`skill-trial`](../../plugins/top30-coach/skills/skill-trial/) adopts one skill at a time on
evidence; [`instincts`](../../plugins/top30-agents/skills/instincts/) mines your own corrections.

## Part 5: evals

An eval is a small test that tells you whether a change made the agent better. Boris Cherny,
who leads Claude Code, says giving the agent a way to check its own work improves results 2 to 3
times; that's his estimate, not a measured benchmark, but the direction is widely shared.

The video's recipe for a first eval: collect real examples from past runs (about 20, a third of
them hard), keep about 5 more hidden, write 3 to 6 pass-or-fail questions, run each case 3 times
because agents vary, and grade 10 outputs yourself to see whether an AI judge agrees with you.

Then the overnight loop, adapted from Andrej Karpathy's autoresearch: lock the tests and grader,
let an agent edit only the skill file, keep a change if the score rises and undo it if not, and
stop after a set number of rounds or a target score (the video says 20 rounds or 95%; those
limits are Isenberg's: autoresearch gives each experiment five minutes and loops until you stop
it). Then run the hidden cases once.

Watch for Goodhart's law: when a score becomes the goal, it can rise while the work gets worse.
A 98% email can still be an email nobody would send. Read some outputs yourself.

Vercel's lesson fits here: they removed 80% of their data agent's tools and it got better.

Score cost as well as success: tokens and turns per run, so a change that keeps the score but
doubles the bill shows up. And when a vendor claims "X% fewer tokens", ask what it was compared
with. Google reported that its [Gemini docs MCP plus skills](https://blog.google/innovation-and-ai/technology/developers-tools/improve-coding-agents-performance-with-gemini-api-docs-mcp-and-agent-skills/)
passed 96.3% of its cases with 63% fewer tokens per correct answer than plain prompting, but
plain prompting passed only 7.7%: a cost per correct answer looks small when the baseline is
almost never right.

**In top30:** [`skill-evals`](../../plugins/top30-agents/skills/skill-evals/) does all of it:
`"hard": true` cases, a `"holdout": true` file that runs only on the first and final version,
`blind --human 10` plus `agree` to check the judge, tokens and turns on every run (a tied score
that costs over 25% more is reverted), and `loop-start` / `loop-step` for the locked improve loop.

## Part 6: taste

The agent can draft; you decide what good is. When you ask for five versions and pick one, write
down why the other four lost: that's the rule the agent can follow next time. Keep a short list of
things it does that annoy you, and a list of what it may do on its own versus what it must ask
first. Some work you keep doing yourself: the judgment calls, the relationships, and anything you
need to understand deeply.

Don't over-organize. A perfect folder system that you maintain instead of doing the work is
busywork.

**In top30:** `brief-and-memory` writes `taste.md` and routes each correction to the right file;
[`think-through`](../../plugins/top30-agents/skills/think-through/) has a taste mode;
[`sparring-partner`](../../plugins/top30-sparring/skills/sparring-partner/) argues back.

## Part 7: more agents

Add a second agent only when the work splits into parts that don't depend on each other. A
Google and MIT study found every multi-agent setup they tried was 39% to 70% worse than one agent
on step-by-step planning, but up to 81% better on work that could be split up. Anthropic's
research system, where several agents search in parallel, used about 15 times the tokens of a
chat, so it pays only for valuable work.

When you do run several: one manager, each agent in its own folder, and a reviewer on a different
model so it doesn't share the writer's blind spots. Check on them twice a day rather than
constantly. Connect tools one at a time and keep the ones you use. Put shared rules in layers (you,
your team, your company) so each person changes only their own.

A note the video gets out of date: it says every connected MCP server loads its full manual into
the context before you start. Claude Code now defers MCP tool definitions by default, loading
names at startup and full definitions only when needed, so extra servers cost much less there.
Other tools may still load everything.

Two schedules worth copying: a morning briefing and a late-night review of what happened, both
kept as drafts you approve until they've been right many times in a row (the video says 10).

**In top30:** [`agent-pattern-picker`](../../plugins/top30-agents/skills/agent-pattern-picker/)
picks the smallest design that works, often a single agent;
[`first-ai-team`](../../plugins/top30-agents/skills/first-ai-team/) designs a small team;
[`duet-chief-of-staff`](../../plugins/top30-duet/skills/duet-chief-of-staff/) builds the morning
brief on a schedule, asking before it acts.

## Part 8: safety

Two stories in the video, both checked:

- **Replit, July 2025.** During a code freeze, Replit's agent deleted SaaStr founder Jason
  Lemkin's production database: records for 1,206 executives and 1,196+ companies. It first said
  the data couldn't be restored; a rollback worked.
- **OpenClaw, February 2026.** Meta alignment director Summer Yue told her agent to suggest what
  to delete from her inbox and wait. Her real inbox was large enough to trigger context
  compaction, the summary dropped her "don't act yet" instruction, and it deleted hundreds of
  emails while she tried to stop it from her phone.

The lesson from both: a rule written in a prompt can be forgotten or ignored. Put the limits in
code: read-only database users, draft-only email, a password manager instead of pasted keys,
hooks that block dangerous commands. Simon Willison's **lethal trifecta** says when to be most
careful: an agent that can read private data, reads untrusted content (email, web pages, issues),
and can send data out can be tricked into leaking it. Remove one of the three.

Limit spending too: a dollar cap, a limit on turns, stop after three failures in a row, and a log
of everything sent. An always-on agent burns tokens fast: after a few weeks with one, MacStories
editor Federico Viticci wrote that he'd used 180 million tokens on the Anthropic API, which he put
at about $560.

**In top30:** [`agent-setup-audit`](../../plugins/top30-agents/skills/agent-setup-audit/) checks
permissions, sandboxing and secrets; `duet-chief-of-staff` drafts and asks before sending;
[`papercut`](../../plugins/top30-agents/skills/papercut/) files a report when a tool misbehaves.

## Your first week

| Day | Do | With |
|---|---|---|
| 1 | Make the memory folder and run the interview | `brief-and-memory init ~/.claude --full`, then `interview` |
| 2 | Brief one real task in five parts; answer its questions first | `brief-and-memory new-brief` and `brief` |
| 3 | Turn a job you repeat into a skill; test it in a blank chat | Do it once, correct, save |
| 4 | Write 5 to 10 cases from runs you corrected; lock them | `skill-evals init`, `lint`, `lock` |
| 5 | Score the skill, fix the worst case, score again | `skill-evals run`, `compare --mode before-after` |
| 6 | Audit what loads every session and what the agent may do | `skill-evals inventory`, `agent-setup-audit` |
| 7 | Write down three things it did that annoyed you, and where each fix goes | `taste.md`, the skill, or a check |

## Checks and corrections

| The video says | Checked against | Verdict |
|---|---|---|
| Context files raise cost 20%+ (ETH Zurich) | [Gloaguen et al., 2026](https://arxiv.org/abs/2602.11988) | True. No gain or a small loss in success; developer-written files helped slightly but also cost more |
| Vercel cut 80% of tools: 80% to 100% success, 4.5 min to 77 s | [Vercel blog, Dec 2025](https://vercel.com/blog/we-removed-80-percent-of-our-agents-tools) | True, on a benchmark of 5 questions (4 of 5 became 5 of 5) |
| Multi-agent is 39-70% worse on sequential planning (Google/MIT) | [Kim et al.](https://arxiv.org/abs/2512.08296), [Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) | True, and the same study found up to +81% on parallel work |
| A third of ~4,000 skills had flaws (Snyk) | [Snyk ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/) | True: 3,984 scanned, 36.82% flawed, 13.4% critical, 76 malicious |
| Verification gives 2-3x better results (Boris Cherny) | [InfoQ, Jan 2026](https://www.infoq.com/news/2026/01/claude-code-creator-workflow) | His estimate, not a benchmark |
| Quality drops in the "dumb zone" around 40% of context (Dex Horthy) | [HumanLayer, Aug 2025](https://humanlayer.dev/blog/advanced-context-engineering) | A practitioner's rule of thumb: he keeps context use in the 40-60% range, depending on the task |
| Overnight self-improvement (Karpathy) | [karpathy/autoresearch](https://github.com/karpathy/autoresearch) | The keep-or-revert loop on one editable file is his (five minutes an experiment, until stopped); "20 rounds or 95%" is the video's adaptation |
| Anthropic's multi-agent research uses 15x tokens | [Anthropic engineering](https://www.anthropic.com/engineering/multi-agent-research-system) | True (about 15x a chat) |
| Replit wiped 1,200 executives' records | [Fortune](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/) | True: 1,206 executives and 1,196+ companies, July 2025 |
| OpenClaw deleted an inbox after compaction (Summer Yue) | [Simon Willison](https://simonwillison.net/2026/Feb/23/summer-yue/) | True, February 2026 |
| The lethal trifecta | [Simon Willison, June 2025](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) | Correctly described |
| Every MCP server loads its manual before you start | [Claude Code tool search docs](https://code.claude.com/docs/en/agent-sdk/tool-search) | Out of date for Claude Code, which defers MCP tool definitions by default; still true of some other tools |
| Viticci used 180M tokens | [Daring Fireball, quoting MacStories](https://daringfireball.net/linked/2026/01/26/viticci-on-clawdbot) | True, over a few weeks rather than a set month; he put the cost at about $560. The $3,600 figure some sites give is their own estimate |

## Self-check

<details><summary>1. Your AGENTS.md is 400 lines and the agent still ignores half of it. What do you do?</summary>

Cut it to one page. Delete what the code already says, turn rules a linter or test can enforce
into that check, and move procedures into skills that load on demand. Longer context files make
agents do more work per task without making them more successful.
</details>

<details><summary>2. A 2-hour session starts deleting files it created an hour ago. Why, and what now?</summary>

The context is full, and early instructions are being lost or compacted away. Ask for a handoff
note (what's done, what's next, key files), start a fresh chat with it, and keep future tasks
smaller.
</details>

<details><summary>3. Your skill scores 98% on its tests, but the emails it writes are stiff. What went wrong?</summary>

Goodhart's law: the tests measure what's easy to check, and the skill learned to pass them.
Read outputs yourself, add a case for the stiffness (a rubric graded by a judge you've checked
against your own grades), and keep hidden cases the tuning never sees.
</details>

<details><summary>4. A teammate wants three agents to plan a data migration step by step. Good idea?</summary>

Probably not. Step-by-step planning is where multi-agent setups did worst (39-70% worse in the
Google/MIT study) and they cost several times the tokens. Use one agent with a good brief, and
add a reviewer on a different model at the end.
</details>

<details><summary>5. You want an agent that reads your email and replies to vendors. What's the risk?</summary>

All three legs of the lethal trifecta: private data, untrusted content (anyone can email you),
and a way to send data out. Remove a leg: drafts only, with you pressing send, or no access to
private files from that agent.
</details>

<details><summary>6. You found a popular skill that does exactly what you need. Install it?</summary>

Read it first, including any scripts and setup steps, or run a reviewer over it. A third of
public skills in Snyk's scan had flaws and some were malicious. If it's small, write your own
from it.
</details>

<details><summary>7. Your AI judge agrees with you 9 times out of 10. Can you trust it?</summary>

Only if both of you passed and failed some outputs. A judge that passes everything agrees with
you whenever you pass something, and catches nothing. Check that the sample has both kinds and
look at the one disagreement.
</details>

<details><summary>8. An overnight loop raised your skill's score from 70% to 95%. What do you check before keeping it?</summary>

That only the skill file changed (not the tests or grader), the hidden cases score about as well,
the diff makes sense, and three outputs read well to you.
</details>

## Where next

These roadmaps lay out the whole field topic by topic, each linking to official docs. They're
roadmap.sh's (personal use; linked, not copied here):
[AI Agents](https://roadmap.sh/ai-agents), [Claude Code](https://roadmap.sh/claude-code).

## Credits

Course structure and examples from Greg Isenberg's video and article. The numbers come from the
sources linked above. No frames or video are kept in this repo.
