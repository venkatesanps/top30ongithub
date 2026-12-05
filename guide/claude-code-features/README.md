# 40 Claude Code features, one page each (checked December 2026)

From a post that maps 40 Claude Code features in 8 chapters, each linked to its official docs
page. I checked every feature against the Claude Code docs index
([llms.txt](https://code.claude.com/docs/llms.txt)) on 3 December 2026, replaced the post's
shortened links with full ones, and added the catch for each and the tool in this repo that
helps with it.

**Verdict:** all 40 are real and the descriptions hold up, with five corrections (see
[Corrections to the post](#corrections-to-the-post)): Code review is two different things,
ultrareview is `/code-review ultra`, the security link is a plugin you install, agent view
is a research preview the post doesn't mark, and cloud "routines" are now called scheduled
tasks. ◇ = research preview or experimental, per the docs.

## How to use this

| Step | Time | What |
|---|---|---|
| 1. One chapter a day | 10 min | Eight chapters, five features each |
| 2. Drill the [flashcards](flashcards/) | 5 min a day | 40 cards. [`deck.html`](flashcards/deck.html) in a browser, [`deck.anki.txt`](flashcards/deck.anki.txt) for Anki, [`deck.md`](flashcards/deck.md) anywhere |
| 3. Can't remember which command? | | The [`which-command`](../../plugins/top30-agents/skills/which-command/) skill matches a situation to the command and its catch |
| 4. Get tutored | 20 min a session | Ask the [`socratic-tutor`](../../plugins/top30-learn/skills/socratic-tutor/) skill: "teach me Claude Code features using guide/claude-code-features/README.md". It quizzes you one question at a time and tracks a 0-5 level per chapter |

## 1. Basics

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 01 | [The agentic loop](https://code.claude.com/docs/en/how-claude-code-works) | Always: gather context, act, verify | Most bad sessions skip the verify step | `session-doctor` names the layer that failed |
| 02 | [CLAUDE.md](https://code.claude.com/docs/en/memory) | Rules Claude must see every session; `/init` drafts one | It loads every session, so every line costs context | `agent-setup-audit`, `de-project-setup` |
| 03 | [Plan mode](https://code.claude.com/docs/en/permission-modes) | You want the approach before any edit; Shift+Tab cycles modes | Plan mode reads, never edits: approve the plan to start | `which-command` |
| 04 | [Rewind](https://code.claude.com/docs/en/checkpointing) | Undo Claude's edits: `/rewind` or Esc twice | Commands Claude ran (pushes, DB writes) aren't undone | |
| 05 | [Resume and branch](https://code.claude.com/docs/en/sessions) | Pick up or fork an old session: `--continue`, `--resume`, `/branch` | Name sessions or you won't find them | |

## 2. Context

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 06 | [Context window](https://code.claude.com/docs/en/context-window) | You want to see what loads by itself and what each file read costs | Whole-file reads and big tool outputs fill it fastest | |
| 07 | [Compact](https://code.claude.com/docs/en/prompt-caching) | Between tasks, not mid-task | Compacting and model switches cost an uncached turn; say what must survive | |
| 08 | [Model and effort](https://code.claude.com/docs/en/model-config) | The hard step needs a bigger model or more thinking | Higher effort is slower and costs more; lower it after | `agent-pattern-picker` (model tier per role) |
| 09 | [Fast mode](https://code.claude.com/docs/en/fast-mode) | You want Opus or Fable answers faster: `/fast` | Faster output on the same models, not a smaller model | |
| 10 | [Advisor](https://code.claude.com/docs/en/advisor) ◇ | A cheaper main model should consult a stronger one at key moments | Research preview; it can change | |

## 3. Extend

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 11 | [Skills](https://code.claude.com/docs/en/skills) | A procedure Claude should follow only when it's relevant | The description decides when it loads; vague ones never trigger | `scripts/skill_lint.py`, `skill-trial`, `papercut` |
| 12 | [Hooks](https://code.claude.com/docs/en/hooks-guide) | A rule that can't have exceptions: format, block, notify | Hooks are shell commands with your permissions; review them | `agent-setup-audit` Bash guard, goal gate |
| 13 | [MCP](https://code.claude.com/docs/en/mcp) | Connect Claude to your tools and data | Every server's tools add context; prefer read-only ones | `agent-setup-audit` (MCP checks) |
| 14 | [Subagents](https://code.claude.com/docs/en/sub-agents) | A specialist job in its own context (review, triage) | They hand back summaries; they don't see your chat | `code-reviewer`, `kafka-reviewer`, `pipeline-failure-triage` |
| 15 | [Plugins](https://code.claude.com/docs/en/plugins/overview) | Ship skills, agents, hooks and MCP servers as one install | A plugin runs code on your machine; trust it first | this repo is a plugin marketplace |

## 4. Parallel

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 16 | [Worktrees](https://code.claude.com/docs/en/worktrees) | Parallel sessions on one repo: `--worktree` | Each needs its own env and dependencies (`.worktreeinclude`) | `batch-scout` |
| 17 | [Agent view](https://code.claude.com/docs/en/agent-view) ◇ | Many background sessions on one screen: `claude agents` | Research preview, needs v2.1.139+; sessions run on your machine | |
| 18 | [Agent teams](https://code.claude.com/docs/en/agent-teams) ◇ | Sessions that share a task list and message each other | Costs grow with every teammate; most tasks need one agent | `first-ai-team`, `agent-pattern-picker` |
| 19 | [Dynamic workflows](https://code.claude.com/docs/en/workflows) | Audits, migrations, cross-checked research across many subagents | Uses far more tokens than a normal session; start scoped | `agent-pattern-picker` |
| 20 | [Session messages](https://code.claude.com/docs/en/cross-session-messaging) | One session has a finding another needs mid-task | Needs v2.1.224+; permissions stay per session | |

## 5. Automate

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 21 | [Headless](https://code.claude.com/docs/en/headless) | Scripts, CI, Python or TypeScript: `claude -p` | Unattended: set permissions and a turn bound first | `agent-loop` |
| 22 | [Loops](https://code.claude.com/docs/en/scheduled-tasks) | Re-run a prompt every N minutes: `/loop` | Only while the session stays open | `which-command` |
| 23 | [Cloud scheduled tasks](https://code.claude.com/docs/en/routines) ◇ | Runs on a schedule, an API call or a GitHub event, in the cloud | Formerly "routines"; can't see local-only files or VPN resources | |
| 24 | [Goals](https://code.claude.com/docs/en/goal) | Keep working until a condition holds: `/goal` | A model judges the condition from the chat: state the check command and a bound | `goal-writer` and its goal gate |
| 25 | [Channels](https://code.claude.com/docs/en/channels) ◇ | Push CI results, chat messages or alerts into a running session | Research preview, v2.1.80+, claude.ai login; orgs must enable it | |

## 6. Ship

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 26 | [Code review](https://code.claude.com/docs/en/code-review-local) | Find bugs in your branch: `/code-review`, `--fix` applies them | Not the same as [Code Review for GitHub PRs](https://code.claude.com/docs/en/code-review) (Team and Enterprise) | `code-reviewer` agent (six lenses) |
| 27 | [Ultrareview](https://code.claude.com/docs/en/ultrareview) ◇ | A deep multi-agent review in the cloud before merging | Run it as `/code-review ultra` | |
| 28 | [Ship a PR](https://code.claude.com/docs/en/ship-command) | `/ship` opens the PR, reviews it, then works on feedback and failing checks | Needs v2.1.330+; `/steward` skips the review on an open PR; you still merge | |
| 29 | [GitHub Actions](https://code.claude.com/docs/en/github-actions) | `@claude` in issues and PRs, issues turned into PRs | Runs with the workflow's token: scope its permissions | |
| 30 | [Security review](https://code.claude.com/docs/en/security-guidance) | Claude checks its own changes for vulnerabilities as it writes | The linked page is a plugin to install; `/security-review` is the built-in pass over a diff | `config-trust-reviewer` (cloned repos) |

## 7. Anywhere

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 31 | [Remote Control](https://code.claude.com/docs/en/remote-control) | Continue a local session from your phone or a browser | The session keeps running on your computer; it must stay awake | |
| 32 | [Cloud sessions](https://code.claude.com/docs/en/claude-code-on-the-web) | Run in the cloud; move sessions with `--cloud` and `--teleport` | Cloud sessions can't reach your local files or VPN | |
| 33 | [Desktop app](https://code.claude.com/docs/en/desktop) | Parallel sessions, panes, side chats, diff review | | |
| 34 | [VS Code](https://code.claude.com/docs/en/vs-code) | Inline diffs, @-mentions, plan review in the editor | | |
| 35 | [Chrome](https://code.claude.com/docs/en/chrome) | Test web apps and read console logs in a real browser | It acts in your browser with your sign-ins | |

## 8. Settings

| # | Feature | Use it when | Catch | In this repo |
|---|---|---|---|---|
| 36 | [Permissions](https://code.claude.com/docs/en/permissions) | Allow and deny rules for every tool | Deny `rm -rf`, force pushes and reading secrets before you allow broadly | `agent-setup-audit` |
| 37 | [Sandbox](https://code.claude.com/docs/en/sandboxing) | Limit the files and hosts shell commands can reach | Turning it on breaks some commands; the page says how to fix them | `agent-setup-audit` |
| 38 | [Status line](https://code.claude.com/docs/en/statusline) | See context, cost and git status at all times | | |
| 39 | [Output styles](https://code.claude.com/docs/en/output-styles) | Change Claude's role, tone and format (Concise, Explanatory, custom) | A style changes how it answers, not what it's allowed to do | |
| 40 | [Best practices](https://code.claude.com/docs/en/best-practices) | Always: say what Claude can't see, hand it a check to run | | `harness-starter`, `goal-writer` |

## Corrections to the post

| Post | Here |
|---|---|
| 26: `/code-review` "finds bugs in your branch and applies the fixes", linked to the Code Review page | Two different things share the name. `/code-review` reviews your branch locally and applies findings with `--fix` ([local review](https://code.claude.com/docs/en/code-review-local)). [Code Review](https://code.claude.com/docs/en/code-review) is the GitHub PR reviewer for Team and Enterprise plans. |
| 27: "Ultrareview" | It's a level of the same command: `/code-review ultra`. |
| 30: "Security review → Claude checks its own changes" | The linked page is the **security-guidance plugin**, which you install. The built-in `/security-review` is a separate read-only pass over your diff. |
| 17: agent view, unmarked | The docs call it a research preview (v2.1.139+). |
| 23: "Cloud schedules" | The docs now call them scheduled tasks, formerly routines. |
| 19: dynamic workflows | Generally available now (v2.1.154+); on Pro, turn them on in `/config`. They use far more tokens than a normal session. |

Not in the post but worth knowing: `/batch` (one mechanical change across many files, in
worktrees), `/simplify` (cleanup reviewers; doesn't look for bugs), `/verify` (drive the real
app), `/autofix-pr` and `/fork`. `which-command` covers them.

Sources: the [Claude Code docs index](https://code.claude.com/docs/llms.txt) and the pages
linked above, checked 3 December 2026.
