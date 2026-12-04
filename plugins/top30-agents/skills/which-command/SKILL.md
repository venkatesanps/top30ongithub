---
name: which-command
description: Pick the right Claude Code built-in command for the situation - /plan, /goal, /loop, /schedule, /batch, /subtask, /fork, /branch, /rewind, /compact, /context, /btw, /init, /effort, /advisor, /background, /verify, /simplify, /code-review, /autofix-pr, /ship, /steward, /fast, /debug, plus agent view, dynamic workflows, channels, cross-session messages and cloud sessions - with the catches each one has. Use when the user asks which command to use, how to make Claude keep going, run things in parallel, undo, save context, review code, or automate something, or when a command they tried did the wrong thing.
---

# Which command

Match the user's situation to one command, say why in a sentence, give the exact line to type,
and name the catch that applies. Facts below were checked against the Claude Code commands
reference (code.claude.com/docs/en/commands) in November 2026, and the rows marked (Dec) against the feature pages in December 2026; versions change, so if a command
isn't in the user's `/` menu, they need to update Claude Code.

## Before changing code

| Situation | Command | Catch |
|---|---|---|
| Want to see the approach before any edit | `/plan <task>` | Plan mode reads, never edits. Approve the plan to start. |
| Need researched facts with sources | `/deep-research <question>` | A bundled workflow: fans out searches in the background and returns a cited report. |
| Need a UI mockup to react to | `/design <brief>` | Needs v2.1.265+, artifacts on, and isn't available on Bedrock, Google Cloud or Foundry. |
| New project, Claude keeps missing its conventions | `/init` | Writes CLAUDE.md from the codebase (`CLAUDE_CODE_NEW_INIT=1` for the interactive flow). Trim it: it loads every session. |
| The hard step needs more thinking | `/effort high` (or `xhigh`, `max`) | `max` lasts only this session; slower and costlier, so lower it again after. |
| Want a second model's view of the approach | `/advisor opus` | `fable` needs access. `/advisor off` to stop. |
| Different model for this session only | `/model`, then `s` | Without `s` it becomes your default. |
| Same model, faster answers (Dec) | `/fast` | Fast mode for Opus and Fable; see the fast mode page for what it costs. |

## Keep it going without me

| Situation | Command | Catch |
|---|---|---|
| Work until a condition holds | `/goal <condition>` | The evaluator only reads the chat: state the check command and a bound. Use the `goal-writer` skill. |
| Must not stop until a command exits 0 | goal gate (`goal-writer` skill) | A Stop hook that runs the command itself. |
| Re-check something every N minutes while I'm here | `/loop 5m <prompt>` | Only while the session stays open. |
| Recurring job that runs when I'm away | `/schedule <description>` | Runs in the cloud, not on your machine; it can't see local-only files or VPN resources. |
| Drive this session from my phone | `/remote-control` | Needs a claude.ai subscription; the session keeps running on your computer. |
| Push CI results, alerts or chat messages into a running session (Dec) | `claude --channels plugin:<channel>` | Research preview, v2.1.80+, claude.ai login; Team and Enterprise orgs must enable it. |
| Run it in the cloud instead of on my machine (Dec) | `--cloud`, back with `--teleport` | Cloud sessions can't see local-only files or VPN resources. |

## Parallel work

| Situation | Command | Catch |
|---|---|---|
| One big mechanical change across many files | `/batch <instruction>` | Splits into 5-30 units with one background agent per unit in its own worktree. Needs git (or v2.1.281+). Units must be independent: use the `batch-scout` agent first. |
| Side task that should report back here | `/subtask <task>` | Inherits the whole conversation. Needs agent view on. |
| Many background sessions on one screen (Dec) | `claude agents` (agent view) | Research preview, v2.1.139+; sessions run on your machine. |
| An audit, migration or cross-checked research across dozens of subagents (Dec) | ask for a dynamic workflow (bundled: `/deep-research`) | v2.1.154+; on Pro turn it on in `/config`. Uses far more tokens than a normal session: start scoped. |
| One session found something another needs (Dec) | ask Claude to message that session | Cross-session messaging, v2.1.224+ (macOS, Linux). Permissions stay per session. |
| A copy of this session working on its own | `/fork <prompt>` | A separate background session in its own worktree; merge its branch to get the changes. |
| Free the terminal, keep this session running | `/background` (`/bg`) | See its work and other background shells with `/tasks`. |
| Try another direction, keep this one | `/branch [name]` | Switches you into the branch; return with `/resume`. |

## Undo and context

| Situation | Command | Catch |
|---|---|---|
| Go back to before a change | `/rewind` (also `/checkpoint`, `/undo`) | Restores Claude's edits and the conversation. Commands Claude ran (DB writes, pushes) aren't undone. |
| What is using up context? | `/context` (`/context all`) | Look before you compact: big tool outputs and whole-file reads are the usual cause. |
| Context is full or drifting | `/compact <what to keep>` | Say what must survive, e.g. "keep the schema decisions and open TODOs". |
| Quick question that shouldn't pollute the task | `/btw <question>` | The answer isn't added to the conversation. |
| Pick up yesterday's session | `/resume <name or id>` | Name sessions so you can find them. |
| Teach the project a standing rule | `/memory` | Edits CLAUDE.md and auto memory; keep rules short and true. |
| Add, fix or re-auth a tool connection | `/mcp` | `/mcp reconnect all` retries failed servers. |

## Before merging

| Situation | Command | Catch |
|---|---|---|
| See what changed | `/diff` | The whole working tree, not only Claude's edits. |
| Show it works in the real app | `/verify` or `/run` | Builds, launches and drives the app; `/run-skill-generator` teaches it a project with special steps. |
| Tidy the change | `/simplify` | Four parallel reviewers for reuse, simplicity, efficiency, abstraction. It does **not** look for bugs. |
| Find bugs | `/code-review` (`--fix` applies them) | Effort levels up to `ultra` (cloud multi-agent review). Not the same as Code Review for GitHub PRs (Team and Enterprise). |
| Security pass | `/security-review` | Reviews your branch against origin's default branch; needs an `origin` remote. For Claude to check its own changes as it writes, install the security-guidance plugin (Dec). |
| Open the PR and keep it moving (Dec) | `/ship` (or `/steward` on an open PR) | v2.1.330+. Reviews with `/code-review`, then works on feedback and failing checks; you still merge. |
| Keep the PR green while I'm away | `/autofix-pr` | A cloud session watches the current branch's PR; push first. |

## When something is off

| Situation | Command | Catch |
|---|---|---|
| A session went badly and I want to know why | `session-doctor` skill | Reads the transcript offline and names the layer: prompt, context, loop or harness. |
| Patterns across many recent sessions | `/insights` | An HTML report; not in cloud sessions. |
| Claude Code itself is misbehaving | `/debug`, then reproduce | Logs only from when you turn it on. `/doctor` checks the setup. |
| Test a web page in a real browser | `/claude-in-chrome` | Needs the Chrome extension (`claude --chrome`). |

## A good default flow

`/plan` → `/goal` (with a stated check and a bound) → `/verify` → `/simplify` → `/code-review`.
For a large mechanical change: `batch-scout` agent → `/batch` → `/code-review`.
