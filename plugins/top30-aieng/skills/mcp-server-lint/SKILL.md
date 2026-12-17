---
name: mcp-server-lint
description: Review an MCP server's source before you install, run or ship it. Static checks on Python (FastMCP / official SDK) and TypeScript servers - tools with no or thin descriptions, untyped or undescribed parameters, too many tools, near-duplicate tools, write or send tools with no destructiveHint or confirm step, list tools with no limit, stdout logging that corrupts a stdio server, HTTP bound to 0.0.0.0 with no auth, hard-coded secrets, shell and eval injection, SQL built from strings, and file paths opened without a root check. Then designs the tool surface (tools vs resources vs prompts, naming, returns). Use when building an MCP server, "review my MCP server", "is this MCP server safe to install", "why does the agent pick the wrong tool", "MCP server keeps disconnecting", "/mcp-server-lint". Not for a repo's MCP client config (agent-setup-audit) or for a running server's traffic.
---

# mcp-server-lint

An MCP server is two things at once: an API a model chooses from by reading descriptions, and
code that runs with your credentials on input a model wrote. Both fail in predictable ways. This
skill reads the source, never runs it, and reports both kinds.

From *MCP: The Illustrated Guidebook* (Daily Dose of DS, 2025: host, client, server; tools,
resources, prompts; the M x N integration problem) and Anthropic's "Effective context
engineering for AI agents" on tool design. Original text and code; rules and design notes in
[references/rules.md](references/rules.md).

Script: `S="python3 ${CLAUDE_PLUGIN_ROOT}/skills/mcp-server-lint/scripts/mcp_lint.py"` (standard
library; parses Python with `ast`, TypeScript with patterns; never imports or starts the server).

## 1. Find the server source

Ask for the repo or folder. For a third-party server, clone it at the exact version (tag or
commit) that would be installed, not the default branch. Check the entry point is in scope:
`grep -rlE "FastMCP|McpServer|@mcp.tool|server.tool\(" <folder>`.

## 2. Run the linter

```bash
$S path/to/server --fail-on error
```

Expect a count of tools, resources and prompts, then findings with file:line. Errors (exit 1):
S01 tool with no description, S07 stdout writes in a stdio server, S09 secrets, S10 shell or eval
injection. Warnings: S02 thin descriptions, S03 untyped parameters, S04 over 20 tools, S05
near-duplicate tools, S06 write/send tools with no destructiveHint or confirm, S08 open HTTP bind,
S11 SQL from strings, S12 unchecked file paths. Info: S03b undescribed parameters, S13 lists with
no limit, S15 tool names. `examples/bad/` trips each rule; `examples/good/server.py` is clean.

## 3. Read what the linter can't

The linter sees patterns, not intent. Open each tool and check: what credentials it runs with,
what it can change, what it sends outside, and what a model could do by calling it with hostile
arguments (indirect prompt injection arrives through tool results too). For a third-party server,
also check its dependencies and any network calls at import time. Run the read-only
`mcp-server-reviewer` agent for this pass and keep its ranked findings.

## 4. Shape the tool surface

Use [references/rules.md](references/rules.md): one job per tool, names with a shared prefix,
descriptions that say when to use it and what it returns, typed and described parameters,
bounded results, read-only by default, destructive tools annotated and confirmed, data the host
should control exposed as resources, reusable workflows as prompts. Compare with
`examples/good/server.py`, then re-run `$S path/to/server --fail-on warning` after the changes.
Check: someone who hasn't seen the code can pick the right tool for five sample requests from the
descriptions alone.

## 5. Report

Return: install / install after fixes / don't install, the findings by severity with the fix for
each, and what was not checked (dependencies, runtime behaviour, the host's permission settings).
Attach the machine-readable list, `$S path/to/server --json > mcp-lint.json`, and check every
error in it appears in the report with a fix or an accepted-risk note.

## When it fails

| Symptom | Fix |
|---|---|
| `no tool, resource or prompt definitions found` | Point at the folder with the server code; dynamic registration (loops, plugins) isn't detected, so read it by hand |
| `does not parse` | The file is for a newer Python or isn't Python; lint the rest and read that file by hand |
| False S07 on a print to a log file | It has `file=`? Then it isn't flagged; otherwise use `logging` and ignore with a note |
| TypeScript tool missed | Registration through a helper or a loop; list the tools by hand and review them with step 3 |
| Server disconnects on start | Usually S07: something prints to stdout before or during the handshake |

## Don'ts

- Don't run an unreviewed server with your credentials or production data.
- Don't call a server safe because the linter is clean; say what was and wasn't checked.
- Don't paste real secrets found by S09 into the report; name the file and line and say rotate.
