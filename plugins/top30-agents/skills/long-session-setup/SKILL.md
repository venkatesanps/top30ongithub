---
name: long-session-setup
description: Get a repo ready for long, unattended Claude Code sessions (auto mode, cloud sessions, Project threads) - audits ten points (lean CLAUDE.md, auto-mode settings and allow rules that skip the classifier, deny rules for secrets and irreversible commands, Edit rules that protect the checks, strict sandbox, cloud environment, scripts/check.sh and a verify skill, a Stop hook that exits 2 with a retry cap, CI and CODEOWNERS over what decides "done", REVIEW.md with a nit cap), lists hard rules that should become deny rules, hooks or CI, writes starter files, and tests the Stop hook in a fresh clone. Use when someone says "set up for long-running sessions", "auto mode setup", "Stop hook", "check.sh", "hand Claude a big task overnight", "rethinking best practices", "/long-session-setup". Not for a general agent-config audit (agent-setup-audit) or multi-session feature lists (harness-starter).
---

# long-session-setup

When Claude runs for hours without you, each job you used to do in the loop needs a new owner:
the model steers, auto mode approves, deny rules and the sandbox say no, and tests, a Stop hook,
CI and a fresh reviewer check the result. This skill checks that each owner is in place and
proves the Stop hook works before you leave a session running.

From Anthropic's "Rethinking Claude Code best practices" (Lydia Hallie, 2026-12-16), checked
against the Claude Code docs; what held up and what needed a note is in
[playbooks/long-running-sessions.md](https://github.com/venkatesanps/top30ongithub/blob/main/playbooks/long-running-sessions.md). Original
templates in `templates/` (flat names, so nothing here is live in this repo).

Script: `L="python3 ${CLAUDE_PLUGIN_ROOT}/skills/long-session-setup/scripts/longrun.py"` (standard
library; `audit`, `hard-rules` and `init` without `--write` only read).

## 1. Audit the ten points

```bash
$L audit . --user-settings ~/.claude/settings.json
```

Expect one line per point (ok / gap / not checked) and findings with file:line. Errors: no deny
list, secret-looking ignored files with no Read rule, `autoMode` lists without `"$defaults"`, a
test runner in `sandbox.excludedCommands`, no Stop hook, a hook that never exits 2. Points 5
(cloud environment) and 10 (Project threads) live on claude.ai, so they print a reminder. Never
paste `~/.claude.json` or `.env` contents into the chat; the script reads settings files itself.
Check: tell the user the three riskiest gaps and why, before changing anything.

## 2. Sort the hard rules

```bash
$L hard-rules .
```

Every never/always/must line in CLAUDE.md, rules, skills and agents, with a guess: deny rule
(push, merge, deploy, secrets), hook or CI check (formatting, lint, tests), or judgment (keep as
a plain sentence, add the reason). It notes when a rule only lives in one skill or agent, since a
deny rule applies to every session. Check: the user agrees with each conversion before you write
any rule.

## 3. Write the missing files

```bash
$L init .            # what's missing
$L init . --write    # copy the templates in; never overwrites
```

It writes `.claude/hooks/on-stop.sh`, `scripts/check.sh`, the verify skill, CODEOWNERS, a CI
workflow, REVIEW.md and prompt.txt, and prints the settings to merge by hand:
`templates/settings.repo.json` into `.claude/settings.json` (deny rules + Stop hook) and
`templates/settings.user.json` into the user's own `~/.claude/settings.json` (sandbox, autoMode,
home-folder Read rules). Fill every `[...]`. Work on a new branch after `git status` shows a
clean tree, and add the deny rules last: they apply at once and block edits to the hook and
check.sh. Check: `bash -n scripts/check.sh .claude/hooks/on-stop.sh` passes and `$L audit .`
shows fewer gaps.

## 4. Prove the Stop hook works

Commit first; the test clones HEAD so ignored files (and real secrets) aren't there.

```bash
$L hook-test .
```

Expect: exit 0 with today's checks, exit 0 outside a cloud session, then exit 2 two or three
times with a failing check.sh (stderr shows the failure), then 0 with a `systemMessage` when it
gives up. It runs the repo's own check.sh, so use it only on repos you trust. Exit 1 if a failure
doesn't come back as exit 2 or Claude wouldn't see why.

## 5. Hand over the rest

What the script can't set, give the user as steps: `/doctor prompt-audit`, `/permissions` (delete
stale allow rules), `/auto-mode-setup` then `claude auto-mode critique`, `/sandbox`, branch rules
(require a PR, the CI job by name, code-owner review, resolved conversations, up-to-date branch,
include admins), deploy secrets in an environment only the default branch can use, the cloud
environment (Limited network, only needed hosts, real keys as network secrets), and project
instructions from `templates/project-instructions.md`. Check by re-running
`$L audit . --fail-on warn`, then open a PR with a deliberately failing test and confirm it can't
merge.

## When it fails

| Symptom | Fix |
|---|---|
| `user settings: not checked` | Pass `--user-settings ~/.claude/settings.json`; points 2 and 4 need it |
| Secret-looking file flagged that isn't secret | Rename it or ignore the finding with a note; the match is by name only |
| `hook-test` says the hook isn't in the committed tree | Commit `.claude/hooks/on-stop.sh` and `.claude/settings.json`, then rerun |
| `hook-test` step 1 exits 2 | Your checks fail today; fix them (or the check.sh) before relying on the hook |
| Hook runs locally and is slow | Keep the `CLAUDE_CODE_REMOTE` guard; locally the hook runs outside the sandbox |
| Claude stops though checks fail | The hook exits 1 (broken hook) or timed out (600 s default); convert to exit 2, add `timeout` |
| Cloud thread ignored the deny rules | Expected: Project threads don't load repo deny rules or hooks; CI and branch rules must catch it |

## Don'ts

- Don't edit the user's `~/.claude/settings.json` or GitHub settings; hand over snippets and steps.
- Don't put real secrets in check.sh, test env files or cloud environment variables; use fakes,
  and network secrets for real keys.
- Don't add `Bash(git push *)` to the repo's ask list: cloud sessions would wait for an approval
  nobody gives. Put it in the user's own settings if they want it.
- Don't call the sandbox a security boundary; it catches mistakes, not a determined attacker.
