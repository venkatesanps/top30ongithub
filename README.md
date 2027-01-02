# Top 30 Claude plugins, a data & ops toolkit, the 20 to open first, Anthropic's build repos, the 27-skill list and 18 animation repos, kept current

Seven collections, each traced to its real repository, with one installer, a verifier, a field
guide, and upload-ready skill zips for the Claude app:

- **Top 30 from the post** (items 1–30, rows 1–5): coding, research, token savers, design, writing.
- **Data & ops toolkit** (items 31–56, rows 6–9): Snowflake, dbt, Airflow and data quality; AWS,
  Oracle and migrations; manager and team productivity (Jira/Confluence, DORA dashboards, AI
  adoption); production monitoring for leadership, app developers and SRE / L2 / L3.
- **[20 to open first](#20-github-projects-to-open-first)** (items 58–66, rows 10–12, plus 11 already
  here): agent harnesses, memory, token savers, product and everyday tools, with a script to test
  each one before and after.
- **[Anthropic's 6 to build with](#anthropics-6-repos-to-build-with)** (items 67–71, row 13, plus 26):
  the prompt tutorial, quickstarts, Agent SDK, Claude Code and Claude Code Action, with a working
  Snowflake SQL review agent and GitHub workflows (including Amazon Bedrock) you can copy.
- **[27 skills, one at a time](#27-skills-one-at-a-time)** (items 72–78, row 14, plus 25 and 28): notes
  and research, writing, marketing, n8n automation, and build & ship, mapped skill by skill to the
  repos they come from.
- **Picked since the posts** (items 79–83, 109 and 115): EasyUI's animated component registry, the
  Interfaces skills its author builds with, Amicro's micro-interaction components and Cult UI's
  components and agent skills (row 4), Busabase, a shared, reviewable memory for agents
  (row 10), BoardUI's free dashboard and agent-UI design system with its skill and MCP server
  (row 4: data grid, stat and chart cards, agent chat; Pro components are paid), and the AI
  Website Cloner Template (row 4), driven by the `top30-ui` **site-cloner** agent: a full
  `/clone-website` rebuild for sites you own, a brand-free design study for anyone else's.
- **[18 repos to copy any animation](#18-repos-to-copy-any-animation)** (items 84–101, row 15):
  copy, style, paint, VFX, beat, captions and ship, with a `top30-motion` plugin for the parts
  the repos leave to you (beat cues, word captions, licensed sound, platform-ready exports).
- **[25 free repos for Claude Code](#25-free-repos-for-claude-code)** (items 102–108, plus 8
  already here): spec-driven development, test-first hooks, symbol-level code navigation, browser
  control, parallel agents in worktrees, a status line and a component installer.
- **[17 free UI/UX design repos](#17-free-uiux-design-repos)** (items 110–114, plus 23 already
  here): self-hosted Penpot for design and prototypes, shadcn/ui with its MCP server, Storybook,
  and Playwright with axe-core for cross-browser and accessibility tests.

**Playbooks** for putting them to work: [manager](playbooks/manager.md),
[lead data engineer](playbooks/lead-data-engineer.md), [team rollout](playbooks/team-rollout.md),
[production & SRE](playbooks/production-and-sre.md), and
[Claude features worth setting up](playbooks/claude-features.md) (fact-checked, with prompts for work), and
[loops and graphs](playbooks/loops-and-graphs.md) (agent work you approve once, not step by step), and
[Claude Code commands, fact-checked](playbooks/claude-commands.md) (15, then 20 more by layer),
[Claude Ship](playbooks/claude-ship.md) (`/ship`, `/steward`, review rules and an observe-mode approvals policy, with [starter files](templates/claude-ship/)),
[Claude Code in four folders](playbooks/claude-code-setup.md) (setup in order, fact-checked),
[Agentic AI study notes, checked](playbooks/agentic-ai-notes.md) (18 chapters, with a corrected first agent),
[Snowflake's AI products, checked](playbooks/snowflake-ai-stack.md) (CoCo, Cortex Agents, CoWork: access and cost defaults first),
[an AI-engineering reading list, turned into checks](playbooks/ai-engineering-library.md) (12 books and guides mapped to the `top30-aieng` plugin), and a
[harness engineering reading path](playbooks/harness-engineering.md), and
[long-running sessions, fact-checked](playbooks/long-running-sessions.md) (auto mode, deny rules, sandbox, Stop hook, CI: the setup that replaces you in the loop), and
[Anthropic's engineering posts on agents, fact-checked](playbooks/anthropic-engineering-reading-list.md) (20 articles, four corrected claims, a reading order). Read
[Before you try this at work](playbooks/before-you-try-at-work.md) first.

**Field guide:** https://venkatesanps.github.io/top30ongithub/ (refreshed daily); the newest guides first on the [home page](https://venkatesanps.github.io/top30ongithub/home/) ([source](guide/home/))

**Explainer: how a Snowflake query runs.** An animated walk from Run to rows (caches, pruning, warehouse, spill, credits), checked against Snowflake's docs: [`guide/snowflake-query-execution/`](guide/snowflake-query-execution/) ([what it corrects](guide/snowflake-query-execution/README.md)). The `snowflake-query-advisor` skill applies it to your own SQL.

<img src="guide/snowflake-query-execution/flow.gif" alt="Animated flow of a Snowflake query through cloud services, the warehouse and storage" width="300">

**Study guide: Snowflake data engineering architecture.** The three layers, ingestion, storage, transformation, caches, Time Travel and cloning, governance and sharing, checked against Snowflake's docs, with the 14 places a widely shared cheat sheet is wrong or silent (editions, billing, limits): [`guide/snowflake-de-architecture/`](guide/snowflake-de-architecture/). It comes with a hands-on [lab](guide/snowflake-de-architecture/lab.sql) in 13 short steps (one X-Small Gen1 warehouse, drops everything at the end; written from the docs, not yet run live), 45 [flashcards](guide/snowflake-de-architecture/flashcards/deck.md) (study page and Anki file) and ten scenario questions.

**Study guide: logging and monitoring platform.** Observability platform design from a five-sheet system design series: instrumentation with OpenTelemetry, collectors, the signals, Kafka ingestion, storage, correlation, alerting with SLOs and burn rates, security and capacity, checked against current docs (span events deprecated, profiles in alpha). [`guide/observability-platform/`](guide/observability-platform/), with 41 [flashcards](guide/observability-platform/flashcards/deck.md), two figures and eight scenario questions.

**Data engineering, explained in six cards.** One banana sale from the checkout to AI: born, moved (pipelines, orchestration, streaming), stored (warehouse, lake, lakehouse), cleaned (bronze/silver/gold, facts and dimensions, tests) and used (metrics, AI, governance). Phone-sized figkit cards summarising a short explainer video, plus a PDF: [`guide/data-engineering-explained/`](guide/data-engineering-explained/).

**Study guide: Apache Kafka system design.** From a five-sheet system design series: architecture and KRaft, the producer path, durability (acks × min.insync.replicas × ISR), storage, retention and compaction, replication and leader failure, consumer groups and rebalancing, delivery semantics, transactions, and operations and capacity. Defaults checked against Kafka 4.4, with what's changed since (share groups, tiered storage), 41 flashcards, eight self-check scenarios, and [Kafka Kitchen](https://kafka-kitchen.vercel.app/) recommended as the hands-on starting point: [`guide/kafka-system-design/`](guide/kafka-system-design/). The [`kafka-design-check`](plugins/top30-data/skills/kafka-design-check/) skill lints real configs against the same rules.

**Guide: 40 Claude Code features.** From a post mapping 40 features in eight chapters (basics, context, extend, parallel, automate, ship, anywhere, settings): each one checked against the Claude Code docs index, with its full docs link, the catch, and the skill or agent in this repo that helps. Five corrections to the post (two different code reviews, `/code-review ultra`, the security plugin, agent view is a preview, routines renamed) and 40 flashcards: [`guide/claude-code-features/`](guide/claude-code-features/). `which-command` now covers `/ship`, `/steward`, `/fast`, agent view, dynamic workflows, channels, cross-session messages and cloud sessions too.

**AI engineering in 9 concepts, animated.** One self-contained page in three layers: knowledge (context engineering, embeddings, RAG), action (tool calling, MCP, agents) and reliability (guardrails, evals, observability), each panel showing its mechanism working: chips slotting into a context window, a word landing in its embedding cluster, retrieved passages copied into the prompt, a checked tool call, an agent loop that stops when its check passes, gates blocking an injection and a leaked ID, an eval grid catching a regression, a trace with time and cost. Pause and Slow controls, reduced-motion support, light and dark: [`guide/ai-engineering-9-concepts/`](guide/ai-engineering-9-concepts/).

**The 15-agent starter pack, audited.** A popular post recommends 15 subagents from davila7/claude-code-templates (source 108). Run through the new `setup_audit.py agents` check: their descriptions cost about 9,300 tokens in every session, the reviewer can edit what it judges, one model is pinned to an old version, three would start on small tasks unasked. Agent-by-agent verdicts, a safe way to install the ones you'll use, and the four to start with (task-decomposition-expert, debugger, test-engineer, security-auditor) fixed and ready to copy into `.claude/agents`: [`guide/agent-starter-pack/`](guide/agent-starter-pack/).

**Databases in 7 levels, for any engine.** An eight-card series (@0xgoel) rewritten as a study guide: tables and constraints, indexes, transactions, concurrency, pages and logs, scaling, and picking an engine. Every level has a table for Postgres, MySQL, Oracle, SQL Server, Snowflake and BigQuery (which keys are enforced, indexes vs pruning, default isolation, where old versions live), three corrections to the cards, eight self-check scenarios, 43 flashcards, and a lab on Python's built-in SQLite that reproduces a lost update and fixes it: [`guide/databases-in-7-levels/`](guide/databases-in-7-levels/).

**OpenWorker, checked (not installed).** Andrew Ng's [andrewyng/openworker](https://github.com/andrewyng/openworker) (MIT) is a free desktop AI coworker (files, GitHub, Slack, email, scheduled briefs) plus a Harness SDK for building your own agent apps. Every action is logged, risky ones always need your approval, and commands can run in a sandbox (built into macOS, NVIDIA OpenShell elsewhere). Free in practice only with a local model through Ollama, LM Studio or llama.cpp; with a cloud key you pay that provider. Read from the code at commit 83dc779: signed out, it sends no telemetry; signed in, a content-free "session started" event is on by default (Settings can turn it off); connector sign-ins go through its small OAuth service unless you paste your own keys. Open beta; Windows builds aren't code-signed yet. Keep it off work machines unless approved.

**Briefing, memory, skills and evals.** Greg Isenberg's "How to get dangerously good with AI agents" argues the setup around the model matters more than the model: brief agents like a new hire, give them a memory folder, write skills from corrected runs, and test with real cases scored pass or fail. Two adjustments for Claude Code: it reads CLAUDE.md, so AGENTS.md, me.md and voice.md go in through `@imports`; and me.md and voice.md hold personal details, so they're git-ignored or kept in `~/.claude`. [`brief-and-memory`](plugins/top30-agents/skills/brief-and-memory/) sets that up and checks it; [`skill-evals`](plugins/top30-agents/skills/skill-evals/) runs the evals, including a pre-registered, blinded ablation of which instructions earn their context. Run on this repo, `evals.py inventory . --exclude 'sources/*' 'guide/*'` finds 131 agent-facing files, and about 10,800 tokens of skill and agent descriptions that load in every session if all eleven plugins are installed (top30-agents alone is about 3,400): a reason to install only the plugins you use.

**The video version, checked.** Isenberg's 53-minute video of the same guide adds an eight-part course (agents, briefs, memory, skills, evals, taste, more agents, safety) with numbers that mostly hold up; a few need context (Vercel's benchmark was five questions, the Google/MIT multi-agent study also found up to +81% on parallel work, the "2-3x" from verification is Boris Cherny's estimate, and Claude Code now defers MCP tool definitions). Study guide with sources, a first-week plan, eight scenarios and 32 flashcards: [`guide/agents-dangerously-good/`](guide/agents-dangerously-good/). It also led to `brief-and-memory init --full` (facts, decisions, inbox, taste, people and projects files read on demand, plus an `interview` prompt) and to `skill-evals` hidden holdout cases, `agree` (does the AI judge grade like you?) and `loop-start`/`loop-step`, a locked overnight improve loop where only SKILL.md may change.

**Learning paths (roadmap.sh, linked).** [roadmap.sh](https://roadmap.sh) lays out each field topic by topic, every topic a short note with links to official docs; its content repo, [nilbuild/developer-roadmap](https://github.com/nilbuild/developer-roadmap), allows personal use only and no republishing, so nothing from it is copied here. Use a roadmap to see what's left to learn, and this repo to practise it:

| Roadmap | Topics | Practise it here |
|---|---|---|
| [Claude Code](https://roadmap.sh/claude-code) | 142 | [`guide/claude-code-features/`](guide/claude-code-features/), `which-command`, `brief-and-memory`, `agent-setup-audit`, `session-doctor` |
| [AI Agents](https://roadmap.sh/ai-agents) | 151 | [`guide/agents-dangerously-good/`](guide/agents-dangerously-good/), `agent-pattern-picker`, `first-ai-team`, `skill-evals`, `harness-starter` |
| [Data Engineer](https://roadmap.sh/data-engineer) | 197 | [`guide/data-engineering-explained/`](guide/data-engineering-explained/), [`guide/databases-in-7-levels/`](guide/databases-in-7-levels/), [`guide/snowflake-de-architecture/`](guide/snowflake-de-architecture/), [`guide/kafka-system-design/`](guide/kafka-system-design/), `de-project-setup` |

**An AI trading desk, checked and built.** An eight-page series on turning Claude Code into a 24/7 trader gets the main thing right (the model researches, plain code sizes and places every order, you approve changes) but overstates its safety: `.claude/settings.json` deny rules cover Claude's file tools, not every program Bash runs, a typed "go live" isn't a control, and its backtest leaves out perp funding and next-candle fills. The checked [guide](guide/ai-trading-desk/) lists the corrections with sources; [`paper-trading-desk`](plugins/top30-trading/skills/paper-trading-desk/) builds the desk paper-only, with no order-placing code at all. Not financial advice.

**A 2027 paycheck tax playbook, checked and built.** A nine-page carousel turning the new 2027 limits into per-paycheck 401(k), HSA and IRA amounts gets every figure right (all match the IRS notices) but drops the conditions: the Roth-only catch-up applies only above $155,000 of prior-year wages, an HSA's 6.2% Social Security saving stops at the $192,300 wage base, brackets are marginal rather than a cliff, "tax-free" gains room shrinks as wages fill the 0% band, and a chatbot asked for exact tax math gets it wrong. The checked [guide](guide/2027-paycheck-tax/) lists the corrections with sources; [`paycheck-planner`](plugins/top30-finance/skills/paycheck-planner/) does the arithmetic in code from a sourced limits file. Not tax advice.

**Building an AI team with Opus 5.6, checked and built in.** An eight-page series on effort levels, cost and a boss/scout/builder/critic team gets the model facts, the per-agent `effort` field and the rule order right, but its critic has Bash (so "can't edit" is only an instruction) and its ask rules stop a push or delete typed the usual way, not `git -C . push` or `bash -c`. The checked [guide](guide/ai-team-opus/) lists the corrections with sources; [`first-ai-team`](plugins/top30-agents/skills/first-ai-team/) now sets effort per agent, holds the reviewer's Bash to read-only commands, adds `stop-drill`, a four-line task playbook and five weekly numbers.

**Agentic AI from Scratch, checked, with a route for data engineers.** A post calls this MIT course "the most dangerous free agentic engineering curriculum"; the repo holds up (163 lessons, each with docs, tested code, a quiz and an artifact, and every lesson runs offline against a scripted model before you point it at Ollama or an API). Two corrections: the capstone's MCP client (lessons 15.04 to 15.08) still speaks MCP 2025-06-18, which the course's own phase 07 server rejects under the current 2026-07-28 spec, and phases 13 to 15 are the newest and least tested. The [guide](guide/agentic-from-scratch/) has the checks, the capstone fix, a 41-lesson route that skips what AI Engineering from Scratch covered, and the top30 skill for each phase.

**Thirteen React UI libraries, checked.** A post of repos to "paste into your next prompt" (cmdk, Embla, input-otp, Base UI, NumberFlow, react-colorful, react-dropzone, DayPicker, Floating UI, dnd kit, Sonner, Recharts, TanStack Table) picks well, but a list of links gets you code for the old versions: Base UI was renamed, TanStack Table 9 replaced `useReactTable`, DayPicker 10 renamed its package and removed v9's deprecated props, Recharts 3 dropped `CategoricalChartState`, and dnd kit has two APIs. The [guide](guide/ui-libraries/) has the dated table and what changed; [`ui-stack-check`](plugins/top30-ui/skills/ui-stack-check/) checks a project for all of it and prints current notes to paste instead of links, and the kit's UI builder and reviewer agents now run it.

**AI words, checked, and a jargon check for your drafts.** A ten-card set of "50 AI words to know before 2027" is mostly excellent, but four cards would mislead someone acting on them: low temperature doesn't stop made-up numbers, mixture of experts saves compute but not memory, a model past its cutoff can only look things up with a search tool, and weights alone don't make a runnable model. The [guide](guide/ai-words/) has all 50 in plain words plus eight builder terms, each linked to the top30 skill that uses it, and a [data-team page](guide/ai-words/data-team.md) that maps them to vector columns, backfills, batch jobs, quotas and data classification (Snowflake and BigQuery examples). [`jargon-check`](plugins/top30-aieng/skills/jargon-check/) flags those misreadings and 16 more in your own docs before they go out.

**A software factory, checked and fixed.** A sixteen-page workbook on running coding agents as a production line (isolate, build, prove, ship) has the right idea and mostly true numbers (Ramp 74%, Stripe 1,300 a week, Databricks 46,000 a month, Warp $80 to $30, all dated in the guide), but its scripts defeat its own rules when run: an empty change was labelled low, a test moved and weakened got medium, an agent editing its own rules got medium, and the same-problem brake never fired because test output includes the run time. The checked [guide](guide/software-factory/) has the corrections and sources; [`software-factory`](plugins/top30-agents/skills/software-factory/) has fixed, tested scripts (a worktree per job from origin/main with test keys only, red-for-the-right-reason proof with logs kept out of the repo, a fail-closed risk sorter, a repair loop that compares failing tests, cost per merged change) and a CI workflow that labels each pull request with the base branch's copy of the sorter, which top30 now runs on itself.

**Twenty agents to build, checked and made runnable.** A twenty-page series of agent prompts (chief of staff, lead researcher, finance chief, quality controller and more) has good prompts and promises a prompt can't keep: a schedule line schedules nothing, "Connect: email" connects nothing, and "asks you first" is an instruction, which matters because a scheduled task Claude creates can start in Auto. The checked [guide](guide/20-agents/) gives each agent a "make it real" line and its top30 skill; [`agent-card`](plugins/top30-agents/skills/agent-card/) lints any card and builds the run log, least-access table, schedule and separate checker; [`cash-forecast`](plugins/top30-finance/skills/cash-forecast/) does the Finance Chief's 13 weeks in code; and `sparring-partner`'s decision log now records what you turned down and expected, shows your own words before you review, judges decision apart from luck, never overwrites an entry and calls a pattern only after ten reviews with a gap bigger than the margin of error.

**Interview handbook, visual edition.** The 69-page *Snowflake Engineer, Lead Data Engineer & Architect Interview Handbook* (v6.0, verified 25 November 2026) as a study and rehearsal page: a map of all 31 chapters by competency and role, 13 whiteboard diagrams with 30-second talking points, all 272 questions with a quiz mode, and a timed drill that walks you through the five parts of a strong answer: [`guide/snowflake-interview-handbook/`](guide/snowflake-interview-handbook/) (download `index.html`; the full [PDF](guide/snowflake-interview-handbook/snowflake-interview-handbook-v6.pdf) sits beside it).

**Inside a tiny GPT.** A real, trained 85,296-parameter GPT (minGPT's letter-sorting model) running in the browser, with a ten-chapter walk-through that shows the actual activations of every layer as heatmaps: embeddings, layer norm, queries/keys/values, causal attention, softmax, MLP, the three-block residual stream and the output. Inspired by Brendan Bycroft's LLM Visualization, mapped with REA (item 8), new code and text: [`guide/inside-a-tiny-gpt/`](guide/inside-a-tiny-gpt/) (download `index.html`).

A GitHub Action re-checks everything every day:

- **New upstream commits** are re-pinned under `sources/`, and affected skill zips are rebuilt.
- **Breakage** is caught early: repos that moved, were archived or renamed; marketplace or plugin
  names that no longer match our install commands; packages that vanished from npm/PyPI.
- **Install tests** run on a fresh Linux machine for anything that changed or is untested, and for
  everything every Monday. Dashboards are tested by pulling their images and validating their
  compose files; a few items that need your own account (marked "manual") are only checked upstream.
- **Token cost per session** is re-measured with `claude plugin details`.
- Results go to the status table below, [CHANGELOG.md](CHANGELOG.md), the field guide
  (GitHub Pages), and one open issue labelled `upstream-attention` that closes itself when all is well.

## Quick start (Claude Code on your Mac/PC)

```bash
git clone https://github.com/venkatesanps/top30ongithub.git && cd top30ongithub
./install.sh --list            # everything, with GitHub links and per-session token cost
./install.sh --status          # health from the last daily check
./install.sh --dry-run 5 30    # show the exact commands first
./install.sh 5 30              # install Superpowers + I Have ADHD (asks before running each)
./install.sh row 4             # or a whole row
./install.sh 41 42 45          # SQLGlot + SQLFluff + Jira/Confluence MCP (data & ops toolkit)
./verify.sh 5 30               # check they work
git pull                       # later: pick up fixes from the daily check
```

Restart Claude Code after installing plugins. Prerequisites only for items that need them:
Claude Code, Node 22+ (24+ for GSD), Python 3.10+ (pipx recommended), uv (MCP servers),
Docker (dashboards), Java 17+ (SQLcl), Bun (gstack, Claude-Mem), git, FFmpeg (video tools).

## 20 GitHub projects to open first

The "20 GitHub projects you should open first" list, in its own order. Eleven were already in
this kit; the other nine are items 58–66. Every one is pinned, install-tested and checked daily.
`./install.sh --show open20` prints the list, and the field guide has a "20 to open first" filter.

<!-- list:open20:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [3](#status) | ECC (Everything Claude Code) | [affaan-m/ECC](https://github.com/affaan-m/ECC) | ~35,346 | pass |
| 2 | [4](#status) | Agent Skills (Addy Osmani) | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | ~3,384 | pass |
| 3 | [58](#status) | Ruflo (agent swarms) | [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | ~417 | pass |
| 4 | [59](#status) | wshobson agents (plugin packs) | [wshobson/agents](https://github.com/wshobson/agents) | ~492 + ~903 + ~111 | pass |
| 5 | [15](#status) | Claude-Mem | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | ~2,672 | pass |
| 6 | [60](#status) | planning-with-files | [OthmanAdi/planning-with-files](https://github.com/OthmanAdi/planning-with-files) | ~728 | pass |
| 7 | [9](#status) | Graphify | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | n/a (CLI skill) | pass |
| 8 | [10](#status) | Understand Anything | [KnowifyLab/Understand-Anything](https://github.com/KnowifyLab/Understand-Anything) | ~989 | pass |
| 9 | [6](#status) | Ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | ~556 | pass |
| 10 | [61](#status) | rtk (OSS edition) | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | n/a | pass |
| 11 | [13](#status) | Headroom | [headroomlabs-ai/headroom](https://github.com/headroomlabs-ai/headroom) | ~0 | pass |
| 12 | [62](#status) | context-mode | [mksglu/context-mode](https://github.com/mksglu/context-mode) | ~60 | pass |
| 13 | [23](#status) | UI UX Pro Max | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | ~711 | pass |
| 14 | [19](#status) | Taste | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | ~150 | pass |
| 15 | [63](#status) | video-shotcraft | [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | n/a | pass |
| 16 | [12](#status) | Agent Reach | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | n/a (CLI skill) | pass |
| 17 | [64](#status) | CC Switch (desktop) | [farion1231/cc-switch](https://github.com/farion1231/cc-switch) | n/a | manual |
| 18 | [65](#status) | pm-skills | [phuryn/pm-skills](https://github.com/phuryn/pm-skills) | ~1,693 | pass |
| 19 | [66](#status) | claude-skills (380+ skills) | [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | ~2,618 + ~66 + ~69 | pass |
| 20 | [7](#status) | Career Ops | [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops) | ~116 | pass |
<!-- list:open20:end -->

**The post's advice, which this kit agrees with:**

1. **Start with 3, not 20:** one for memory, one for tokens, one for your actual job. For a
   manager and lead data engineer, a reasonable first three:
   - *Memory:* **15** Claude-Mem (remembers across sessions; ~2.1k tokens/session and a background
     worker), or the lighter **60** planning-with-files for long, multi-day tasks.
   - *Tokens:* **61** rtk (OSS) compresses command output before Claude reads it and adds almost
     nothing to context; **13** Headroom is the alternative.
   - *Your job:* **59** wshobson `data-engineering` as a lead data engineer, or **66** `vpe-advisor`
     (DORA and cycle-time analysis) / **65** `pm-execution` as a manager.
2. **Run the same task before and after.** Keep only what makes the result better or cheaper.
   `scripts/ab.py` does this for you: it copies a sandbox repo, runs the same prompt headless with
   the plugin off and on, and compares cost, tokens, turns and whether your check passed:

   ```bash
   ./install.sh 65
   python3 scripts/ab.py --plugin pm-execution@pm-skills --runs 3 \
     --prompt "Write a one-page PRD for a Snowflake cost dashboard into PRD.md" \
     --repo ~/sandbox --check "test -s PRD.md"
   ```

   Three runs show a direction, not proof. For a careful, placebo-controlled comparison see
   [skill-placebo](https://github.com/simonether/skill-placebo): in its September 2026 run on
   Opus 5.5, 2 of 9 popular skills beat a same-length placebo (Ponytail and Agent Skills), and
   none was measurably cheaper than no skill at all. The notes on items 4, 6 and 60 say what it found.
3. **Every plugin you add loads into context, so more isn't free.** The "Tokens/session" column
   is measured daily with `claude plugin details`. ECC (**3**) alone adds about 33k tokens to every
   session. Disable what you aren't using with `claude plugin disable <name>`.

## Anthropic's 6 repos to build with

Anthropic's own repos for learning to prompt, building an agent and running it where your team
works, in the post's order. Skills (item 26) was already here; the other five are items 67–71.
`./install.sh --show anthropic6` prints the list.

<!-- list:anthropic6:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [67](#status) | Prompt engineering tutorial | [anthropics/prompt-eng-interactive-tutorial](https://github.com/anthropics/prompt-eng-interactive-tutorial) | n/a | pass |
| 2 | [68](#status) | Claude quickstarts | [anthropics/claude-quickstarts](https://github.com/anthropics/claude-quickstarts) | n/a | pass |
| 3 | [26](#status) | Skills by Anthropic | [anthropics/skills](https://github.com/anthropics/skills) | ~759 + ~939 | pass |
| 4 | [69](#status) | Claude Agent SDK (Python) | [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) | n/a | pass |
| 5 | [70](#status) | Claude Code (the CLI) | [anthropics/claude-code](https://github.com/anthropics/claude-code) | n/a | pass |
| 6 | [71](#status) | Claude Code Action (GitHub) | [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | n/a | pass |
<!-- list:anthropic6:end -->

The post's pitch: build one agent with these and you become the person your team brings AI
projects to. To make that concrete for a data team, this kit includes one:

- **[examples/sql-review-agent](examples/sql-review-agent/)**: a read-only Snowflake SQL reviewer
  built on the Agent SDK. A custom tool runs sqlglot checks, a hook blocks every write and any
  path outside the folder, and a budget cap stops runaway cost. On the samples it found all seven
  planted problems for about $0.10 with Sonnet.
- **[examples/first-agent](examples/first-agent/)**: the "30-line" text-to-SQL agent from a widely shared
  agentic-AI study guide, with its gaps closed: the row cap is told to the model, errors go back with
  `is_error`, a system prompt, a schema tool, a step limit that says so, and five test questions
  with known answers. One file, no framework; tested offline with a fake client.
- **[examples/nl-sql-assistant](examples/nl-sql-assistant/)**: ask SQLite or Snowflake a question
  in plain English. Claude writes one query through tool calling; a sqlglot guard, a read-only
  session and a read-only role each block writes on their own; personal columns are flagged and
  their values never reach the model. CLI and Streamlit, built test-first with Superpowers (5).
  A merchant services domain pack adds card-acquiring metric definitions, a demo database, gold-vs-naive
  evals and a Snowflake setup script; on Snowflake it turns secondary roles off and refuses queries whose
  EXPLAIN scan estimate is too big.
- **[templates/claude-code-action](templates/claude-code-action/)**: `claude.yml` (tag @claude on
  issues and PRs) and `sql-review-bedrock.yml` (reviews every PR that touches `.sql`, on Amazon
  Bedrock through GitHub OIDC, so there's no Anthropic API key and traffic stays in your AWS account).

Two things that changed upstream since these repos were written:

- **The tutorial's model was retired.** The notebooks call Claude 3 Haiku, which Anthropic
  retired on April 20, 2026. `./install.sh 67` switches them to Claude Haiku 4.5. Newer
  models (4.6 and later) reject the `temperature` and prefill settings the lessons use.
- **npm install of Claude Code is deprecated.** Item 70 uses the native installer.

## 27 skills, one at a time

A post listing 27 skills in five folders, with one piece of advice: don't install them all tonight.
The 27 skills come from nine repos. Two were already here (**25** Marketing Skills, **28** Humanizer);
the other seven are items 72–78. `./install.sh --show skills27` prints the list.

<!-- list:skills27:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [73](#status) | NotebookLM skill | [PleasePrompto/notebooklm-skill](https://github.com/PleasePrompto/notebooklm-skill) | ~75 (est., skills dir) | pass |
| 2 | [72](#status) | Obsidian Skills | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) | ~481 | pass |
| 3 | [74](#status) | Hugging Face skills | [huggingface/skills](https://github.com/huggingface/skills) | ~200 (est., skills dir) | pass |
| 4 | [28](#status) | Humanizer | [blader/humanizer](https://github.com/blader/humanizer) | ~159 | pass |
| 5 | [25](#status) | Marketing Skills | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | ~5,083 | pass |
| 6 | [75](#status) | n8n skills | [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) | ~2,823 | pass |
| 7 | [76](#status) | Vercel agent skills | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | ~250 (est., skills dir) | pass |
| 8 | [77](#status) | Trail of Bits skills | [trailofbits/skills](https://github.com/trailofbits/skills) | ~47 | pass |
| 9 | [78](#status) | Context engineering skills | [muratcankoylan/Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) | ~1,295 | pass |
<!-- list:skills27:end -->

| Folder | Skills from the post | Item |
|---|---|---|
| Notes & research | notebooklm | **73** NotebookLM skill |
| | json-canvas, defuddle, obsidian-markdown | **72** Obsidian Skills |
| | huggingface-papers | **74** Hugging Face skills |
| Writing | humanizer | **28** Humanizer |
| | emails, copy-editing, social, copywriting, content-strategy | **25** Marketing Skills |
| Marketing | ai-seo, pricing, launch, seo-audit, marketing-psychology | **25** Marketing Skills |
| Automate | n8n-validation-expert, n8n-workflow-patterns, n8n-node-configuration, n8n-expression-syntax | **75** n8n skills |
| Build & ship | deploy-to-vercel, react-best-practices, web-design-guidelines | **76** Vercel agent skills |
| | modern-python | **77** Trail of Bits skills |
| | huggingface-gradio, huggingface-local-models (removed upstream in November 2026; the kit installs hf-mem instead) | **74** Hugging Face skills |
| | context-fundamentals | **78** Context engineering skills |

**The post's advice, which this kit agrees with:** pick the folder closest to your daily work and
add one skill from it; use it on real tasks for a week; keep it only if it saved time, then add the
next. Three you use every day beat 27 you never open. The `skill-trial` skill (plugin `top30-coach`,
below) keeps that score for you.

Three notes before installing:

- **73** NotebookLM drives a Chrome window signed in to your Google account. Keep it to personal notebooks.
- **76** Vercel's repo has no license file, so it installs from upstream but has no Claude app zips here.
- **75** n8n skills assume the n8n-mcp server pointed at your own n8n instance, and add edit-checking hooks.

## 18 repos to copy any animation

A post listing 18 repos under one line: copy → style → move → sound → ship. All 18 are real and
active; one of them (Openverse) is a public API rather than something to install, and two
(Tweakpane, react-postprocessing) are libraries for your own project. They are items 84–101.
`./install.sh --show motion18` prints the list.

<!-- list:motion18:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [84](#status) | reanimate | [NiazMorshed2007/reanimate](https://github.com/NiazMorshed2007/reanimate) | ~310 (est., skills dir) | pass |
| 2 | [85](#status) | Motion Design Skill (LottieFiles) | [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) | ~130 (est., skills dir) | pass |
| 3 | [86](#status) | 15 Motion Design Styles | [Vincentwei1021/mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) | n/a (prompts) | pass |
| 4 | [87](#status) | huashu-art-motion | [alchaincyf/huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) | ~130 (est., skills dir) | pass |
| 5 | [88](#status) | anidoodle | [alexgreensh/anidoodle](https://github.com/alexgreensh/anidoodle) | ~55 | pass |
| 6 | [89](#status) | cinetic | [Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic) | ~140 | pass |
| 7 | [90](#status) | motionmaxxing | [Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | ~280 (est., skills dir) | pass |
| 8 | [91](#status) | Manim (Community) | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | n/a | pass |
| 9 | [92](#status) | Blender Agent Skills | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | ~1,713 | pass |
| 10 | [93](#status) | three.quarks | [Alchemist0823/three.quarks](https://github.com/Alchemist0823/three.quarks) | n/a (library) | pass |
| 11 | [94](#status) | React Postprocessing | [pmndrs/react-postprocessing](https://github.com/pmndrs/react-postprocessing) | n/a (library) | pass |
| 12 | [95](#status) | Tweakpane | [cocopon/tweakpane](https://github.com/cocopon/tweakpane) | n/a (library) | pass |
| 13 | [96](#status) | EffectCraft | [storytold/effectcraft](https://github.com/storytold/effectcraft) | n/a (MCP) | manual |
| 14 | [97](#status) | Openverse | [WordPress/openverse](https://github.com/WordPress/openverse) | ~993 | pass |
| 15 | [98](#status) | librosa | [librosa/librosa](https://github.com/librosa/librosa) | n/a | pass |
| 16 | [99](#status) | WhisperX | [m-bain/whisperX](https://github.com/m-bain/whisperX) | n/a | manual |
| 17 | [100](#status) | Remotion Skills | [remotion-dev/skills](https://github.com/remotion-dev/skills) | ~340 (est., skills dir) | pass |
| 18 | [101](#status) | FFmpeg | [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) | n/a | pass |
<!-- list:motion18:end -->

| Step | Post # | Repos | Built here (`top30-motion`) |
|---|---|---|---|
| Copy | 1 | **84** reanimate (rebuild an animation and prove it matches) | `motion-forensics` in `top30-ui` diagnoses how a site's motion is built first |
| Style | 2–3, 7 | **85** motion-design principles, **86** 15 style prompts with source, **90** motionmaxxing gates | `motion-stack` picks one for the job |
| Paint | 4–5 | **87** huashu-art-motion (36 painting styles), **88** anidoodle (32 drawing styles) | |
| Move | 6, 8–9, 17 | **89** cinetic and **100** Remotion skills (films), **91** Manim (math), **92** Blender skills (3D) | `motion-director` agent runs a film end to end; `motion-explainer` makes flat-UI tech explainer videos |
| VFX | 10–13 | **93** three.quarks particles, **94** react-postprocessing, **95** Tweakpane sliders, **96** EffectCraft compositor | |
| Sound | 14–15 | **97** Openverse, **98** librosa | `free-sound` (licence-checked downloads + credits), `beat-cues` (beats as frame numbers) |
| Captions | 16 | **99** WhisperX | `word-captions` (SRT, VTT, ASS karaoke, Remotion) |
| Ship | 18 | **101** FFmpeg | `ship-video` (Reels/Shorts/YouTube/GIF/WebM/ProRes at -14 LUFS, checked) |

**The advice this kit adds:** make one film before installing eighteen. Pick the step you're
weakest at, add one repo for it, and run the same brief with and without it.

Before using them at work:

- **100** Remotion (and **89** cinetic, **63** video-shotcraft and OpenMontage's Remotion
  pipelines, which render with it) is free for individuals and companies of up to 3 people;
  larger for-profit companies need a [company licence](https://www.remotion.dev/docs/license).
  The skills repo itself has no license file, so it has no Claude app zips here.
- **84** reanimate copies what you point it at. Another site's fonts, images and code still
  belong to its owner: copy behaviour to learn or for your own product.
- **97** Openverse files each carry their own licence; `free-sound` refuses NC and ND for a
  film by default and writes `CREDITS.md`. **85**'s optional Creator MCP and **90**'s optional
  ElevenLabs voice send your content to those services.
- **86** is about 1.2 GB with its finished films; the installer takes a sparse copy (~260 MB).
  **87**'s skill text is in Chinese. **92** adds ~2.8k tokens a session (28 skill descriptions):
  install it only if you use Blender. **99** installs PyTorch (several GB) and **96** is a
  desktop app, so neither is install-tested daily.

## 25 free repos for Claude Code

A post listing 25 free GitHub repos for Claude Code. Eight were already in the kit; seven are added
here as items 102–108; the other ten are left out on purpose. `./install.sh --show repos25` prints
the fifteen that install.

<!-- list:repos25:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [70](#status) | Claude Code (the CLI) | [anthropics/claude-code](https://github.com/anthropics/claude-code) | n/a | pass |
| 2 | [26](#status) | Skills by Anthropic | [anthropics/skills](https://github.com/anthropics/skills) | ~759 + ~939 | pass |
| 4 | [71](#status) | Claude Code Action (GitHub) | [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | n/a | pass |
| 6 | [5](#status) | Superpowers | [obra/superpowers](https://github.com/obra/superpowers) | ~706 | pass |
| 8 | [102](#status) | Spec Kit | [github/spec-kit](https://github.com/github/spec-kit) | n/a | pass |
| 9 | [108](#status) | Claude Code Templates | [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) | n/a | pass |
| 11 | [59](#status) | wshobson agents (plugin packs) | [wshobson/agents](https://github.com/wshobson/agents) | ~492 + ~903 + ~111 | pass |
| 13 | [58](#status) | Ruflo (agent swarms) | [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | ~417 | pass |
| 14 | [106](#status) | Claude Squad | [smtg-ai/claude-squad](https://github.com/smtg-ai/claude-squad) | n/a | pass |
| 15 | [15](#status) | Claude-Mem | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | ~2,672 | pass |
| 16 | [105](#status) | Playwright MCP | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | n/a | pass |
| 18 | [104](#status) | Serena | [oraios/serena](https://github.com/oraios/serena) | n/a | pass |
| 20 | [103](#status) | TDD Guard | [nizos/tdd-guard](https://github.com/nizos/tdd-guard) | ~55 | pass |
| 21 | [49](#status) | ccusage | [ccusage/ccusage](https://github.com/ccusage/ccusage) | n/a | pass |
| 25 | [107](#status) | ccstatusline | [sirmalloc/ccstatusline](https://github.com/sirmalloc/ccstatusline) | n/a | pass |
<!-- list:repos25:end -->

| Post # | Repo | Why it isn't installed here |
|---|---|---|
| 3 | anthropics/claude-plugins-official | A marketplace, not a tool: Claude Code already lists it under `/plugin`. |
| 5 | anthropics/claude-cookbooks | Notebooks to read and copy from, nothing to install. |
| 7 | SuperClaude-Org/SuperClaude_Framework | Its commands overlap **5** Superpowers and this kit's playbooks. |
| 10 | hesreallyhim/awesome-claude-code | A reading list. |
| 12 | VoltAgent/awesome-claude-code-subagents | A reading list; **108** installs individual agents. |
| 17 | upstash/context7 | Doc lookups go through Upstash's hosted service. |
| 19 | modelcontextprotocol/servers | Reference servers; several have been archived. Install the specific server you need. |
| 22 | musistudio/claude-code-router | Sends your code to whichever other model provider you configure. |
| 23 | winfunc/opcode | Desktop GUI; nothing to test from a terminal. |
| 24 | siteboon/claudecodeui | Web and mobile UI for sessions on your machine; same reason. |

**The advice this kit adds:** of the new seven, **102** Spec Kit and **103** TDD Guard change how
Claude works on a change; the rest change what it can reach. Try one of those two on a real
project before adding the others.

Before using them at work:

- **103** TDD Guard checks every edit with a separate Claude call, billed to your Claude Code plan
  (or to the API if `ANTHROPIC_API_KEY` is set).
- **104** Serena (GPL-3.0) and **106** Claude Squad (AGPL-3.0) have copyleft licences; check your
  firm's rules on such tools. Serena opens a local dashboard on start unless you turn it off.
- **106** Claude Squad's auto-yes mode approves every agent prompt. **108** Claude Code Templates
  sends install analytics unless `CCT_NO_TRACKING=true`, which this kit's command sets.
- **105** Playwright MCP drives a real browser: keep it away from sites where your work sign-ins live.
- The same reasoning keeps two of the left-out repos off work machines: Claude Code Router sends
  code to other model providers, and Context7 sends queries to a hosted service.

## 17 free UI/UX design repos

A post listing 17 free GitHub repos as a UI/UX design studio ("concept → prototype → assemble →
animate → validate → launch"). Six are tools and are in the kit: **23** UI UX Pro Max was already
here, and **110–114** are added. The other eleven are libraries you add to one React project, not
tools to install. `./install.sh --show uiux17` prints the six.

<!-- list:uiux17:start -->
| Post # | Catalog # | Name | Repo | Tokens/session | Install test |
|---|---|---|---|---|---|
| 1 | [23](#status) | UI UX Pro Max | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | ~711 | pass |
| 2 | [110](#status) | Penpot | [penpot/penpot](https://github.com/penpot/penpot) | n/a | pass |
| 3 | [111](#status) | shadcn/ui | [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | n/a | pass |
| 15 | [112](#status) | Storybook | [storybookjs/storybook](https://github.com/storybookjs/storybook) | n/a | pass |
| 16 | [113](#status) | axe-core | [dequelabs/axe-core](https://github.com/dequelabs/axe-core) | n/a | pass |
| 17 | [114](#status) | Playwright | [microsoft/playwright](https://github.com/microsoft/playwright) | n/a | pass |
<!-- list:uiux17:end -->

| Post # | Repo | Why it isn't a kit item |
|---|---|---|
| 4 | radix-ui/primitives | Comes with **111** shadcn/ui, which builds on it. |
| 5 | tailwindlabs/tailwindcss | Comes with shadcn/ui and BoardUI (**109**). |
| 6 | lucide-icons/lucide | shadcn/ui's default icon set. |
| 7 | motiondivision/motion | A project dependency for animation; add it when a project needs it. |
| 8 | magicuidesign/magicui | Animated components installed with the shadcn CLI, per component. |
| 9 | floating-ui/floating-ui | Positioning engine underneath most tooltip and popover components. |
| 10 | dip/cmdk | shadcn/ui's Command component wraps it. |
| 11 | emilkowalski/sonner | shadcn/ui's toast component wraps it. |
| 12 | davidjerleke/embla-carousel | shadcn/ui's Carousel wraps it. |
| 13 | clauderic/dnd-kit | A project dependency for drag and drop. |
| 14 | recharts/recharts | shadcn/ui's Chart and BoardUI's chart cards are built on it. |

**The advice this kit adds:** the "no Figma" claim holds for building and testing UI in code, with
Penpot for mockups; a design team still needs a shared design tool, which Penpot can be.

Before using them at work:

- **110** Penpot: run it yourself (the kit's command turns off its default telemetry and keeps it on
  localhost). design.penpot.app keeps your files on Penpot's servers. Change `PENPOT_SECRET_KEY`
  before anyone else uses your instance, and with MCP connected start with read-only requests.
- **112** Storybook sends anonymous telemetry unless `STORYBOOK_DISABLE_TELEMETRY=1`; the kit's
  command sets it for setup.
- **111** shadcn/ui and **109** BoardUI both copy components into your repo as source; pick one per
  project.

## Skills built here

This repo is also a Claude Code plugin marketplace with twelve plugins of its own:

```bash
claude plugin marketplace add venkatesanps/top30ongithub
claude plugin install top30-data@top30ongithub    # Oracle → Snowflake, cost and query tuning, a Snowflake DE agent team, pipeline triage, any-warehouse project setup
claude plugin install top30-ops@top30ongithub     # Datadog app investigator
claude plugin install top30-coach@top30ongithub   # skill-trial: adopt one skill at a time
claude plugin install top30-agents@top30ongithub  # pattern picker, loops, graphs, /goal writer + goal gate, /batch scout, session doctor, setup audit, think-through, instincts, prompt clinic, papercut, skill evals, brief + memory
claude plugin install top30-ui@top30ongithub      # components, registry, reviewer, motion checks, DESIGN.md, 3D sunburst, motion forensics, artifact apps, stepped explainers
claude plugin install top30-private@top30ongithub # egress gate + private Claude-Mem and ECC setups
claude plugin install top30-wensity@top30ongithub # dashboards and sites on Wensity UI: data → dashboard plan, theme check, scout/builder/QA agents
claude plugin install top30-sparring@top30ongithub # mentor, devil's advocate, A-vs-B, conversation rehearsal, AI-or-not + a decision log
claude plugin install top30-motion@top30ongithub  # animation: explainer videos, stack picker, beat cues, word captions, licensed sound, ship + check
claude plugin install top30-duet@top30ongithub    # your own Claude Duet: chief-of-staff folder, morning brief, permission audit, schedules
claude plugin install top30-learn@top30ongithub   # /mindmap, /sketchnotes, /flashcards, /educationalcomics, explainer figures, cheat-sheet posters, socratic-tutor + study-pack, figure and cheat-sheet agents
claude plugin install top30-aieng@top30ongithub   # LLM judge calibration, RAG eval, context/cache audit, agent memory lint, fine-tuning planner, ML leakage + drift, MCP server lint
claude plugin install top30-trading@top30ongithub # paper-only trading desk: risk wall, backtest gates, paper engine, guard hook (no order code; not financial advice)
claude plugin install top30-finance@top30ongithub # 2027 paycheck tax planner and a 13-week cash forecast: 401(k)/HSA per paycheck, wage base, Roth rules (no network; not tax advice)
```

| Plugin | Skill / agent | What it does | Always-on cost |
|---|---|---|---|
| `top30-data` | `oracle-to-snowflake` | Translates Oracle SQL with SQLGlot (`ora2sf.py`) and flags what a translator can't know: ROWNUM, `''` vs NULL, `NUMBER` losing decimals, SYSDATE timezone, date arithmetic, db links, triggers, packages, row-by-row loops. Keeps PL/SQL for a set-based rewrite, writes a per-file effort report, and `--fail-on error` blocks merges in CI. Tests: `tests/ora2sf/`. | ~150 |
| `top30-data` | `snowflake-cost-investigator` | Read-only `ACCOUNT_USAGE` queries (`sf_cost.py`) run through your MCP, CLI, a named connector connection or Snowsight exports, then a report: idle and never-suspending warehouses, costliest query patterns, remote spill, full partition scans, queuing, serverless share and storage kept only for time travel, each with the fix and the credits behind it. Hides literals in query text. Tests: `tests/sf_cost/`. | ~160 |
| `top30-data` | `snowflake-query-advisor` | Turns a query or `.sql` file (multi-statement, `$$` bodies, binds, dbt/Jinja) into an explain-style operator tree (scans with their columns and pushed-down filters, joins, aggregates, windows, sorts) and ranked fixes with rewrites: functions on filtered columns that block pruning, cartesian, OR and non-equality joins, NOT IN, SELECT *, correlated subqueries, MERGE target scans, UPDATE without WHERE, result-cache blockers. `sf_query_advisor.py queries` prints the read-only `EXPLAIN USING JSON` and metadata statements to run; feeding back EXPLAIN, `GET_QUERY_OPERATOR_STATS` and `QUERY_HISTORY` exports adds real pruning, spill, exploding joins and queueing; `QUERY_ATTRIBUTION_HISTORY` adds the credits Snowflake attributed to the run and to every run of the same query shape (otherwise a Gen1 rate × time estimate, Gen2 with `--generation 2`); `INFORMATION_SCHEMA.COLUMNS` adds type checks on joins and filters, checked date rewrites and `SELECT *` expanded to real columns. Each finding has a confidence and each rewrite says whether it was type checked. Runs as a pre-commit hook or GitHub check (`--changed-only`, `--brief`, `--fail-on`, SARIF), with a `.sf-advisor.toml` config and `-- sf-advisor: disable=rule` comments. Never connects or runs your SQL. Checked on TPC-H, TPC-DS and two Fivetran dbt packages. Tests: `tests/sf_query_advisor/`. | ~170 |
| `top30-data` | `snowflake-de-team` + `sf-researcher`, `sf-drafter`, `sf-critic`, `sf-refiner` (agents) | A four-role data-engineering team for Snowflake, adapted from a "first AI team" post: `de_team.py route` sends each request to triage, cost, tune, migrate, build, a four-lens parallel review (security, correctness, performance, style) or research, or asks when it's unclear. The researcher is read-only and reports `Finding → Source → Confidence`; the drafter writes files only; the critic runs in its own context on the other model (opus vs sonnet), rates problems Critical/Major/Minor and suggests no fixes; the refiner answers every Critical and Major by id. Files in a run folder are the handoff (`context.md` shared by all). `gate` blocks writes outside dev databases, unqualified targets, GRANTs, account/warehouse changes, ACCOUNTADMIN and DELETE/UPDATE without WHERE, and runs as a PreToolUse hook on `snow sql` and Snowflake MCP calls; `verify` checks every stage and says what's next. Reuses the cost, query-advisor, Oracle and triage tools above. Tests: `tests/sf_de_team/`. | ~180 skill + ~60 per agent (est.) |
| `top30-data` | `pipeline-failure-triage` (agent) | Read-only subagent for a failed or slow Airflow, dbt, Snowflake task, Glue or refiner run: first real error, what changed, root cause, smallest safe fix, whether a re-run is safe, and the test that would have caught it. | ~160 |
| `top30-data` | `de-project-setup` | From Aiswarya Venkit's "10 videos to learn Claude for Data Engineering" post, for any warehouse. `de_setup.py detect` finds the warehouse (profiles.yml, dependencies, `databricks.yml`, SQL dialect hints), dbt, Airflow/Dagster/Prefect, pytest and sqlfluff. `init` writes a CLAUDE.md under 100 lines with the real commands (`dbt build --select <model>+`, `airflow dags test`, `databricks bundle validate -t dev`) and a dev-only rule; a read-only `.mcp.json` (Snowflake-Labs MCP with SELECT-only config, MCP Toolbox for BigQuery/Postgres/Redshift/DuckDB, Databricks managed MCP, dbt MCP) with every secret as `${VAR}`; deny rules for prod targets and credentials; and `/de-new-model`, `/de-debug-run`, `/de-document` project skills. Never overwrites, merges JSON. `check` fails on literal secrets in `profiles.yml` or `.mcp.json` and an unignored `.env`, and warns on missing prod rules, undocumented models and no key tests. `path` maps the post's videos to a learning order. Tests: `tests/de_setup/`. | ~190 (est.) |
| `top30-data` | `warehouse-explorer` (agent) | Read-only map of the tables a task touches, through the warehouse MCP: row counts, grain and keys, freshness, orphan and fan-out checks on joins, dbt models vs. physical tables. Aggregates only, no row dumps or personal columns; writes `docs/data-map.md`. | ~150 (est.) |
| `top30-data` | `kafka-design-check` | From a five-sheet Apache Kafka system design series, with defaults checked against the Kafka 4.4 reference. `kafka_kit.py lint` reads producer, consumer and topic configs (`.properties` or JSON) and flags what loses, duplicates or reorders records or stalls a group: `acks=0/1`, idempotence switched off silently by a conflicting setting (or on with conflicts, which won't start), `delivery.timeout.ms` below linger plus request timeout, auto-commit, `auto.offset.reset=latest`, heartbeat vs session timeout, eager-only assignors, a poll budget (`--ms-per-record`) over `max.poll.interval.ms`, replication factor 1 or 2, `min.insync.replicas` of 1 or equal to RF, unclean election, short or unbounded retention, compaction without keys, `min.insync.replicas` that `acks=1` ignores, plaintext secrets (never printed) and no TLS. `--client librdkafka` checks against librdkafka's defaults (Python `confluent-kafka`, Go, .NET: idempotence off, CRC-32 key hashing that differs from Java's murmur2, eager assignors); `--client other` assumes nothing for kafkajs or Sarama. `size` turns rate, record size, RF, retention, peak and groups into msg/s, storage, network, and consumers and partitions needed. Never connects to a cluster. Tests: `tests/kafka_check/`. | ~170 (est.) |
| `top30-data` | `kafka-reviewer` (agent) | Read-only review of Kafka client code: lints the configs it finds, then reads the poll loop and producer calls for commit-before-processing, side effects without an idempotency key, poll budgets, retries with no dead-letter topic, shared consumers across threads, ignored send errors, missing flush, hot or null keys, transactions and where exactly-once stops. No cluster commands, secrets never repeated. | ~130 (est.) |
| `top30-ops` | `datadog-app-investigator` | Signs in through Datadog's official plugin (OAuth) and collects one service's error logs, slow and failing endpoints, alerting monitors, SLOs, deploys, incidents and error-tracking issues into an investigation report. Read-only, masks personal data. Has a key-based fallback script (`dd_collect.py`) and a test suite (`tests/datadog/`). Install with item **57**. | ~455 + ~94 |
| `top30-coach` | `skill-trial` | The "don't install all of them tonight" rule as a skill: one skill for a week on real work, log minutes saved (`trial.py`), then keep, extend or drop on evidence, and get the next three for your role from `catalog.json`. Tests: `tests/skill_trial/`. | ~150 |
| `top30-agents` | `agent-pattern-picker` | From Rahul's "15 AI Agent Design Patterns" post: picks the smallest pattern that fits the task's kind of uncertainty, or says no agent is needed. `pattern_kit.py pick` takes yes/no flags (tool choice at runtime, unknown path, plan to approve, request types, measurable quality, independent parts, no right answer, events, risk) and returns the pattern, how it breaks, how to build it in Claude Code, and wrappers (risk adds custom logic and a human step). `scaffold` writes a design file per pattern; `audit` checks it against each pattern's breaking point (loops with no cap or check, ReAct with no step cap, self-scored refinement, critics sharing the writer's context, "parallel" branches that depend on each other, coordinators with no fallback, human steps with no reviewer, timeout or durable state, stale plans, reflexion with no lessons file, vague event triggers) and the post's ten production rules (tool descriptions as contracts, budgets, traces, irreversible tools gated by code or a person, failure-case evals). Also gives Anthropic's workflow name for each pattern (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer; `scaffold routing` works) and a model tier per role as `haiku`/`sonnet`/`opus` aliases, with code for gates and exit checks; `references/claude-workflow-cards.md` maps an eight-card Claude agent patterns series (including the harness and evals) onto the kit, with corrections. Corrections to the post in the skill. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/pattern_kit/`. | ~190 (est.) |
| `top30-agents` | `pattern-reviewer` (agent) | Read-only architecture review of an existing agent system: which pattern the code really implements (vs. what it's called), whether a smaller one would do, `file:line` findings from the audit plus what the audit can't see (budgets configured but not enforced, "checks" that are another model call). | ~140 (est.) |
| `top30-agents` | `code-reviewer` (agent) | Read-only code review of a diff, branch or named files through one lens: full (quality, bugs, performance), bugs, security and performance, refactor, testability, or docs. Works out the language and framework from the repo, reads callers and tests before calling something a bug, cites `file:line` with severity (critical to low) and confidence (confirmed, likely, question), caps at 10 findings, never repeats a secret and sends nothing outside the machine. Rewritten from Neo Kim's seven code review prompt cards. Tests: `tests/code_reviewer/`. | ~120 (est.) |
| `top30-agents` | `agent-graph-designer` | Turns a pipeline described in prose into a checked graph: a four-line contract per step, arrows that must name the variable they carry (the rest are cut so steps run in parallel), model vs code per step, a real check per step, bounded loops, failure handling and human gates placed by how hard a mistake is to undo. `graph_check.py` reports parallel waves, minutes in a line vs. as a graph, and a Mermaid diagram. Tests: `tests/graph_check/`. | ~150 |
| `top30-agents` | `agent-loop` | `agent_loop.py` runs Claude Code headless in a loop you don't watch. `repair` fixes one scoped unit until a command exits 0, with a round limit, a budget, memory of past attempts, out-of-scope edit detection, early escalation when two rounds fail the same way, and a rules file of lessons learned. `hunt` finds things round by round and stops after two rounds with nothing new, remembering rejected findings too. Tests: `tests/agent_loop/` with a fake agent. | ~140 |
| `top30-agents` | `goal-writer` + goal gate (hook) | `goal_lint.py` scores a `/goal` condition (stated check, measurable end state, constraints, bound, no self-judged or irreversible steps) and has recipes for pytest, dbt, sqlfluff, `ora2sf`, reconciliation and mypy. Goal gate is a Stop hook that runs a real command and keeps Claude working until it exits 0, with a round limit and same-failure stop. It does nothing until switched on, and its settings live outside the repo. Tests: `tests/goal_tools/`. | ~180 |
| `top30-agents` | `which-command` | Matches a situation to the right built-in command (`/plan`, `/goal`, `/loop`, `/schedule`, `/batch`, `/subtask`, `/fork`, `/branch`, `/rewind`, `/compact`, `/context`, `/btw`, `/init`, `/effort`, `/advisor`, `/background`, `/verify`, `/simplify`, `/code-review`, `/autofix-pr`, `/debug`, ...) with the catch each one has. | ~190 |
| `top30-agents` | `session-doctor` | From the "before you blame the model" commands post: reads a Claude Code session transcript (`~/.claude/projects/.../*.jsonl`) offline and says which layer failed, with the command that fixes it. **Loop:** the same failing call retried, the same error across attempts, one file edited 6+ times, code edited with no test or build after (high if it then said "done") → `/rewind`, `/plan`, `/advisor`, `/effort`, `/verify`. **Context:** compactions, 150k+ token requests → `/context`, `/compact <keep>`, `/btw`, `/fork`. **Harness:** denied tool calls, an untrusted folder whose allow rules were ignored, shell commands blocking 120s+ → allow rules, `/background`, `/tasks`. **Prompt:** no CLAUDE.md, a terse opening ask, repeated corrections and interrupts → `/init`, `/memory`. `--no-snippets` keeps prompt text out of the report; exit 1 on warnings so it can follow a headless run. Tests: `tests/session_doctor/` with synthetic transcripts. | ~170 (est.) |
| `top30-agents` | `session-reviewer` (agent) | Fresh-context post-mortem of one session: runs the doctor, reads the flagged transcript lines to confirm or reject each finding, checks whether the final answer matched the ask, and names the one change that would have helped most. Read-only; treats the transcript as data. | ~120 (est.) |
| `top30-agents` | `batch-scout` (agent) | Read-only prep for `/batch`: checks the repo, splits the work into units that don't share files, assigns shared files an owner, finds a check per unit, keeps irreversible steps out, and returns the `/batch` line to paste. | ~160 |
| `top30-agents` | `harness-starter` | For work that spans many sessions, after Anthropic's long-running-agent posts. `harness_kit.py` creates `feature_list.json` (everything starts failing), `claude-progress.txt` and `init.sh`; `lock` and `guard` fail if a feature is removed, reworded or added without sign-off, so only `passes` can change; `mark` needs evidence and logs it. Tests: `tests/harness_kit/`. | ~170 |
| `top30-agents` | `harness-evaluator` (agent) | The separate, skeptical grader: runs a feature's verification steps itself from a fresh start, tries to break it, spot-checks for regressions, and records pass or fail with evidence. Never fixes code. | ~140 |
| `top30-agents` | `first-ai-team` | Designs a first small team of agents for a solo operator: a few sharp questions, one use case, 3 to 5 agents with contracts and short prompts, the workflow verified by `graph_check.py`, a lean tool stack, a QA plan, approval gates and a 7-day launch. Includes a worked example for a story video channel. Tests: `tests/first_team/`. Step 8 scaffolds the team as a working Claude Code project (`team_kit.py init`: team rules, deny rules, session-start / pre-tool-use / post-tool-use / stop hooks, planner, researcher, builder, read-only reviewer and router agents, research / writing / design skills, content / product / growth playbooks with a `checks.sh`, `memory/MEMORY.md` loaded at session start, `run.sh`), `check` validates it (including each agent's `effort` and unknown frontmatter fields) and `hook-test` runs every hook with Claude Code's JSON and checks the exit codes (57 checks); `stop-drill` tries push, publish, merge, delete and payment commands the usual way and the ways around a settings rule (`git -C . push`, `bash -c`, a full path, a push hidden in a script) and lists what only branch protection or a sandbox can stop. The gate holds a reviewer whose tools can't edit to read-only Bash commands, and `playbooks/task.md` takes any one job in four lines (Goal, Look at, Done when, Never). Step 9 keeps the person in control: an approval gate (`gate.py`: anything matching `approvals/gated.txt` runs only after a request in a fixed format and the person's `./approve.sh REQ-n`, once; agents can't approve themselves; every decision logged), a dry run on ten past tasks (`./run.sh test` stops every outgoing action; `tools/scorecard.py` scores each agent 0-2, names the weakest, says GO / FIX / NOT READY, and keeps or reverts a later change against a saved baseline) and a weekly review (a weekly-coach agent reads `tools/digest.py`, including five numbers against last week, and proposes at most three fixes and one line to delete, applied only with a yes and logged in `memory/changes.md`); the researcher marks gaps NOT VERIFIED, the builder writes from `memory/voice.md`, and the reviewer runs four fixed checks (facts, done, voice, risk) for at most three rounds. Step 10, the `bank-data` profile (`init --profile bank-data`), scaffolds an enterprise data engineering and insights team for a bank: nine agents (discovery with column lineage, planner, test-engineer, data-engineer, insights-analyst, reconciler, read-only reviewer and risk-reviewer, documenter), a control policy, one fail-closed hook program with a hash-chained audit trail, kill switch, change-ID gate, segregation of duties, production and data-movement blocks, a data scanner, evidence packs with maker-checker approvals and a pull-request gate; ten skills (SSIS to Spark, streaming parity, warehouse cost, card-acquiring domain among them), seven playbooks, `--stack gcp-spark|aws-snowflake` and `--domain card-acquiring` presets, and field notes from 20+ years of card-acquiring data engineering; `hook-test` checks 88 decisions, `audit-verify` and `evidence` close the loop. Guide: `playbooks/first-ai-team-guide.md`. Tests: `tests/first_team_kit/`. | ~160 |
| `top30-agents` | `agent-card` | Turns a pasted agent prompt (a "card" with a job, steps, rules, a schedule, connections and an "asks you first" line) into an agent that runs ([guide](guide/20-agents/)). `card.py lint` finds what pasting won't deliver: a schedule that's only text, "since your last run" with no memory, "asks first" with nothing enforcing it, arithmetic in the chat, a checker in the same session, untrusted text with no injection rule, facts with no source rule, cold email without an opt-out and address, loops with no limit. `card.py build` writes the card word for word plus only the missing rules, a run log, the least access per connection, the schedule as cron with three ways to set it up (including the warning that tasks Claude creates may start in Auto), a headless `.claude/settings.json` with no Bash, and a separate-session checker. Tests: `tests/agent_card/`. | ~120 (est.) |
| `top30-agents` | `software-factory` | Runs coding agents as a four-station line ([guide](guide/software-factory/)). `new.sh` gives each job its own worktree from origin/main (not a stale local main), refuses duplicate or unsafe names and copies `.env.test`, never `.env`. `prove.sh` requires the new test to fail on the old code for the right reason (a failed check, not an import error or no tests), pass on the new and leave the suite green, with logs in a temp folder. `risk.py` sorts a change low, medium or high and fails closed: empty or unreadable diffs, over 400 lines, moved, renamed or weakened tests, agent rules and CI, test setup, dependencies, submodule pointers, symlinks, file modes and sensitive path parts are high. `templates/risk-label.yml` labels every pull request in CI with the base branch's copy of the sorter (`pull_request`, no pull request code runs). `loop.py` stops on the same failing tests twice, whatever the run time; `score.py` gives cost per merged change counting thrown-away tries. Tests: `tests/software_factory/`. | ~130 (est.) |
| `top30-agents` | `agent-setup-audit` | From Rahul's "30 Core Agentic Engineering Concepts" post (20 in the post): `setup_audit.py audit` checks a repo's setup by layer. **Config:** CLAUDE.md over 100/200 lines, generic advice, npm named while the lockfile is pnpm/yarn/bun, no test command, always-loaded tokens, skills with no or vague descriptions. **Capability:** `.mcp.json` plain http, literal tokens, unpinned `npx`; MEMORY.md size. **Guardrails:** `bypassPermissions`, `Bash(*)`, deny list missing secrets/`rm -rf`/force push/`curl`, no sandbox, no Bash hook, no pre-commit secrets check. **Observability:** CI that runs no tests. **Subagents:** `setup_audit.py agents <files or folder>` vets agent files before you install them: no `tools` line (inherits everything), a reviewer that can edit, web tools beside Write or Bash, a model pinned to a version id, "MUST BE USED"/"PROACTIVELY", over 500 lines, and what the descriptions cost every session ([audit of a 15-agent pack](guide/agent-starter-pack/)). `--untrusted` checks a cloned repo before you trust it: hidden Unicode, injection phrases in any rules file, hook commands, `apiKeyHelper`, redirected `ANTHROPIC_BASE_URL`, auto-approved MCP servers. `guard` is a PreToolUse Bash hook: blocks `curl\|sh`, `rm -rf ~`, force push to main, reading `.env`/keys, homoglyph and invisible characters; asks on `sudo`, global installs, `reset --hard`. Corrections to the post in the skill. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/setup_audit/`. | ~200 (est.) |
| `top30-agents` | `long-session-setup` | From Anthropic's "Rethinking Claude Code best practices" (2026-12-16), checked against the Claude Code docs ([playbook](playbooks/long-running-sessions.md)). `longrun.py audit` scores a repo on ten points for unattended sessions: lean CLAUDE.md (all caps, effort words, folder tours, no test command), allow rules that skip the auto-mode classifier and `autoMode` lists without `"$defaults"`, Read deny rules for ignored secret files, Bash deny rules for commands that lose work or merge, Edit rules protecting the hook, settings, check.sh and acceptance tests, strict sandbox settings, a Stop hook that exits 2 with a retry cap, CI that runs check.sh with no `if:`, CODEOWNERS over what decides "done", and a REVIEW.md nit cap. `hard-rules` sorts never/always/must lines into deny rule, hook/CI or judgment; `init --write` adds original templates (on-stop.sh, check.sh, verify skill, CODEOWNERS, CI workflow, REVIEW.md, prompt.txt) without overwriting; `hook-test` clones HEAD and proves the hook exits 0, then 2 with the failure on stderr, then gives up. Tests: `tests/long_session/`. | ~230 (est.) |
| `top30-agents` | `config-trust-reviewer` (agent) | Read-only review of a cloned repo's agent config before trusting the folder: runs the audit with `--untrusted`, reads every hook, helper and MCP command it points to, and returns trust / trust after removing X / don't open, with `file:line` evidence. Never runs anything from the repo. | ~130 (est.) |
| `top30-agents` | `think-through` | Inspired by [s0md3v/overthink](https://github.com/s0md3v/overthink) (original text): deliberate reasoning for hard prompts. `think.py route` picks a depth (skip, quick, standard, deep; stakes words like prod, security, migrate force deep) and a chain of modes: **frame** (real goal, hard vs assumed constraints), **widen** (3+ structurally different options), **diagnose** (competing causes, discriminating check), **check** (claims verified outside your head, tagged), **fresh** (versions, prices, APIs looked up, not remembered), **weigh** (weighted criteria, critical fails), **commit** (choice, tradeoff, what would flip it), **taste** (point of view before judging form), **pushback** (test the premise you're about to accept), **integrate**. `template` prints a ledger; `lint` fails a ledger with one option, one hypothesis, untagged checks, unchecked fresh facts, no choice or no pushback verdict, and warns on hedges and missing carry-forward lines. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/think_through/`. | ~160 (est.) |
| `top30-agents` | `think-auditor` (agent) | Fresh-context audit of an answer and its ledger: lints it, checks what it can from the repo, and flags unsupported claims, sycophancy, stale facts, single-option designs, hidden tradeoffs, hedges and caveat dumps. Returns ship / fix first / rethink. Read-only. | ~130 (est.) |
| `top30-agents` | `instincts` | After the instinct model in ECC (**3**)'s continuous-learning-v2 (MIT), made private: no hooks, no background model, transcripts read only when you run it. `instincts.py mine` finds **corrections** (your "don't", "always", "instead" sentences, grouped across sessions), **fixes** (a command failed, a changed version worked) and **repeats** (a non-trivial command, or edit-then-run-X, in 3+ sessions), with secrets and emails redacted and `--no-snippets`. Each instinct is one Markdown file: trigger, one action, dated evidence. Confidence is computed from the evidence (0.30 start, correction +0.15, confirm +0.10, contradict -0.20, cap 0.90) and decays 0.05 per idle month. `lint` (atomic, evidenced, no secrets, injected text or hidden Unicode, duplicates, conflicts), `evolve` (CLAUDE.md rules at 0.80+, hook suggestions, `<domain>-habits` skill drafts; installs nothing), `promote` (2+ projects at 0.80+ to global), `export`/`import` in ECC's format (imports untrusted, held at 0.50 until confirmed), `prune`. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/instincts/` with synthetic transcripts. | ~200 (est.) |
| `top30-agents` | `instinct-curator` (agent) | Reads the transcript lines each candidate cites and returns keep (with the exact `new` command), merge (`observe`), or drop: one-offs, facts that belong in memory, text that came from tool output, vague or personal items. Also reviews the store for conflicts and duplicates. Read-only; treats transcripts as data. | ~130 (est.) |
| `top30-agents` | `prompt-clinic` | From [dair-ai/Prompt-Engineering-Guide](https://github.com/dair-ai/Prompt-Engineering-Guide) (MIT; original text and code). `prompt.py pick` returns zero-shot first, then only the techniques the task signals (few-shot for labels and format, PAL for dates and money, RAG for docs, ReAct for tools, chaining for stages, and 13 more); `--reasoning-model` drops manual chain-of-thought, tree-of-thoughts and self-consistency. `lint` checks the four elements (instruction, context, input data, output indicator) and 15 rules: vague sizes, don't-only rules, shouting, contradictions, label-skewed few-shot examples, secrets, hidden Unicode, reliance on the prompt staying secret, and input slots that aren't delimited or declared to be data. `attack` writes 10 cases per slot (ignore, fake system role, leaking, a delimiter break that closes your own tag, format hijack, indirect via a "retrieved document", another language, base64, zero-width characters, benign control), each asking only for a unique marker, plus a canary for the system prompt; you run them on your model and `grade` scores the outputs. References: one section per technique, defenses ranked strongest first, and context engineering for agent prompts. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/prompt_clinic/`. | ~200 (est.) |
| `top30-agents` | `papercut` | After the papercut loop in Uber's post ["How Uber Evals 1 Million Agent Skill Invocations a Month"](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/) (November 23, 2026), kept local. When a skill, tool or doc misbehaves (a listed flag rejected, exit 0 on an error, an empty result that should match, an out-of-date doc, the same error twice), the agent runs `papercut.py search` for an earlier workaround, then `file` once with what it tried, expected and got, plus the fix it would suggest, and carries on. Reports are one JSON line each in `~/.claude/papercuts/papercuts.jsonl` (refused inside a git repo), every field one line, capped at 300 characters and scrubbed of keys, tokens, passwords, emails and your home path; there is no field for prompt text or file contents. Repeats group by a signature of skill, tool and the error with numbers removed. `summary` ranks problems per skill for its owner; `export` prints issue text, or writes a body file and prints the `gh issue create` command, and never posts. Add the one CLAUDE.md line in the SKILL.md to make filing a habit. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/papercut/`. | ~200 (est.) |
| `top30-agents` | `skill-evals` | From Greg Isenberg's "How to get dangerously good with AI agents" (December 3, 2026) and a blinded-ablation prompt shared with it: judge instructions and skills by real cases, not by feel. `evals.py inventory` lists every agent-facing file (CLAUDE.md and its `@imports`, AGENTS.md, cursor rules, skills, references, subagents) with its size, how it loads and its rule-like lines, and totals what loads every session. Cases come from runs you corrected, each with pass/fail checks (`contains`, `not_contains`, `regex`, `max_words`, or a `command` that tests what the agent built). `lock` pre-registers the cases and a prune rule before any result exists; `run` refuses if either changed, runs every case three times in a fresh copy of the folder, and refuses a model runner (`claude`, `codex`, `gemini` ...) without `--approved`. `compare` gives the scorecard and the locked verdict: before/after (keep only if nothing got worse) or ablation (the smallest text set wins unless a larger one beats it by the margin), with which cases each extra text helped or hurt. `blind` shuffles outputs for a separate judge with names and SHAs removed, and `--human 10` picks labels for you to grade so `agree` can check the judge against you (agreement, kappa, every disagreement; refuses a judge that never fails anything). With a stream-json runner every replicate records its tokens and turns; the scorecard shows both, and in before/after mode a tied score that costs over 25% more tokens is reverted. A cases file with `"holdout": true` is the hidden set: it and its results are refused inside the agent's folder, it runs at most twice per set of hidden cases, and it's never mixed with tuning runs; `lint` wants about a third of cases marked `"hard"`. `loop-start`/`loop-step` run the overnight improve loop from the video (after Karpathy's autoresearch): only the named skill file may change (every other file is hashed each round), a round is kept only if the median rose and otherwise the best version is put back, and it stops at 20 rounds, 95% or a time cap, then points to the hidden cases. `opened` reads stream-json transcripts for which instruction files and skills were actually used. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/skill_evals/` (a stand-in runner; no model calls). | ~235 (est.) |
| `top30-agents` | `brief-and-memory` | The other half of the same article: a memory folder so sessions stop starting from zero, and briefs written like a new hire's first assignment. `memory_kit.py init` writes AGENTS.md (judgment calls only; anything a check can enforce becomes a check), `memory/me.md` and `memory/voice.md` (git-ignored), and a CLAUDE.md that pulls them in with `@imports`, because Claude Code reads CLAUDE.md, not AGENTS.md; `init ~/.claude` makes personal memory every project loads; `--full` adds `facts.md`, `decisions.md`, `inbox.md`, `taste.md`, `people/` and `projects/`, git-ignored and pointed to by path from me.md so they load only when needed. `interview` prints a prompt that has the agent ask up to 25 questions and draft the files. `check` totals the tokens loaded every session (warns over 2,000 or past 100 lines a file), warns when an on-demand file is @imported, and fails on broken `@imports`, secrets (on-demand files too), and personal files or folders committed or not git-ignored. `brief` lints a brief for goal, context, a checkable done, avoid, check your work and "ask me questions first", and flags vague words. The SKILL.md routes each correction to the brief, memory, a skill or an eval case. Claude app zip in `plugins/top30-agents/claude-ai/`. Tests: `tests/brief_memory/`. | ~215 (est.) |
| `top30-agents` | `prompt-reviewer` (agent) | Fresh-context review of a prompt before it ships: runs the linter, traces where each slot's value comes from, reads the prompt as the model (can the task be stated in one sentence? is the output contract exact?) and as an attacker (can untrusted text close the delimiter, claim to be the system, or reach a tool or secret guarded only by wording?). Ranked findings with replacement text. Read-only; never calls a model. | ~130 (est.) |
| `top30-ui` | `component-registry` | EasyUI's registry pipeline, reverse-engineered for any repo. `registry_kit.py` scaffolds components (meta + test), builds a shadcn `registry.json` from imports (followed all the way down), validates it against the code, audits accessibility and reduced motion, and writes `llms.txt`. Rebuilds EasyUI's own 132 items with matching dependencies and metadata. Tests: `tests/registry_kit/`. | ~160 |
| `top30-ui` | `motion-component-builder` | The standard behind those components: shared spring tokens (template adapted from EasyUI, MIT notice kept), every state designed, real elements, focus-visible rings, reduced motion, transform/opacity only, metadata and a test per component. | ~180 |
| `top30-ui` | `ui-reverse-engineer` (agent) | Point it at a live component, recording or open-source code: it writes a behavior spec (anatomy, states, motion, keyboard, screen reader), rebuilds an original in your stack, and packages it for your registry. Copies behavior, not code or branding, unless the license allows and the notice is kept. | ~130 |
| `top30-ui` | `motion-forensics` | Diagnoses how a site's motion is really built before anyone tries to copy it. `motion_probe.js` runs in the page (or `probe_page.py` in headless Chromium) and `motion_report.py` names the architecture (procedural canvas, WebGL, library timelines, smooth scroll, CSS keyframes, scroll-driven CSS, Lottie, video), why DOM copying fails, and the numbers to reuse. Ships `scroll-scene.js`, a dependency-free engine for scroll-driven canvas scenes, with a demo. Built from zeromark.io, whose motion is ~2,150 lines of hand-written Canvas 2D. Tests: `tests/motion_forensics/`. | ~180 |
| `top30-ui` | `site-study` | Learns a site's design language without taking its brand. `design_probe.js` runs in the page and reads its tokens, type scale, eyebrow labels, buttons, pills, cards, grids, breakpoints and easings; `study_report.py brief` writes a design brief and a neutral `tokens.css` (with `--accent` for your own colour) and lists what to leave out; `study_report.py lint` fails a rebuilt page that carries the source's brand words, asset hosts, licensed fonts, class prefixes, keyframe names or text. The **site-cloner** agent picks the mode: the AI Website Cloner Template (**115**) for a site you own, this skill for anyone else's. Worked example: [`examples/site-study-zeromark/`](examples/site-study-zeromark/) and the [field guide home page](guide/home/) built from it. Tests: `tests/site_study/`. | ~150 |
| `top30-ui` | `motion-detective` (agent) | Probes a live page, explains why earlier reverse-engineering failed, writes a motion spec, rebuilds an original with the matching technique, and proves it with side-by-side scroll strips. | ~170 |
| `top30-ui` | `motion-budget` | Checks that interface motion is fast. `motion_budget.py lint` flags one-shot animations over a time budget (300 ms by default) in Motion, Tailwind and CSS, springs whose computed settle time is too long, ease-in, uncapped stagger and Recharts' 1500 ms default; loops are exempt. `spring` gives a spring's settle time and the fix. The rule is from Amicro's design system (item **82**). `motion-component-builder` also gains a `use-feedback.ts` hook for vibration and optional sound cues. Tests: `tests/motion_budget/`. | ~110 |
| `top30-ui` | `motion-perf` | Finds animation that is expensive to render. `motion_perf.py lint` flags layout properties animated (`width`, `height`, `left`, `margin`... in Motion targets and variants, motion values in `style`, CSS keyframes and transitions, Tailwind `transition-[width]`; louder when it loops), `transition-all`, scroll handlers that write styles or state, `requestAnimationFrame` loops that never stop, layout reads mixed with style writes, animated blur over 8px, and (as notes) permanent `will-change` and mixed animation libraries. `height: "auto"` and Motion's `layout` are allowed. Warnings only: it's a pattern check. From Cult UI's fixing-motion-performance skill (item **83**); on Cult UI's 141 components: 136 warnings in 51 files. Tests: `tests/motion_perf/`. | ~130 |
| `top30-ui` | `design-md` | Writes and enforces a `DESIGN.md` in Google's format (YAML tokens for colors, type, radii, spacing and components, then prose sections in a set order). `design_drift.py draft` reads starting tokens from your CSS and components; `check` catches a missing token block or name, broken `{group.token}` references, sections out of order and low-contrast component colors; `drift` finds code that strays (hex colors off the palette with the nearest token, undeclared fonts, off-scale radii, one-off shadows). Offline; `npx @google/design.md lint` stays the reference. Tests: `tests/design_md/`. | ~140 |
| `top30-ui` | `sunburst-3d` | A tilted, extruded drill-down sunburst for hierarchies (disk usage, budgets, cost breakdowns): rings drawn as slabs seen from an angle, hue by position, hover lifts a slice, click drills in with the children opening to the full circle, the center puck goes back. One dependency-free Canvas 2D module with keyboard, screen-reader table and reduced motion; `dir_to_json.py` scans a folder into its data and `build_standalone.py` makes a one-file page. Reverse-engineered from the hero chart on maczentra.com (its behavior, and its shipped script read for the technique); the code, shading, colors and data were written fresh. Tests: `tests/sunburst_3d/`. | ~130 |
| `top30-ui` | `ui-component-builder` (agent) | Builds one component to the components.build contract Cult UI's agents follow: native props extended, `ref` and `className` passed through, `data-slot` and `data-state`, controlled and uncontrolled, composable parts, `asChild`, accessible. Ships component, demo, registry entry with a description, and docs in the repo's layout, then runs motion-budget, motion-perf and design-md drift on it. DESIGN.md wins. | ~130 |
| `top30-ui` | `ui-component-reviewer` (agent) | Read-only review of components or a whole library: runs the kit's checkers, reads each component against the contract and the DESIGN.md, opens every finding before reporting it, and returns one ranked table (must fix, should fix, consider). Never edits, installs or fetches. | ~120 |
| `top30-ui` | `design-md-keeper` (agent) | Writes a DESIGN.md from the code a project already has (adding a token block above a prose-only one without rewriting it), keeps it current as UI changes, and sorts drift into code mistakes, missing tokens and questions for you. | ~120 |
| `top30-ui` | `artifact-app` | From ClaudeDevs' "Install as app" post and Anthropic's announcement (2026-11-24): artifacts installed as Mac and Windows apps get their own window, connectors, Claude, and with permission notifications, a menu bar or tray item, global shortcuts and always-on-top windows. `appkit.py plan` maps a one-line description to capabilities and the lowest permission tier (default, app permissions, full access) and suggests a file picker over full access. `budget` turns a refresh schedule into Claude requests per day (they count toward plan limits). `lint` checks 20 rules for a page that lives in its own window: a 2-4 word app name, viewport, :root tokens, dark mode, body background, allowed and pinned CDN scripts (a floating version or an iframe can change the app with no new permission prompt), stylesheets, storage in try/catch, guarded runtime calls, notification permission, eval, innerHTML from connector or Claude data, sub-minute polling, error and offline states, secrets, the 16 MB limit and fixed widths. Example: a chargeback deadline tracker (fictional data) that lints clean. Claude app zip in `plugins/top30-ui/claude-ai/`. Tests: `tests/artifact_app/`. | ~190 (est.) |
| `top30-ui` | `app-permission-reviewer` (agent) | Read-only review of an artifact page before installing it or granting a shared app more access: lists every capability with line numbers, the tier it really needs, remote parts, where connector and Claude data gets written, and request volume. Returns install / install with fixes / don't grant X. Never opens or runs the page. | ~130 (est.) |
| `top30-ui` | `stepped-explainer` | After a teardown of Dilum Sanjaya's [Well-Kept Secrets](https://well-kept-secrets.vercel.app/) (December 2026), an 80-lesson cryptography course where each lesson is an animated isometric scene you step through; pattern only, since nothing says its code or art is open (`references/teardown.md` records what ten phone screenshots showed, what's inferred and what wasn't seen). A lesson is a JSON spec: places on an isometric grid in seven shapes (box, slab, cylinder, server, tower, person, building) that can appear at a later step so the scene builds up, links that can be dashed and turn locked or broken (badges on the link), tokens that move, and steps that `add`, `move`, `remove`, `turn`, set `status` or `link`, run `flow` (messages travelling along links), pin short `notes` with a good, warn or bad tone, and show a recap `card` (a scorecard of rows with green, amber or red verdicts, over the scene on wide screens and in the step panel when a phone is sideways). Counter cards count tokens, places or links as a number, "k of n" or yes/no, with a green or red edge and a dash before they apply. `explainer.py lint` checks one idea per step, captions that read alone, a source for any measured number, counters that change, notes and flows on visible things, contrast in light and dark, overlaps and complete translations; `states` prints every step; `build` bakes those resolved states into one self-contained page with a numbered step rail, a sticky "Next: <step>" bar, replay, pause and full-screen buttons, light and dark themes, keyboard, `#step-N` links, reduced motion, a transcript and a compact sideways-phone layout. To study a reference explainer, `scripts/rea_steps.py` writes a [REA](https://github.com/morluto/rea) browser scenario that clicks Next through a lesson at a chosen viewport and turns REA's result into a PNG and the on-screen text for every step (`steps.md`); REA runs on your machine, free. Steps can also carry a `kind` tag (concept, how, example, problem, trade-off, recap), a `short` chip label, a second paragraph, up to two blocks (tip/insight/warning callout, sourced big-number stat, a timeline strip, code), `**bold**` emphasis and a `zoom` that eases the camera onto the focus places; a lesson can list `goals` that tick off in a "You'll learn" card. Example: `examples/replay-duplicates.json`, a loader that crashes, replays events, duplicates rows and is fixed by MERGE, with a Tamil translation. Claude app zip in `plugins/top30-ui/claude-ai/`. Tests: `tests/stepped_explainer/`. December update: 14 illustrated shapes (laptop, phone, cloud, vault, queue, bucket, gateway among them), 118 Lucide icons on label pills and object faces, named colours and a paper theme; `shoot.mjs` screenshots every step at three sizes, fails on colliding or clipped labels, sideways scroll and console errors, and writes contact sheets; `film.mjs` records the lesson as MP4/GIF at 9:16, 1:1 or 16:9. New example: card tokenization. Guide: `playbooks/animated-explainers.md`. | ~200 (est.) |
| `top30-ui` | `visual-course` | After a [REA](https://github.com/morluto/rea) teardown of Dilum Sanjaya's [OS Visualized](https://os-visualized.vercel.app/) (December 2026), a 55-lesson operating-systems course in 10 chapters by the same author as Well-Kept Secrets; ideas only, no license found (`references/teardown.md`). `course.py` turns a `course.json` (chapters of `stepped-explainer` lesson specs, plus an optional folder of `cheatsheet-poster` sheets) into one static site: header with Tutorials and Reference tabs, search over lessons, steps and sheets (Cmd-K), light/dark, a chapter sidebar with progress rings and an overall bar kept in the viewer's browser, each lesson in a two-column scene-and-step-panel layout, `#/lesson/step` links, and the last step's Next opening the next lesson. `lint` runs every lesson's lint and checks files, duplicate IDs and titles, empty chapters, icons, goals and the reference folder. Example: `examples/data-in-motion/` (two chapters, a new lesson using every step extra, three posters). Claude app zip carries the lesson engine. Tests: `tests/visual_course/`. | ~120 (est.) |
| `top30-ui` | `explainer-builder` (agent) | Builds explainer lessons and small courses with `stepped-explainer` after studying a reference the user likes. Unlike `ui-reverse-engineer` (one component) and `site-cloner` (one page's look), it studies a teaching pattern across a lesson, and climbs an evidence ladder instead of stalling on pages that render in JavaScript: REA stepping a real browser (or `site-study`'s probe), then the user's screenshots or a recording, then text only, labelled as such. Never reuses a reference's lesson text, art or colours; checks facts and sources, screenshots each lesson at phone portrait, landscape and desktop, and reports what remains unseen. Now picks the format first (stepped lesson, course, AntV Infographic item 117, html-explainer item 118, or a video), runs `shoot.mjs` until it reports 0 errors and can film the lesson. | ~60 (est.) |
| `top30-ui` | `ui-stack-check` | Checks a React project's UI libraries against dated cards for thirteen of them ([guide](guide/ui-libraries/)). `ui_stack.py check` flags *wrong* (deprecated or renamed packages such as `@base-ui-components/react`, `react-beautiful-dnd` and `popper.js`; code for an older major, like v8 table hooks on TanStack Table 9, removed DayPicker 10 props and Recharts 3's missing `CategoricalChartState`, each only when the installed version is the one that broke it) and *check* (behind the checked version, two libraries for one job, loose ranges, motion or chart accessibility turned off), and points to docs packages ship for agents. `prompt` prints the notes to paste into an agent's prompt; `card` and `list` look libraries up; `--live` asks npm. Offline by default. Tests: `tests/ui_stack_check/`. | ~100 (est.) |
| `top30-private` | egress gate (hook) | Before Bash, Skill, web and connector calls: asks when a command uploads, posts, pushes, publishes, mails or copies to another machine (`curl -d`, `git push`, `gh pr create`, `aws s3 cp`, `scp`, `codex exec`, `ecc ito`, `claude-mem login`...), when a skill sends work to another provider (`astra-review`, `multi-*`, `ito-*`, `social-publisher`, `x-api`, `email-ops`), and when any request carries personal data or secrets (emails, SSNs, Luhn-checked card numbers, phone numbers, cloud keys). Plain downloads and localhost pass. Never blocks, never sends. `TOP30_EGRESS_GATE=off`, an allow list and a PII allow list in `~/.config/top30-private/`. Tests: `tests/private_gate/`. | ~0 (hook) |
| `top30-private` | `claude-mem-private` (agent) + `cmem_private.py` | Installs Claude-Mem (**15**) with no cmem.ai sign-in, then `plan` / `apply` / `audit`: telemetry off (`DO_NOT_TRACK`, `CLAUDE_MEM_TELEMETRY=0`, `telemetry.json`), cloud sync and TeamBrain off, a local Ollama observer with no cloud fallback, screenshots and auto-update off, worker and Chroma on loopback, secret redaction on, work repos excluded. Every key comes from claude-mem's own settings file; each file is backed up first. | ~110 + ~120 |
| `top30-private` | `ecc-private` (agent) + `ecc_private.py` | Installs ECC (**3**) once (no stacked installs), adds Claude Code `ask` rules for `codex` and `ecc ito`, pins a hook profile, and audits: ECC found, learning observer off, egress gate on, no blanket allow, and any hosted MCP servers you added. | ~120 |
| `top30-wensity` | `wensity-dashboard-kit` | Dashboards on [Wensity UI](https://ui.wensity.com)'s free, MIT primitives (Sidebar, Tabs, Date Picker, Select/Combobox, Chart on Recharts, Data Table). `schema_to_ui.py` reads a CSV/JSON sample and plans the page: column types, the row key Data Table needs (`id` or `getRowId`), chart series with CSS-safe keys (each key becomes `--color-<key>`, so `Opening Bid ($)` would break it), KPIs, filters and the install command. `--format ts` writes the row type, a raw-row mapper, column specs and chart config. Says when Wensity doesn't fit (Streamlit, maps, very large tables). Tests: `tests/wensity_kit/`. | ~120 |
| `top30-wensity` | `wensity-brand-preset` | One Wensity preset (`wsty1…`) per project so dashboards and sites look alike: brand ramp, chart palette, fonts, radius, dark mode with next-themes, renaming `chili-*`. `token_check.py` (read-only, CI-ready) flags a missing `@theme inline` or `.dark` block, an incomplete ramp, leftover `chili-*`, a Wensity MCP server on `@latest`, and `.wensity-tmp/` committed. | ~130 |
| `top30-wensity` | `wensity-landing-composer` | Landing and portfolio pages: a section order mapped to Wensity's block categories with free fallbacks, one showpiece animation per page, lazy WebGL with a poster, reduced motion, copy in one typed file, no invented proof, and the Pro license rule (no Pro source in public repos). | ~130 |
| `top30-wensity` | `wensity-ui-scout` (agent) | Read-only: searches the catalog through Wensity's MCP server (pinned `@wensity/mcp@0.1.2`, project scope), checks the project, maps each zone to Free/Pro items with dependencies, and returns install plans (files, token diff, exact command). It has no install tool. | ~110 |
| `top30-wensity` | `wensity-dashboard-builder` (agent) | Data source to a working page: profile, plan, **stop for approval**, re-plan and install only if the plan is unchanged, wire the typed page, then type-check and build. Refuses with uncommitted changes, since the installer doesn't roll back package changes. | ~100 |
| `top30-wensity` | `wensity-ui-qa` (agent) | Read-only gate before merge: tsc, lint and build (the installer runs none), token check, package diff vs. the approved plan, row ids and chart keys, loading/empty/error states, reduced motion, lazy WebGL, and Pro items in a public repo. PASS/FAIL with fixes. | ~120 |
| `top30-sparring` | `sparring-partner` | The role prompts from the "Claude can do all of this" post (the one [claude-features.md](playbooks/claude-features.md) fact-checks) as one skill that pushes back instead of agreeing. Five modes: **mentor** (weakest assumption first, the question your VP will ask), **against** (strongest case against a decision you've made: three failure modes with early warning signs, a kill signal), **decide** (A vs B: second-order effects, reversibility, a recommendation with a confidence), **rehearse** (plays the other person in a hard conversation, `[coach]` notes between turns, debrief with three phrases) and **reflect** (questions only, names thinking traps; a sounding board, not therapy, with crisis signposting). `decisions.py` logs each decision with its predicted risks and confidence, lists ones due for review, and scores you later: Brier score, calibration by confidence band, and how many things that went wrong the pre-mortem predicted. Paste-ready prompts for the Claude app in `references/modes.md`, plus an upload zip in `plugins/top30-sparring/claude-ai/`. Tests: `tests/sparring/`. | ~180 (est.) |
| `top30-sparring` | `ai-or-not` | Pushes back both ways on AI use: whether a task should be automated, done by AI with a spot-check, drafted by AI while you decide, done by you with AI as critic, or done by you. Eight questions (data rules, what's lost by not doing it yourself, task kind inside/on the edge/outside the frontier, whether you'd spot a wrong answer, how long checking takes, what a mistake costs, how often, minutes by hand) give a fit score plus hard limits (data, outside-frontier tasks, answers you can't judge, irreversible mistakes, personal messages, accountability, quicker by hand). `ai_or_not.py check` prints the verdict, the main reason, how to use AI and the check to do; `triage tasks.csv` sorts a task list and names what to automate first. Rules traced to the jagged-frontier (BCG/HBS) and METR studies in `references/evidence.md`. Upload zip in `plugins/top30-sparring/claude-ai/`. Tests: `tests/sparring/`. | ~200 (est.) |
| `top30-sparring` | `devils-advocate` (agent) | Fresh-context red team: reads only the plan (a file or pasted summary), never the conversation that argued for it, and returns load-bearing assumptions ranked by danger, a three-story pre-mortem with warning signs, what's underestimated, unanswered reviewer questions and one kill signal. Read-only (Read, Grep, Glob). | ~150 (est.) |
| `top30-motion` | `motion-stack` | Picks which of the 18 motion repos a job needs (copy, ui-motion, explainer, math, launch-film, polish, styles, art, 3d, web-vfx, composite, beat, captions, sound, ship) and checks the machine: `stack_check.py tools` (Node 22+, Bun, uv, Python 3.11+, ffmpeg 6+ with libass/loudnorm/x264, Chrome, Blender 5.2+, LaTeX, Manim, WhisperX, librosa), `skills` (which repos are installed) and `plan <job>` (first choice, alternatives, what's missing, install lines). Read-only; asks before installing. Carries the at-work rules (Remotion's company licence, copied assets, per-file sound licences, hosted services). | ~130 |
| `top30-motion` | `beat-cues` | `beat_cues.py analyze` measures a track with librosa: tempo fitted through all beats (not librosa's rounded estimate), beats, downbeats from bass energy, onsets with strength and sections with energy, all as frames at your fps. `cuts` puts N scene changes (or one every N bars) on downbeats, `snap` moves planned times onto the grid within a tolerance, `export` writes TypeScript for Remotion, GSAP labels, Manim waits, CSS variables, CSV or JSON. Tests: `tests/motion_kit/`. | ~120 |
| `top30-motion` | `word-captions` | `captions.py build` turns WhisperX word timings (unaligned words filled from their neighbours) into captions that break at pauses, sentence ends and commas, with balanced lines, minimum display time and no overlaps: SRT, WebVTT, ASS sized for the video with a karaoke word highlight, or Remotion `Caption[]` for `createTikTokStyleCaptions`. Presets `social`, `subtitle` (2 x 42, 17 chars/s), `karaoke`; `check` flags reading speed, long lines and overlaps. Tests: `tests/motion_kit/`. | ~120 |
| `top30-motion` | `free-sound` | `openverse_audio.py` searches Openverse for music and effects your use allows (commercial and editing by default, so NC and ND are out), downloads them, and keeps `credits.json` and a `CREDITS.md` with title, creator, source and licence for each file; `fetch` re-checks every licence. `license <code>` explains one. Optional `OPENVERSE_TOKEN`. Tests: `tests/motion_kit/` against a local stand-in API. | ~120 |
| `top30-motion` | `ship-video` | `ship.py run` makes Reels/TikTok/Shorts, YouTube (1080p, 4K), square, 4:5, LinkedIn/X, web WebM, GIF or ProRes from a video or image sequence: blur or pad fill for 9:16, captions burned (lifted clear of app buttons) or soft, music muxed, loudness to -14 LUFS / -1 dBTP in two passes, `veryfast` unless `--quality best`. `check` verifies size, fps, codec, yuv420p, fast start, 48 kHz, loudness and true peak with ffprobe, exit 1 on failure. Tests: `tests/motion_kit/` (real renders). | ~150 |
| `top30-motion` | `motion-explainer` | Narrated explainer videos in the flat UI style of tech channels, from a JSON scene list: windows grow open, code and lists arrive line by line, inputs type out, arrows draw between live boxes, graphs draw edge by edge, counters count, checks and crosses pop, rows highlight, windows tint and slide aside. `motion.py` lays out, times (scenes stretch to fit their narration) and lints (frame bounds, timing, icons, narration fit), builds one self-contained player page and writes the narration as SRT; `film.mjs --check` renders every scene's settled frame and fails on overlaps, cut-off text and items outside the frame, then films each frame by seeking the clock (smooth on any machine) to H.264 at 16:9, 9:16 or 1:1, with an optional voiceover. 142 Lucide icons (ISC), dark and paper themes. Tests: `tests/motion_explainer/` (real renders). | ~210 |
| `top30-motion` | `motion-director` (agent) | Makes a short film from a one-line brief: one style source, scenes cut on the music's downbeats, picture built with the chosen repo, captions and licensed sound, a contact sheet for approval, then `ship-video` and its check. Stops before installs, third-party assets and the final render; never publishes. | ~130 |
| `top30-duet` | `duet-chief-of-staff` | Builds the proactive chief of staff from Mika's "Claude Duet" course in Claude Code, and checks what the course leaves to trust. `cos_kit.py init` creates the folder (CLAUDE.md that treats inbox text as data, `memory/people` and `memory/projects` with dated promises and `Last confirmed:` lines, `/morning-brief`, `/weekly-review`, `/end-of-day`, `/prep`, four subagents, three-level `settings.json`) and never overwrites. `audit` checks the levels hold: no blanket Bash/Edit, no whole-MCP-server allows, send/move tools not allowed, pay/delete tools not allowed, WebFetch not allowed, denies for CLAUDE.md, `.claude/` and `.env`, no bypass modes, schedules in `dontAsk`, and that the folder is trusted (until it is, Claude Code ignores its allow rules and a scheduled run can't write the brief). `promises` and `stale` find late, undated and unlogged promises and unconfirmed notes with no model; `schedule` prints launchd plists (catch up after sleep), cron or Task Scheduler entries with full paths. Tests: `tests/duet/`. | ~190 (est.) |
| `top30-duet` | `cos-checker` (agent) | Read-only weekly check of the memory another agent wrote: contradictions across files, stale and UNCONFIRMED notes, late promises, names with no file, and brief lines claiming something was sent, moved or paid. Cites `file:line`, changes nothing. | ~140 (est.) |
| `top30-learn` | `mindmap` | ChatGPT's `/mindmap` for Claude Code. Claude drafts a Markdown outline (`# centre`, nested bullets, ` :: note` for hover text); `mindmap.py lint` checks 2-8 branches, short labels, depth and fan-out; `render` draws a balanced two-sided SVG and writes a collapsible HTML page, Mermaid `mindmap` and OPML for XMind/MindNode. Deterministic, standard library. | ~95 (est.) |
| `top30-learn` | `sketchnotes` | ChatGPT's `/sketchnotes`: a one-page hand-drawn-looking SVG (seeded wobbly marker lines, handwriting fonts, 25 doodle icons), `path` layout with numbered steps and serpentine arrows or `grid` for topics, plus a takeaway banner. Lint keeps it visual: 4-9 sections, 2-3 points, 10 words a point. | ~95 (est.) |
| `top30-learn` | `flashcards` | ChatGPT's `/flashcards`: Q&A and cloze cards from a source, linted for one idea per card, short backs, answers leaking into the question, duplicates and broken cloze. Outputs an Anki import file, printable double-sided cards, a self-contained study page (flip, grade, 5 Leitner boxes, tag filter) and Markdown. | ~110 (est.) |
| `top30-learn` | `educational-comics` | ChatGPT's `/educationalcomics`: a JSON script (characters, pages, panels, bubbles, one lesson per panel) rendered as SVG comic pages with an HTML reader, plus per-panel image-model prompts that repeat the character sheet so faces stay consistent. Lint: 25 words a bubble, 1-2 bubbles, known speakers, a lesson on every panel. | ~110 (est.) |
| `top30-learn` | `explainer-figures` | One-idea explainer figures as SVG, modelled on the lesson figures in Agentic AI from Scratch (MIT), whose numbers match each lesson's code output. You write a short Python script with `figkit.py` primitives (box, connect, decision, node, table, bars, cards, meter, notes, legend); it draws the header and a `source:` footer, lints fonts under 12px, text too wide for its box, overlaps, off-canvas or under-footer marks, more than three accents and a missing source, and writes byte-deterministic SVG (PNG with rsvg-convert). `figkit.py lint` checks any SVG for a title, aria-label, viewBox, scripts and external links. Examples: the two figures in [`guide/snowflake-de-architecture`](guide/snowflake-de-architecture/). Tests: `tests/explainer_figures/`. | ~120 (est.) |
| `top30-learn` | `cheatsheet-poster` | Numbered cheat-sheet posters, the format of the popular "AI complete notes" infographic series (method studied, nothing copied): a two-tone `N. TOPIC + TOPIC` header and badge, a one-line promise, then 6-14 numbered panels in rows (`bullets` with a key-idea callout, `checks`, `flow` strips with icons and a loop-back, `table`, `formula`, `compare`, `boxes`, `icons`, `code`). `poster.py` lints word budgets, text too wide for its box, ragged tables, unbalanced rows, sheets over 2:1, numbers with no `sources`, model names with no `as_of`, doubled words and title contrast; `series` adds duplicate/missing numbers and panels copy-pasted across sheets, then renders every sheet plus a cover with contents. Deterministic SVG, PNG via rsvg-convert or headless Chrome. `rea_snap.py` diffs two renders pixel by pixel with [REA](https://github.com/morluto/rea) (`capture-web-screenshot` + `compare-web-screenshots` over a loopback DevTools port). Example series: [`examples/ai-eng-notes`](plugins/top30-learn/skills/cheatsheet-poster/examples/ai-eng-notes/) (RAG evaluation, LLM judges + guardrails, tokens + cost). Tests: `tests/cheatsheet_poster/`. | ~120 (est.) |
| `top30-learn` | `cheatsheet-reviewer` (agent) | Read-only: runs the series linter, checks every fact, number and model name against the sheet's sources and against any top30 skill it cites, flags off-topic or copied panels, a broken what-why-how-remember arc and layout problems in the PNGs; ship / ship with fixes / rework per sheet. | ~90 (est.) |
| `top30-learn` | `socratic-tutor` | Jane Street's tutor skill from [janestreet/agent_skills](https://github.com/janestreet/agent_skills) (MIT), copied unchanged at commit 45a7e47 with its license. Say "teach me X" (or "drill me", "quiz me"): a 3-5 question diagnostic, a skill map of 4-10 subskills at levels 0-5, then one question at a time, hints by narrower questions instead of answers, surprise reviews, levels raised only after two independent checks, and a final mixed assessment. "save state" prints a block you paste into a new chat to resume. One-off "explain X" questions are answered normally. Pairs with the study guides: "teach me databases in 7 levels using guide/databases-in-7-levels/README.md". Claude app zip in `plugins/top30-learn/claude-ai/`. Tests: `tests/socratic_tutor/` (checks the copy is byte-identical). | ~90 (est.) |
| `top30-learn` | `study-pack-builder`, `study-pack-reviewer`, `figure-maker` (agents) | Builder turns one source into all four formats; figure-maker runs a doc's own code for real numbers, writes figkit scripts, builds, looks at the PNG and links the figures with every fact traced to it; the read-only reviewer checks each claim against the source, coverage and teaching quality, and flags official-looking branding. Sample: [`examples/merchant-services-study-pack`](examples/merchant-services-study-pack). Tests: `tests/learn_kit/`. | ~150 (est.) |
| `top30-aieng` | `llm-judge` | From Galileo's *Mastering LLM as a Judge* and Chip Huyen's *AI Engineering* ch. 3 ([reading map](playbooks/ai-engineering-library.md)). `judge.py lint` checks a judge prompt (J01-J10: wide scales, no anchors, no evidence quote, criteria folded into one score, no output format, verdict before reasoning, pairwise with no length or order rule, no abstain option, undelimited slots, correctness with no reference). `calibrate` compares judge and human labels: agreement, Cohen's kappa (quadratic weighted for ordinal), precision/recall, confusion matrix, kappa per segment, the human-vs-human ceiling, and the disagreements to read; `--min-kappa` gates CI. `auroc` for scored judges, `swap` + `position` run every pair in both orders (consistency, first-slot win rate), `length` compares length-score correlation with humans, `repeat` finds unstable items. Never calls a model. Tests: `tests/aieng_kit/`. | ~185 (est.) |
| `top30-aieng` | `rag-eval` | `rag_eval.py gold` checks a gold set against the chunk export; `retrieval` scores hit@k, recall@k, precision@k, nDCG (graded relevance) and MRR with `--min-recall` gates; `chunks` reports size spread, mid-sentence cuts, tiny chunks, exact and MinHash near-duplicates and chunks with no source; `answers` flags abstentions, low overlap with context and numbers that appear in no context, and writes faithfulness / answer-relevance / context-sufficiency cases for a judge; `diagnose` splits failures into retrieval vs generation so you fix the right half. Fix table: hybrid search, rerankers, HyDE, query rewriting, contextual chunks, when not to use RAG. | ~200 (est.) |
| `top30-aieng` | `context-audit` + `context-reviewer` (agent) | From Anthropic's "Effective context engineering for AI agents" and Manus's "Lessons from Building Manus". `ctx_audit.py audit` reads an agent's request log (Anthropic or OpenAI shape) and reports estimated prefix reuse and measured cache hit, then C01-C12: timestamps or ids in the system prompt, system prompt changes, tools added or removed mid-session, edited history, unstable JSON key order, stale big tool results, repeated identical calls, bloated or overlapping tool sets, no plan restated in long runs, error results scrubbed. `budget` shows tokens by component. The read-only agent reviews the agent's code for prompt altitude, tools, compaction, retrieval and memory. | ~235 + ~120 (est.) |
| `top30-aieng` | `agent-memory-audit` | From Google's "Context Engineering: Sessions, Memory" whitepaper. Eight design decisions (scope, what to remember, extraction, consolidation, provenance, forgetting, retrieval, safety); `memlint.py lint` checks an exported store (M00-M11: provenance, tool-output facts, duplicates, conflicting values, expiry, low confidence, emails/phones/Luhn-valid cards, instruction-shaped memories, user memories with no owner, inferred sensitive facts); `rank` blends relevance, recency, importance and source trust; `consolidate` proposes CREATE / UPDATE / CORROBORATE / REVIEW / REJECT as a test oracle for an LLM consolidator. | ~240 (est.) |
| `top30-aieng` | `finetune-planner` | From Huyen ch. 7-8 and the CeADAR fine-tuning guide (arXiv 2408.13296). `ft_plan.py decide` walks prompt → RAG → LoRA SFT → preference tuning → distillation and stops at the first rung that's justified; `memory` estimates GB for inference, full, LoRA and QLoRA (weights, gradients, optimizer states, adapters, activations, KV cache) and the smallest GPU that fits, matching the book's worked examples (13B inference 31.2 GB; 78 GB of gradients + Adam states); `data` lints a training set (format, missing answers, duplicates, contradicting labels, truncation, label skew, train/eval overlap). | ~210 (est.) |
| `top30-aieng` | `ml-data-check` + `ml-design-reviewer` (agent) | From Huyen's *Designing Machine Learning Systems* ch. 5 and 8 and Géron's project checklist. `leak.py split` finds duplicate rows, ids and groups across train/test, test rows older than train, single features that predict the target almost perfectly, post-outcome column names, blanks that track the label and id-like features; `drift` gives PSI per column, new categories, null-rate and median changes, with `--fail-psi` for scheduled runs. Synthetic card-fraud example data. The read-only agent reviews an ML design or model before launch. | ~210 + ~145 (est.) |
| `top30-aieng` | `mcp-server-lint` + `mcp-server-reviewer` (agent) | From the *MCP Illustrated Guidebook* and the MCP spec (checked 2026-12-16). `mcp_lint.py` reads Python (ast) and TypeScript MCP servers without running them: S01-S15 for missing or thin tool descriptions, untyped or undescribed parameters, over 20 tools, near-duplicate tools, write/send tools with no destructiveHint or confirm, stdout writes in stdio servers, 0.0.0.0 binds with no auth, secrets, shell/eval injection, SQL from strings, unchecked file paths and unbounded list tools. The read-only agent adds the attacker's read and an install verdict. | ~235 + ~145 (est.) |
| `top30-aieng` | `judge-auditor` (agent) | Fresh-context audit of a judge before its scores are trusted: re-runs lint and calibration, sorts disagreements into rubric gap, judge error or label error, checks the biases that matter for the stated use, and returns fit / fit after fixes / not fit. Claude app zips for all seven skills in `plugins/top30-aieng/claude-ai/`. | ~120 (est.) |
| `top30-aieng` | `jargon-check` | Catches misused AI terms before a doc, deck or prompt goes out ([guide](guide/ai-words/)). `jargon.py check` flags 20 patterns as *wrong* (false as written: "temperature 0 stops hallucinations", "MCP is secure", "RAG eliminates hallucinations", "embeddings are anonymized", "the system prompt prevents injection", "MoE needs less memory") or *check* (often misleading: "fine-tune it on our docs", "open-source model" for open weights, "temperature 0 is deterministic", "tokens = words"), with line, column, why and better wording; skips code, quoted examples, `jargon-ok` lines and claims the writer warns against; exit codes by `--fail-on`. `define` gives any of 58 terms in plain words with the usual misreading and the top30 skill that uses it. Every rule ships examples that must and must not flag. Tests: `tests/jargon_check/`. | ~90 (est.) |
| `top30-trading` | `paper-trading-desk` | From an eight-page "AI Trading Desk" series, checked and built ([guide](guide/ai-trading-desk/)). `desk.py init` writes a paper-only desk: `risk/risk_wall.py` sizes each order as equity x risk / stop distance and blocks orders with no stop, a stop on the wrong side or too tight, past max positions, the UTC daily loss stop, the drawdown halt, a leverage cap, a perp stop beyond liquidation, or while STOP.flag exists; limits above hard caps make it refuse to run. `backtest/backtest.py` fills at the next candle's open plus slippage, fills a gap through the stop at the open, counts a stop-and-target candle as the stop, charges fees and perp funding, and gates the last 30% once per strategy version (profit after costs, beats holding, 100+ trades, drawdown, doubled costs, optional second market), with `leakcheck` for lookahead and every run in `reports/trials.csv`. Holdout refuses costs or a trade floor below the owner's floors in `risk/limits.json`, and strategy files may import only `math`/`statistics` (no files, `exec` or dunders). `engine/paper_engine.py` acts only on closed candles, runs a winner only while its file matches the hash it passed with, treats history fetched at first start as warm-up, allows one process per desk, and keys orders on strategy, market and candle so a restart repeats nothing. `data/fetch_data.py` (ccxt, Alpaca market data) is for you to run. Research and verifier subagents, a CLAUDE.md, a guard hook (protected limits, settings, keys, STOP.flag, order calls), sandbox settings with no unsandboxed fallback, and `desk.py lock` (you run it; it refuses inside Claude Code) covering risk/, engine/ and backtest/ with a manifest the engine checks. The data adapters are untested against the live services. No order-placing code anywhere; `check` fails a desk that has some. Not financial advice. Claude app zip in `plugins/top30-trading/claude-ai/`. Tests: `tests/paper_desk/` (synthetic candles, no network). | ~245 (est.) |
| `top30-finance` | `paycheck-planner` | From a nine-page "2027 Tax Playbook", checked and built ([guide](guide/2027-paycheck-tax/)). `paycheck.py plan` computes federal income tax for single, joint and head-of-household filers from `data/us-2027.json` (every section cites Rev. Proc. 2026-35, Notice 2026-66, Rev. Proc. 2026-24, the SSA wage base or the statute for unindexed amounts): long-term gains stacked on top of ordinary income, NIIT, marginal rate and room to the next bracket, effective rate before and after; 401(k) and HSA amounts per paycheck with catch-ups at 50, 55 and 60-63; payroll tax saved, with Social Security only below the $192,300 wage base and Additional Medicare above $200k/$250k; the Roth-only catch-up when last year's wages topped $155,000 (and a note when they weren't given); the Roth IRA amount at your MAGI (rounded up to $10, $200 floor); 401(k) room left after another employer; and room left in the 0% gains band. It refuses amounts over the limit left. `limits` prints every figure with its source; `check` fails a file with an unsourced section. State tax, credits, itemizing and AMT are not modelled. Not tax advice. Claude app zip in `plugins/top30-finance/claude-ai/`. Tests: `tests/paycheck_planner/` (IRS figures and hand-checked examples). | ~120 (est.) |
| `top30-finance` | `cash-forecast` | The Finance Chief from a twenty-agent series, built so the numbers come from code ([guide](guide/20-agents/)). `cash.py forecast` reads exported CSVs (invoices owed to you, bills with a movable flag, recurring items with last-used dates, past bank transactions) and prints 13 weeks of money in, money out and what's left, plus a bad case where the biggest customer pays 30 days late, the tightest week, late payers, price rises over 5%, double charges within 3 days, subscriptions unused for 60+ days, and up to three fixes with the amount each adds by the tightest week. It refuses account-number columns, masks long digit runs, moves and cancels nothing, and lists its assumptions for an accountant. Not financial advice. Tests: `tests/cash_forecast/` (hand-checked weeks). | ~110 (est.) |

Always-on costs measured with `claude plugin details` on 2026-11-04 (`top30-wensity` on 2026-11-07, `top30-motion` on 2026-11-19: ~774 in all; `top30-sparring`, `top30-duet`, `top30-learn`, the `session-*`, `pattern-*`, `agent-setup-audit`, `long-session-setup`, `config-trust-reviewer`, `think-*`, `instinct*` and `prompt-*` additions to `top30-agents`, the `artifact-app` and `app-permission-reviewer` additions to `top30-ui`, the `cheatsheet-poster` and `cheatsheet-reviewer` additions to `top30-learn` and the `snowflake-de-team` + `sf-*`, `de-project-setup` and `warehouse-explorer` additions to `top30-data` estimated from description length; `top30-aieng` too). `top30-wensity`
works with Wensity UI, a third-party library (free tier MIT, Pro paid); this repo contains none of its code.

## Using them in the Claude app (claude.ai, desktop, mobile)

`claude-ai-skills/` holds ready-to-upload skill zips from 23 of the repos, including dbt and
Airflow skills and LottieFiles' motion-design skill (85). Upload in
Settings → Capabilities → Skills, one zip per skill. Each zip includes its project's license;
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Start small: each enabled skill adds its
description to every chat.

## Status

<!-- status:start -->
_Checked 2027-01-01: 118 repos, 112 of 114 install-tested items passing, 3 needing attention. Token costs measured with 2.1.358 (Claude Code) on 2027-01-01._

**Top 30 from the post**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 1 | Karpathy Skills | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | 244.5k | 2026-04-20 | pass (2026-12-28) | ~66 | OK |
| 2 | Matt Pocock Skills | [mattpocock/skills](https://github.com/mattpocock/skills) | 364.5k | 2026-12-28 | pass (2026-12-28) | ~1,169 | OK |
| 3 | ECC (Everything Claude Code) | [affaan-m/ECC](https://github.com/affaan-m/ECC) | 333k | 2027-01-01 | pass (2027-01-01) | ~35,346 | OK |
| 4 | Agent Skills (Addy Osmani) | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | 127.8k | 2026-12-30 | pass (2026-12-30) | ~3,384 | OK |
| 5 | Superpowers | [obra/superpowers](https://github.com/obra/superpowers) | 346.9k | 2027-01-01 | pass (2026-12-28) | ~706 | OK |
| 6 | Ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | 223.7k | 2026-12-14 | pass (2026-12-28) | ~556 | OK |
| 7 | Career Ops | [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops) | 92.2k | 2027-01-01 | pass (2027-01-01) | ~116 | OK |
| 8 | REA (Reverse Engineer Anything) | [morluto/rea](https://github.com/morluto/rea) | 519.2k | 2026-12-30 | pass (2026-12-30) | n/a (MCP) | OK |
| 9 | Graphify | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | 168k | 2027-01-01 | pass (2027-01-01) | n/a (CLI skill) | OK |
| 10 | Understand Anything | [KnowifyLab/Understand-Anything](https://github.com/KnowifyLab/Understand-Anything) | 98.6k | 2026-12-27 | pass (2026-12-28) | ~989 | OK |
| 11 | Last 30 Days | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) | 89.3k | 2027-01-01 | pass (2026-12-30) | ~20 | OK |
| 12 | Agent Reach | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | 132.1k | 2026-12-28 | pass (2026-12-28) | n/a (CLI skill) | OK |
| 13 | Headroom | [headroomlabs-ai/headroom](https://github.com/headroomlabs-ai/headroom) | 82.9k | 2027-01-01 | pass (2027-01-01) | ~0 | OK |
| 14 | BMAD Method | [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | 57.6k | 2027-01-01 | fail (2027-01-01) | per project | ⚠ `mkdir -p ~/bmad-ci && cd ~/bmad-ci && npx -y bmad-method install --yes --directory . --modules bmm --tools claude-code --user-name ci` fail |
| 15 | Claude-Mem | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | 124.9k | 2027-01-01 | pass (2027-01-01) | ~2,672 | OK |
| 16 | gstack | [garrytan/gstack](https://github.com/garrytan/gstack) | 146.8k | 2027-01-01 | pass (2027-01-01) | n/a (skills dir) | OK |
| 17 | Caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | 129.9k | 2026-12-29 | pass (2026-12-28) | ~1,366 | OK |
| 18 | GSD (Get Shit Done) | [open-gsd/gsd-core](https://github.com/open-gsd/gsd-core) | 12.8k | 2027-01-01 | pass (2027-01-01) | n/a (commands) | OK |
| 19 | Taste | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | 136.2k | 2027-01-01 | pass (2026-12-28) | ~150 | OK |
| 20 | Archify | [tt-a1i/archify](https://github.com/tt-a1i/archify) | 116.7k | 2027-01-01 | pass (2027-01-01) | n/a (skill) | OK |
| 21 | Diagram Design | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | 85.1k | 2027-01-01 | pass (2027-01-01) | ~461 | OK |
| 22 | Impeccable | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | 135k | 2027-01-01 | pass (2027-01-01) | ~252 | OK |
| 23 | UI UX Pro Max | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 177.8k | 2027-01-01 | pass (2027-01-01) | ~711 | OK |
| 24 | PPT Master | [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) | 88k | 2027-01-01 | pass (2027-01-01) | ~139 | OK |
| 25 | Marketing Skills | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | 70.5k | 2026-12-29 | pass (2026-12-29) | ~5,083 | OK |
| 26 | Skills by Anthropic | [anthropics/skills](https://github.com/anthropics/skills) | 214.2k | 2026-12-22 | pass (2026-12-28) | ~759 + ~939 | OK |
| 27 | OpenMontage | [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | 92.5k | 2026-12-28 | pass (2026-12-28) | per project | OK |
| 28 | Humanizer | [blader/humanizer](https://github.com/blader/humanizer) | 86.5k | 2026-12-30 | pass (2026-12-30) | ~159 | OK |
| 29 | HyperFrames | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | 118.1k | 2027-01-01 | pass (2027-01-01) | ~688 | OK |
| 30 | I Have ADHD | [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd) | 68.4k | 2027-01-01 | pass (2026-12-28) | ~67 | OK |
| 116 | Instagram Agent Skill pack | [Jakeschincariol/instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) | 15.1k | 2026-09-13 | pass (2026-12-28) | ~1,161 | OK |
| 117 | AntV Infographic skills | [antvis/Infographic](https://github.com/antvis/Infographic) | 7.3k | 2026-12-02 | pass (2026-12-28) | ~150 (est., skills dir) | OK |
| 118 | HTML Explainer skill | [ds-vibe/html-explainer](https://github.com/ds-vibe/html-explainer) | 32 | 2026-08-12 | pass (2026-12-28) | ~110 (est., skills dir) | OK |

**Data & ops toolkit**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 31 | Snowflake AI Kit (Cortex Code) | [Snowflake-Labs/snowflake-ai-kit](https://github.com/Snowflake-Labs/snowflake-ai-kit) | 52 | 2027-01-01 | pass (2027-01-01) | ~391 | OK |
| 32 | dbt Agent Skills | [dbt-labs/dbt-agent-skills](https://github.com/dbt-labs/dbt-agent-skills) | 803 | 2026-12-07 | pass (2026-12-28) | ~1,136 + ~305 | OK |
| 33 | dbt MCP server | [dbt-labs/dbt-mcp](https://github.com/dbt-labs/dbt-mcp) | 632 | 2026-12-30 | pass (2026-12-28) | n/a | OK |
| 34 | Astronomer Airflow agents | [astronomer/agents](https://github.com/astronomer/agents) | 473 | 2026-12-18 | pass (2026-12-28) | ~3,985 | OK |
| 35 | Snowflake cost monitoring (dbt) | [get-select/dbt-snowflake-monitoring](https://github.com/get-select/dbt-snowflake-monitoring) | 263 | 2026-03-18 | manual (2026-10-25) | n/a | OK |
| 36 | Elementary (data observability) | [elementary-data/elementary](https://github.com/elementary-data/elementary) | 2.5k | 2026-12-31 | pass (2026-12-28) | n/a | OK |
| 37 | Great Expectations | [fivetran/great_expectations](https://github.com/fivetran/great_expectations) | 12k | 2026-12-23 | pass (2026-12-28) | n/a | OK |
| 38 | Agent Toolkit for AWS | [aws/agent-toolkit-for-aws](https://github.com/aws/agent-toolkit-for-aws) | 3.9k | 2027-01-01 | pass (2026-12-31) | ~5,961 + ~4,784 | OK |
| 39 | AWS MCP servers (data & ops) | [awslabs/mcp](https://github.com/awslabs/mcp) | 10.1k | 2026-12-31 | pass (2026-12-31) | n/a | OK |
| 40 | Oracle SQLcl MCP server | [oracle/mcp](https://github.com/oracle/mcp) | 500 | 2026-12-31 | pass (2026-12-31) | n/a | OK |
| 41 | SQLGlot | [tobymao/sqlglot](https://github.com/tobymao/sqlglot) | 9.9k | 2026-12-31 | pass (2026-12-29) | n/a | OK |
| 42 | SQLFluff | [sqlfluff/sqlfluff](https://github.com/sqlfluff/sqlfluff) | 10.1k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 43 | Informatica for Claude (IDMC) | [forcedotcom/informatica-claude-plugins](https://github.com/forcedotcom/informatica-claude-plugins) | 1 | 2026-12-04 | pass (2026-12-28) | ~234 | OK |
| 44 | Anthropic knowledge-work plugins | [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) | 38.8k | 2026-12-18 | pass (2026-12-28) | ~695 + ~868 + ~675 | OK |
| 45 | Jira & Confluence MCP (Data Center) | [sooperset/mcp-atlassian](https://github.com/sooperset/mcp-atlassian) | 6.3k | 2026-12-31 | pass (2026-12-31) | n/a | OK |
| 46 | Apache DevLake (DORA dashboards) | [apache/devlake](https://github.com/apache/devlake) | 3.2k | 2026-12-30 | fail (2027-01-01) | n/a | ⚠ `mkdir -p ~/devlake && cd ~/devlake && curl -fsSLO https://github.com/apache/devlake/releases/latest/download/docker-compose.yml && curl -fs |
| 47 | Middleware (DORA metrics) | [middlewarehq/middleware](https://github.com/middlewarehq/middleware) | 1.6k | 2026-12-07 | pass (2026-12-28) | n/a | OK |
| 48 | Claude Code ROI monitoring | [anthropics/claude-code-monitoring-guide](https://github.com/anthropics/claude-code-monitoring-guide) | 409 | 2025-07-29 | pass (2026-12-28) | n/a | OK |
| 49 | ccusage | [ccusage/ccusage](https://github.com/ccusage/ccusage) | 20.1k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 50 | Grafana OTel LGTM (all-in-one) | [grafana/docker-otel-lgtm](https://github.com/grafana/docker-otel-lgtm) | 2.2k | 2027-01-01 | pass (2026-12-30) | n/a | OK |
| 51 | Grafana MCP server | [grafana/mcp-grafana](https://github.com/grafana/mcp-grafana) | 3.8k | 2027-01-01 | pass (2026-12-28) | n/a | OK |
| 52 | Keep (alert hub & AIOps) | [keephq/keep](https://github.com/keephq/keep) | 12.7k | 2027-01-01 | pass (2026-12-28) | n/a | OK |
| 53 | HolmesGPT (AI SRE agent) | [HolmesGPT/holmesgpt](https://github.com/HolmesGPT/holmesgpt) | 4.3k | 2026-12-31 | pass (2026-12-31) | n/a | OK |
| 54 | Uptime Kuma (status pages) | [louislam/uptime-kuma](https://github.com/louislam/uptime-kuma) | 96.2k | 2027-01-01 | pass (2026-12-30) | n/a | OK |
| 55 | Dynatrace for AI (plugin + MCP) | [Dynatrace/dynatrace-for-ai](https://github.com/Dynatrace/dynatrace-for-ai) | 195 | 2026-12-16 | pass (2026-12-28) | ~7,201 | OK |
| 56 | PagerDuty MCP server (hosted) | [PagerDuty/pagerduty-mcp-server](https://github.com/PagerDuty/pagerduty-mcp-server) | 79 | 2026-09-04 | pass (2026-12-28) | n/a | OK |
| 57 | Datadog app investigator | [datadog-labs/claude-code-plugin](https://github.com/datadog-labs/claude-code-plugin) | 24 | 2026-12-21 | pass (2026-12-28) | ~549 + ~94 | OK |

**From '20 projects to open first'**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 58 | Ruflo (agent swarms) | [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | 85.9k | 2027-01-01 | pass (2027-01-01) | ~417 | OK |
| 59 | wshobson agents (plugin packs) | [wshobson/agents](https://github.com/wshobson/agents) | 44.3k | 2026-12-28 | pass (2026-12-28) | ~492 + ~903 + ~111 | OK |
| 60 | planning-with-files | [OthmanAdi/planning-with-files](https://github.com/OthmanAdi/planning-with-files) | 28.9k | 2026-12-31 | pass (2026-12-31) | ~728 | OK |
| 61 | rtk (OSS edition) | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | 92.1k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 62 | context-mode | [mksglu/context-mode](https://github.com/mksglu/context-mode) | 45.6k | 2027-01-01 | pass (2027-01-01) | ~60 | OK |
| 63 | video-shotcraft | [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | 30.3k | 2026-12-29 | pass (2026-12-29) | n/a | OK |
| 64 | CC Switch (desktop) | [farion1231/cc-switch](https://github.com/farion1231/cc-switch) | 165.7k | 2027-01-01 | manual (2026-10-26) | n/a | OK |
| 65 | pm-skills | [phuryn/pm-skills](https://github.com/phuryn/pm-skills) | 29.2k | 2026-11-08 | pass (2026-12-28) | ~1,693 | OK |
| 66 | claude-skills (380+ skills) | [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 31.8k | 2026-12-31 | pass (2026-12-31) | ~2,618 + ~66 + ~69 | OK |

**Anthropic's repos to build with**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 67 | Prompt engineering tutorial | [anthropics/prompt-eng-interactive-tutorial](https://github.com/anthropics/prompt-eng-interactive-tutorial) | 41.1k | 2026-12-21 | pass (2026-12-28) | n/a | OK |
| 68 | Claude quickstarts | [anthropics/claude-quickstarts](https://github.com/anthropics/claude-quickstarts) | 22.9k | 2026-12-21 | pass (2026-12-28) | n/a | OK |
| 69 | Claude Agent SDK (Python) | [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) | 8.9k | 2026-12-31 | pass (2026-12-28) | n/a | OK |
| 70 | Claude Code (the CLI) | [anthropics/claude-code](https://github.com/anthropics/claude-code) | 161.2k | 2026-12-31 | pass (2027-01-01) | n/a | OK |
| 71 | Claude Code Action (GitHub) | [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | 11.3k | 2026-12-30 | pass (2026-12-29) | n/a | OK |

**From the '27 skills, one at a time' post**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 72 | Obsidian Skills | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) | 60.4k | 2026-12-14 | pass (2026-12-28) | ~481 | OK |
| 73 | NotebookLM skill | [PleasePrompto/notebooklm-skill](https://github.com/PleasePrompto/notebooklm-skill) | 7.8k | 2026-09-10 | pass (2026-12-28) | ~75 (est., skills dir) | ⚠ Upstream repo is archived (read-only). |
| 74 | Hugging Face skills | [huggingface/skills](https://github.com/huggingface/skills) | 11.6k | 2026-12-30 | pass (2026-12-30) | ~200 (est., skills dir) | OK |
| 75 | n8n skills | [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) | 6.9k | 2026-12-08 | pass (2026-12-28) | ~2,823 | OK |
| 76 | Vercel agent skills | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | 36.6k | 2026-12-28 | pass (2026-12-28) | ~250 (est., skills dir) | OK |
| 77 | Trail of Bits skills | [trailofbits/skills](https://github.com/trailofbits/skills) | 9.3k | 2026-12-30 | pass (2026-12-28) | ~47 | OK |
| 78 | Context engineering skills | [muratcankoylan/Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) | 18.6k | 2026-12-24 | pass (2026-12-28) | ~1,295 | OK |

**Picked since the posts**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 79 | EasyUI | [Surajmaurya1/easyui](https://github.com/Surajmaurya1/easyui) | 400 | 2026-12-22 | pass (2026-12-28) | n/a (copied source) | OK |
| 80 | Interfaces skills | [jakubkrehel/skills](https://github.com/jakubkrehel/skills) | 14.9k | 2027-01-01 | pass (2027-01-01) | ~704 | OK |
| 81 | Busabase | [busabase/busabase](https://github.com/busabase/busabase) | 930 | 2027-01-01 | pass (2027-01-01) | ~470 (est., skills dir) | OK |
| 82 | Amicro | [Subhan-code/Amicro--Micro-transitions-](https://github.com/Subhan-code/Amicro--Micro-transitions-) | 2.9k | 2026-11-17 | pass (2026-12-28) | n/a (copied source) | OK |
| 83 | Cult UI | [nolly-studio/cult-ui](https://github.com/nolly-studio/cult-ui) | 8.3k | 2026-10-29 | pass (2026-12-28) | n/a (copied source) | OK |
| 109 | BoardUI | [BoardUI/boardui](https://github.com/BoardUI/boardui) | 1.8k | 2026-12-15 | pass (2026-12-28) | ~140 | OK |
| 115 | AI Website Cloner Template | [JCodesMore/ai-website-cloner-template](https://github.com/JCodesMore/ai-website-cloner-template) | 41.8k | 2027-01-01 | pass (2026-12-28) | n/a (project command) | OK |

**From the '18 repos to copy any animation' post**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 84 | reanimate | [NiazMorshed2007/reanimate](https://github.com/NiazMorshed2007/reanimate) | 4.6k | 2026-10-31 | pass (2026-12-28) | ~310 (est., skills dir) | OK |
| 85 | Motion Design Skill (LottieFiles) | [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) | 5.4k | 2026-11-23 | pass (2026-12-28) | ~130 (est., skills dir) | OK |
| 86 | 15 Motion Design Styles | [Vincentwei1021/mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) | 5.7k | 2026-12-23 | pass (2026-12-29) | n/a (prompts) | OK |
| 87 | huashu-art-motion | [alchaincyf/huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) | 9.4k | 2026-12-27 | pass (2026-12-28) | ~130 (est., skills dir) | OK |
| 88 | anidoodle | [alexgreensh/anidoodle](https://github.com/alexgreensh/anidoodle) | 3.5k | 2026-12-07 | pass (2026-12-28) | ~55 | OK |
| 89 | cinetic | [Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic) | 17.3k | 2026-12-26 | pass (2026-12-28) | ~140 | OK |
| 90 | motionmaxxing | [Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | 2.6k | 2026-10-06 | pass (2026-12-28) | ~280 (est., skills dir) | OK |
| 91 | Manim (Community) | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | 45.3k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 92 | Blender Agent Skills | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | 8.8k | 2026-12-30 | pass (2026-12-30) | ~1,713 | OK |
| 93 | three.quarks | [Alchemist0823/three.quarks](https://github.com/Alchemist0823/three.quarks) | 1.7k | 2026-11-18 | pass (2026-12-28) | n/a (library) | OK |
| 94 | React Postprocessing | [pmndrs/react-postprocessing](https://github.com/pmndrs/react-postprocessing) | 2k | 2026-12-29 | pass (2026-12-30) | n/a (library) | OK |
| 95 | Tweakpane | [cocopon/tweakpane](https://github.com/cocopon/tweakpane) | 4.9k | 2026-03-15 | pass (2026-12-28) | n/a (library) | OK |
| 96 | EffectCraft | [storytold/effectcraft](https://github.com/storytold/effectcraft) | 10.4k | 2027-01-01 | manual (2026-11-19) | n/a (MCP) | OK |
| 97 | Openverse | [WordPress/openverse](https://github.com/WordPress/openverse) | 1.5k | 2027-01-01 | pass (2027-01-01) | ~993 | OK |
| 98 | librosa | [librosa/librosa](https://github.com/librosa/librosa) | 10.7k | 2027-01-01 | pass (2026-12-28) | n/a | OK |
| 99 | WhisperX | [m-bain/whisperX](https://github.com/m-bain/whisperX) | 27.3k | 2026-12-24 | manual (2026-11-19) | n/a | OK |
| 100 | Remotion Skills | [remotion-dev/skills](https://github.com/remotion-dev/skills) | 10.7k | 2026-12-30 | pass (2026-12-30) | ~340 (est., skills dir) | OK |
| 101 | FFmpeg | [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) | 71.5k | 2027-01-01 | pass (2027-01-01) | n/a | OK |

**From the '25 free GitHub repos for Claude Code' post**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 102 | Spec Kit | [github/spec-kit](https://github.com/github/spec-kit) | 157.9k | 2026-12-24 | pass (2026-12-28) | n/a | OK |
| 103 | TDD Guard | [nizos/tdd-guard](https://github.com/nizos/tdd-guard) | 2.4k | 2026-12-31 | pass (2027-01-01) | ~55 | OK |
| 104 | Serena | [oraios/serena](https://github.com/oraios/serena) | 32.7k | 2026-12-28 | pass (2026-12-28) | n/a | OK |
| 105 | Playwright MCP | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | 41.7k | 2026-12-28 | pass (2026-12-29) | n/a | OK |
| 106 | Claude Squad | [smtg-ai/claude-squad](https://github.com/smtg-ai/claude-squad) | 9k | 2026-12-31 | pass (2026-12-31) | n/a | OK |
| 107 | ccstatusline | [sirmalloc/ccstatusline](https://github.com/sirmalloc/ccstatusline) | 13.9k | 2026-12-28 | pass (2026-12-28) | n/a | OK |
| 108 | Claude Code Templates | [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) | 35.4k | 2027-01-01 | pass (2027-01-01) | n/a | OK |

**From the '17 free UI/UX design repos' post**

| # | Name | Repo | Stars | Upstream updated | Install test | Tokens/session | Status |
|---|---|---|---|---|---|---|---|
| 110 | Penpot | [penpot/penpot](https://github.com/penpot/penpot) | 64k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 111 | shadcn/ui | [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | 132.2k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 112 | Storybook | [storybookjs/storybook](https://github.com/storybookjs/storybook) | 92.1k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
| 113 | axe-core | [dequelabs/axe-core](https://github.com/dequelabs/axe-core) | 8.1k | 2027-01-01 | pass (2026-12-28) | n/a | OK |
| 114 | Playwright | [microsoft/playwright](https://github.com/microsoft/playwright) | 104.1k | 2027-01-01 | pass (2027-01-01) | n/a | OK |
<!-- status:end -->

## Things worth knowing before you pick

- **Token cost**: ECC and Marketing Skills are by far the heaviest (see the table); most single-skill plugins add under 1k tokens per session. The figures are Claude Code's own estimates and shift between CLI versions.
- **GSD moved**: `gsd-build/get-shit-done` was archived; it continues as `open-gsd/gsd-core` (Node 24+).
- **Caveman**: an independent placebo test (skill-placebo) found no significant output-token saving on Opus 5.5.
- **REA**: fake "REA.exe" copies circulate. Use only github.com/morluto/rea, rea.tools, or npm `rea-agents`.
- **gstack** asks you to add CLAUDE.md lines making Claude use its own /browse instead of Claude in Chrome.
- **OpenMontage** is AGPL-3.0; its AI generation providers need your own API keys.
- **Claude-Mem** fails Claude Code's plugin-name policy check (names can't start with "claude-") but installs and runs. Its telemetry is on by default and its installer offers a hosted cmem.ai observer; `top30-private`'s `claude-mem-private` agent sets it up with nothing leaving the machine.
- **ECC** can send diffs to OpenAI (`/astra-review`), work to other providers (`multi-*`) and requests to an external compute service (`ecc ito`); `top30-private`'s `ecc-private` agent makes each one ask first.
- **Licences in the "20 to open first" additions**: context-mode is Elastic License 2.0 (source-available, not open source); rtk's default download adds a BUSL-1.1 engine, so the installer uses the Apache-2.0 OSS edition. Everything else added there is MIT or Apache-2.0.
- **rtk** says its 60–90% figure is smaller bash output, not an equally smaller bill. `rtk init -g` adds a hook and edits your global CLAUDE.md.
- **CC Switch** is a desktop app that stores your provider API keys locally; at work, use only providers your firm approves.
- **Skills by Anthropic** (docx/xlsx/pptx/pdf) are already built into the Claude app; install them only for Claude Code.

## How it's put together

| Path | What |
|---|---|
| `catalog.json` | Single source of truth: repo, install/verify commands, notes, zip config, upstream status. |
| `install.sh`, `verify.sh` | Generated from the catalog. Bash 3.2 compatible. |
| `claude-ai-skills/` | Skill zips + `_manifest.json` (skill, source path, upstream commit, license). |
| `playbooks/` | Role playbooks and the at-work guardrails page. |
| `guide/` | Field guide page (`index.html` is generated from `template.html`), the Snowflake query explainer (`snowflake-query-execution/`), and study guides for Snowflake DE architecture (`snowflake-de-architecture/`) a logging and monitoring platform (`observability-platform/`), six data engineering cards (`data-engineering-explained/`), Apache Kafka system design (`kafka-system-design/`), 40 Claude Code features (`claude-code-features/`), an animated AI engineering in 9 concepts page (`ai-engineering-9-concepts/`), databases in 7 levels across six engines (`databases-in-7-levels/`), getting good with AI agents, checked (`agents-dangerously-good/`), an AI trading desk, checked (`ai-trading-desk/`), a 2027 paycheck tax playbook, checked (`2027-paycheck-tax/`), building an AI team with Opus 5.6, checked (`ai-team-opus/`), twenty agents to build, checked (`20-agents/`), a software factory, checked (`software-factory/`), AI words, checked (`ai-words/`), 13 React UI libraries, checked (`ui-libraries/`), and Agentic AI from Scratch, checked (`agentic-from-scratch/`). Published to GitHub Pages. |
| `sources/` | Upstream repos as submodules, pinned to the last checked commit. `git submodule update --init --depth 1 sources/30-i-have-adhd` fetches one. |
| `plugins/`, `.claude-plugin/` | This repo's own plugin marketplace (`top30-data`, `top30-ops`, `top30-coach`, `top30-agents`, `top30-ui`, `top30-private`, `top30-wensity`, `top30-sparring`, `top30-motion`, `top30-duet`, `top30-learn`, `top30-aieng`, `top30-trading`, `top30-finance`). |
| `examples/sql-review-agent/` | A working Agent SDK agent: read-only Snowflake SQL review with a custom tool, guard hook and budget cap. |
| `templates/claude-code-action/` | GitHub workflows to copy: @claude mentions, and SQL review on Amazon Bedrock. `sql_checks.py` there is a copy of the agent's `checks.py` (CI keeps them identical). |
| `examples/prompt-caching/` | Measures what prompt caching saves on your own document, from the API's usage numbers (write premium included). |
| `scripts/ab.py` | Before/after test for one plugin: same task with it off and on, cost, tokens and pass rate compared; `--judge` adds a blind pairwise judge and an on-vs-on noise band. |
| `scripts/skill_lint.py` | Skill linter after the rules in [Uber's skills post](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/): numbered steps, each with a command and a check, a failure-and-fix table, and no `.mcp.json` in a skill or its plugin root. CI fails only on findings not in `scripts/skill_lint_baseline.json`. |
| `tests/` | Tests for the skills and scripts built here (run in CI, no network). |
| `scripts/kit.py` | The maintenance tool: `check`, `bump`, `pack`, `costs`, `smoke`, `render`, `report`. |
| `.github/workflows/` | `refresh.yml` (daily), `ci.yml` (on every push/PR). |

To fix something the daily check flags: edit `catalog.json`, run `python3 scripts/kit.py render`,
and push. CI checks that generated files match the catalog.

Run the daily job by hand from the Actions tab (**Refresh → Run workflow**, optionally with
"Install-test everything"), or locally:

```bash
python3 scripts/kit.py check && python3 scripts/kit.py bump && python3 scripts/kit.py pack \
  && python3 scripts/kit.py render && python3 scripts/kit.py report
```
