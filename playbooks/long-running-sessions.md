# Playbook: long-running sessions, the setup that replaces you in the loop (checked December 2026)

Prompted by Anthropic's "Rethinking Claude Code best practices" (Lydia Hallie, 2026-12-16). Its
argument in one line: best practice moved from how you prompt to how you set up the session,
because sessions now run for hours in auto mode, in the cloud, and even start each other. Each
job you did in the loop needs a new owner. The settings below were checked against the Claude
Code docs on 2026-12-18; the notes say where the docs add a detail the post leaves out.

The `long-session-setup` skill (in `top30-agents`) audits a repo against this list, writes
starter files and tests the Stop hook:

```bash
claude plugin install top30-agents@top30ongithub
python3 plugins/top30-agents/skills/long-session-setup/scripts/longrun.py audit . --user-settings ~/.claude/settings.json
```

**Before any of this at work:** cloud sessions, connectors and Claude reviewers send code and
data outside your machine. Use the accounts and tools your firm approves; see
[Before you try this at work](before-you-try-at-work.md).

## Who does each job now

| Job you used to do | Who does it now | Enforced by |
|---|---|---|
| Steering | the model, from a short CLAUDE.md | a prompt (not enforced) |
| Approving commands | auto mode's classifier | a second model (not guaranteed) |
| Saying no | deny rules, the sandbox, the cloud machine | Claude Code and the OS (deterministic) |
| Checking | tests, a Stop hook, CI, a fresh reviewer | scripts and branch rules |
| Starting sessions | you, or a main session (Projects) | you |

The rule of thumb for what needs a hard rule: if Claude gets it wrong once, can you undo it?
Wrong code can be reverted, so leave it to the model and the checks. Lost uncommitted work, a
secret read into a transcript, a merge or a publish can't, so those get deny rules.

## The ten points, with what the docs say

| # | Point | Checked against the docs |
|---|---|---|
| 1 | CLAUDE.md holds only what the code can't tell Claude, plus the exact test command. No folder tours, no all caps, no "think hard"; every rule says why. | The post's own guidance; `/doctor prompt-audit` proposes edits for the model you run. Not checked in docs. |
| 2 | Delete stale allow rules; put trusted repos and hosts in `autoMode` in `~/.claude/settings.json`, keeping `"$defaults"`. | Confirmed: `autoMode` is read only from user settings, managed settings or `--settings`, never from a repo's `.claude/settings*.json`. Omitting `"$defaults"` drops the built-in rules. Broad rules like `Bash(*)` are dropped in auto mode, but narrow ones such as `Bash(git push *)` still approve before the classifier sees the command; `autoMode.classifyAllShell: true` suspends them. |
| 3 | Deny rules in the repo's `.claude/settings.json` for secrets and for commands that can't be undone; `Read(~/.ssh/**)`-style rules in your own settings. | Confirmed: rules are checked deny, then ask, then allow, and a deny match never reaches the classifier. Read/Edit deny rules also cover shell commands Claude Code recognises (`cat`, `head`, `tail`, `sed`, `tee`) and redirects. Bash rules match command text only, so `sh -c '...'` or another spelling gets past them. `/.env` anchors at the settings file's project; a bare `.env` matches at any depth. |
| 4 | Sandbox on, strict: `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, `autoAllowBashIfSandboxed: false`, tokens in `sandbox.credentials.envVars`. Never a test runner in `excludedCommands`. | Confirmed, with two details: the docs say plainly it isn't a security boundary, and in auto mode a command the sandbox blocked can be rerun outside it without asking unless unsandboxed retries are off. From v2.1.345, auto-allow no longer approves commands in auto mode; v2.1.341+ hides common credential locations by default. Linux/WSL2 need bubblewrap and socat; native Windows has no sandbox. |
| 5 | Long sessions in the cloud: Limited network with only the hosts you need, a setup script under about five minutes, test values as variables, real keys only as network secrets with the smallest scope, default branch protected. | Not re-checked here beyond the post. |
| 6 | Acceptance tests written and reviewed before the code; a `verify` skill that really runs the project; `scripts/check.sh` that works from a fresh Ubuntu clone and exits non-zero on any failure. | The post's guidance. |
| 7 | A Stop hook that runs check.sh, turns any failure into exit 2 with the output on stderr, and gives up after three tries. Edit deny rules protect the hook, the settings files, check.sh and the acceptance tests. | Confirmed: exit 2 on Stop prevents stopping and Claude gets stderr as the reason; any other non-zero code is a non-blocking error, so a test runner's exit 1 lets Claude stop. Default hook timeout is 600 s. Command hooks accept `args` (no shell) and can print `systemMessage`. |
| 8 | CI runs check.sh on every PR with no `if:` and no deploy secrets; CODEOWNERS covers everything that decides what passes; branch rules require the PR, the job by name, code-owner review, resolved conversations and an up-to-date branch, for admins too. | GitHub behaviour, not re-checked here. A skipped job counts as passed, which is why there's no `if:`. |
| 9 | A Claude reviewer on every PR with a short REVIEW.md: what failure means here, file:line evidence, skip what CI checks, at most five nits. | The post reports one PR going through more than fifty review-and-fix rounds overnight without a nit cap. Claude Ship details are in [claude-ship.md](claude-ship.md). |
| 10 | Project threads in the cloud don't load the repo's deny rules or hooks, so project instructions say what "done" means and what is off limits, and CI catches the rest. | Not re-checked here beyond the post. |

Also from the docs: an `ask` rule such as `Bash(git push *)` doesn't match `git -C dir push`; a
boundary you state in conversation ("don't push until I've seen it") is honoured by the
classifier but can disappear in a compaction, so make it a rule. `/auto-mode-setup` writes a
draft to `~/.claude/settings.json` and doesn't run in cloud sessions.

## The claims to read carefully

- **The 14% vs 89% study.** People caught a planted dangerous command in about 14% of sessions;
  auto mode blocked 89% of the same commands. These were planted on purpose, so they compare
  catch rates, not how often such a command occurs. Auto mode lowers risk; it doesn't remove it.
  Not independently checked.
- **"Turn on the sandbox."** Good for mistakes, not for a malicious dependency that's determined
  to get out. Run untrusted code in a container, VM or cloud session instead.
- **Auto-fix and `/ship`.** They answer review comments as you and can resolve conversations;
  read the ones closed without a fix, and don't turn auto-fix on where a comment can start a
  deploy.

## In this kit

| Point | Use |
|---|---|
| 1 | `longrun.py hard-rules` lists never/always/must lines with a suggested owner; `agent-setup-audit` flags generic advice and size |
| 2-4, 6-9 | `longrun.py audit` (ten points, file:line); `agent-setup-audit` for MCP, subagents and `--untrusted` clones |
| 6-7 | `longrun.py init --write` (on-stop.sh, check.sh, verify skill, CODEOWNERS, CI, REVIEW.md, prompt.txt), then `longrun.py hook-test` |
| 9 | [claude-ship.md](claude-ship.md) and `templates/claude-ship/` |
| long builds | `harness-starter` (locked feature list, separate evaluator) |
| 10 | `templates/project-instructions.md` in the skill |

## This repo, audited with its own tool (2026-12-18)

`longrun.py audit .` on top30ongithub first found: no CLAUDE.md, no deny rules, no Stop hook, no
`scripts/check.sh` (CI ran its steps inline in `ci.yml`), no CODEOWNERS. Review (REVIEW.md with
a nit cap) and auto mode were fine. Since then, `scripts/check.sh` runs every check and finds
the tests itself, CI calls it, and `.github/CODEOWNERS` covers the files that decide what
passes. Still open, on purpose: deny rules and a Stop hook (only needed once cloud sessions
work here unattended). Branch rules are now two importable rulesets in `.github/rulesets/`:
`protect-main.json` (no deletion, no force push, no bypass) and `pr-and-ci.json` (pull request
plus the CI job `check` from GitHub Actions, linear history). With one owner it requires no
review, since a code-owner review would block your own PRs, and it lets GitHub Actions bypass
it so the nightly refresh job can still push to `main`.

## For a data team

- check.sh for a dbt repo: `sqlfluff lint models`, `dbt build --select state:modified+ --target
  ci` against a CI schema with test data, plus the reconciliation checks (row counts, keys) from
  the `harness-starter` feature list. Leave full-refresh builds to CI.
- Deny rules worth adding: `Bash(dbt run --target prod*)`, `Bash(snow sql *)` against production
  connections, `Read(~/.dbt/profiles.yml)`, `Read(~/.snowflake/**)`; read-only roles for anything
  a session can reach.
- In the cloud environment, warehouse credentials only as a network secret scoped to a dev
  account, never as environment variables Claude can read.

## Sources

- Lydia Hallie, "Rethinking Claude Code best practices", Anthropic, 2026-12-16 (shared as a page
  export; paraphrased here).
- Claude Code docs, read 2026-12-18: [Configure auto mode](https://code.claude.com/docs/en/auto-mode-config),
  [Configure permissions](https://code.claude.com/docs/en/permissions),
  [Bash sandboxing](https://code.claude.com/docs/en/sandboxing),
  [Set up Bash sandboxing](https://code.claude.com/docs/en/sandbox-setup),
  [Hooks](https://code.claude.com/docs/en/hooks).
