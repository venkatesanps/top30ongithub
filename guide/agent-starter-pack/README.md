# The 15-agent starter pack, audited (December 2026)

A popular post recommends 15 Claude Code subagents from
[davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) (MIT,
source 108 in this repo) as a dev-team starter pack: save them in `.claude/agents/`, review
their model and tools settings, restart. This page does that review for you, with
[`setup_audit.py agents`](../../plugins/top30-agents/skills/agent-setup-audit/), against the
files as of 4 December 2026.

**Verdict: install the five or six you'll use, not all fifteen, and edit three settings
first.** The agents are reasonable, but:

- **Their descriptions cost about 9,300 tokens in every session.** Claude Code lists every
  installed agent's description to the main session so it can pick one, used or not. Twelve
  of the fifteen carry 1,500 to 5,300 characters, mostly three or four worked examples each.
  All fifteen together: 37,377 characters. Our own 34 agents total about 4,000 tokens.
- **The reviewer can edit.** `code-reviewer` has Write and Edit, so it can change the code it
  is judging. `security-auditor` gets it right: Read, Grep and Glob only.
- **One model is pinned to a version.** `debugger` says `model: claude-sonnet-4-5`; use
  `sonnet` so it follows upgrades. Eight have no `model` line and run on Claude Code's default
  for subagents.
- **Some will start on their own.** `database-architect` ("MUST BE USED for any database
  schema work, including small changes"), `backend-architect` and `test-engineer`
  ("PROACTIVELY") will be picked for small edits too, each a separate run with its own cost.
- **Web pages next to the shell.** `ai-engineer`, `prompt-engineer` and
  `documentation-expert` have WebSearch or WebFetch beside Write and Bash, so a page they
  read can steer what they write or run. Keep permissions on ask for them.

## Agent by agent

| # | Agent | Tools | Model | Description | Verdict |
|---|---|---|---|---|---|
| 01 | task-decomposition-expert | Read, Glob, Grep, WebSearch | sonnet | 3,262 chars | Keep; read-only, good start. Trim the examples. |
| 02 | ui-ux-designer | Read, Grep, Glob, WebFetch | default | 488 chars | Keep if you build UI; the tidiest of the fifteen. |
| 03 | frontend-developer | Read, Write, Edit, Bash, Glob, Grep | default | 3,012 chars | Keep if you build UI; set `model: sonnet`. |
| 04 | backend-architect | Read, Write, Edit, Bash, Grep, Glob | default | 2,041 chars | Optional; drop "PROACTIVELY" so it waits to be asked. |
| 05 | database-architect | Read, Write, Edit, Bash, Glob, Grep | inherit | 1,490 chars | Remove "MUST BE USED ... small changes" or it takes over every schema edit. Snowflake teams: `snowflake-de-team` in this repo instead. |
| 06 | ai-engineer | adds WebSearch | sonnet | 3,310 chars | Optional; web plus Bash and Write, keep permissions on ask. |
| 07 | prompt-engineer | adds WebSearch | sonnet | 3,785 chars | Overlaps `prompt-clinic` here; pick one. |
| 08 | context-manager | Read, Write, Edit, Glob, Grep | default | 5,300 chars | Skip. The most expensive description (about 1,300 tokens) for "shared state across agents", which Claude Code subagents don't have: each starts fresh and returns one result. |
| 09 | debugger | Read, Write, Edit, Bash, Glob, Grep | claude-sonnet-4-5 | 1,941 chars | Keep; change the model to `sonnet`. |
| 10 | test-engineer | Read, Write, Edit, Bash | default | 170 chars | Keep, but it's 930 lines of instructions loaded on every run; trim to your stack. Drop "PROACTIVELY". |
| 11 | code-reviewer | Read, Write, Edit, Bash, Glob, Grep | default | 2,796 chars | Make it read-only (Read, Grep, Glob, Bash), or use this repo's read-only `code-reviewer` (six lenses, `file:line` findings). Don't install both under one name. |
| 12 | performance-engineer | Read, Write, Edit, Bash, Glob, Grep | default | 2,434 chars | Optional. |
| 13 | security-auditor | Read, Grep, Glob | default | 3,028 chars | Keep; correctly read-only. |
| 14 | devops-engineer | Read, Write, Edit, Bash, Glob, Grep | default | 3,462 chars | Optional; it edits CI and deploy files, keep permissions on ask. |
| 15 | documentation-expert | adds WebFetch, WebSearch | default | 858 chars | Keep if you write docs; permissions on ask. |

## Install the ones you want, safely

```bash
# 1. get the files without installing anything
git clone --depth 1 https://github.com/davila7/claude-code-templates /tmp/cct
A=/tmp/cct/cli-tool/components/agents

# 2. copy only the agents you'll use
mkdir -p .claude/agents
cp $A/ai-specialists/task-decomposition-expert.md $A/development-tools/debugger.md \
   $A/development-tools/test-engineer.md $A/security/security-auditor.md .claude/agents/

# 3. audit them before restarting Claude Code
python3 plugins/top30-agents/skills/agent-setup-audit/scripts/setup_audit.py agents .claude/agents
```

Then edit what the audit flags: `model: sonnet` in `debugger.md`, remove "PROACTIVELY" from
`test-engineer.md`, and cut each description to a sentence or two on what it does and when.
Restart Claude Code to load them, and call one by name with a focused
task, as the post says.

## What the post gets right

Ask for an agent by name with one focused task; start with task decomposition, then build,
then test. And "review their model/tools settings" is the step most people skip: it's where
the problems above are.

Sources: the agent files in davila7/claude-code-templates (`cli-tool/components/agents/`,
commit pinned in `sources/108-claude-code-templates`); Claude Code's
[subagents docs](https://code.claude.com/docs/en/sub-agents).
