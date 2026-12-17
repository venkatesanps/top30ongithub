# MCP server rules and tool-surface design

Checked 2026-12-16 against the sources at the end. Rule ids match `mcp_lint.py`.

## The pieces, briefly

- **Host**: the app the user talks to (Claude, an IDE, your agent). It owns the conversation and
  decides which servers to connect.
- **Client**: the connector inside the host that speaks MCP to one server.
- **Server**: a program that exposes capabilities in a standard way, locally (stdio) or remotely
  (Streamable HTTP).
- Server capabilities: **tools** (model-controlled actions, may have side effects), **resources**
  (application-controlled, read-only data identified by URI), **prompts** (user-chosen templates
  or workflows). MCP turns M apps x N tools integrations into M + N.

## Rules

| Rule | Severity | Why it matters | Fix |
|---|---|---|---|
| S01 no description | error | the model chooses tools by description | what it does, when to use it, when not, what it returns |
| S02 thin description | warning | same | 1-3 sentences; mention units and side effects |
| S03 untyped params | warning | the schema becomes "any"; the model guesses | type hints / zod types |
| S03b undescribed params | info | formats and allowed values unknown | `Field(description=...)`, `.describe()`, enums |
| S04 over 20 tools | warning | definitions are sent with every request; more tools, more wrong picks | split servers by job, merge overlapping tools |
| S05 near-duplicate tools | warning | ambiguous choice | merge, or say in each when to use it |
| S06 write/send with no destructiveHint or confirm | warning | clients can't warn the user; retries repeat side effects | `annotations={"destructiveHint": True}`, a confirm or dry_run parameter, idempotency |
| S07 stdout in a stdio server | error | stdout carries the JSON-RPC stream; stray output breaks the session | log to stderr |
| S08 HTTP on 0.0.0.0 with no auth | warning | anyone on the network can call your tools | bind 127.0.0.1 locally; add auth and Origin checks when remote |
| S09 secret in source | error | leaks with the code | environment or secret store; rotate |
| S10 shell / eval | error | model-written arguments become commands | argument lists, allow-lists, no eval |
| S11 SQL from strings | warning | injection through tool arguments | bound parameters; read-only role |
| S12 unchecked path | warning | `../` and symlinks escape the folder | resolve, then require it is inside the allowed root |
| S13 list without limit | info | huge results flood the context | `limit` with a small default, paging, field selection |
| S15 tool name | info | clients restrict names | 1-64 letters, digits, `_`, `-`; shared prefixes per group |

## Designing the tool surface

1. **Start from the agent's tasks, not your API.** One tool per task step the model needs, not
   one per endpoint. Fewer, higher-level tools beat many thin wrappers.
2. **Names with prefixes** (`orders_search`, `orders_cancel`) so a host can allow a group, and
   the model sees related tools together.
3. **Descriptions as instructions for a new colleague**: purpose, when to use, when not to,
   what comes back, side effects.
4. **Return what the next step needs**: ids plus a few fields, not whole records; paging for
   lists; a clear error message the model can act on (what was wrong, what to try).
5. **Read-only first.** Write tools are separate, annotated, confirmed and safe to retry.
6. **Resources for data the host should control** (files, docs, records the app attaches), and
   prompts for workflows a user picks; don't make the model call a tool to read static context.
7. **Treat tool results as untrusted input** in the host: text returned by a tool can carry
   instructions (indirect prompt injection).

## Sources

- Avi Chawla and Akshay Pachaar, *MCP: The Illustrated Guidebook* (Daily Dose of Data Science,
  2025 edition): architecture (host, client, server), tools, resources and prompts, project
  walkthroughs.
- Avi Chawla and Akshay Pachaar, *AI Engineering* (Daily Dose of Data Science, 2025 edition),
  "MCP" chapter: MCP vs function calling, core primitives, security and sandboxing.
- Anthropic Applied AI team, "Effective context engineering for AI agents", 2025-09-29: minimal,
  unambiguous tool sets and token-efficient tool results.
- Model Context Protocol specification, https://modelcontextprotocol.io/specification (tool
  annotations such as `destructiveHint`; stdio transport uses stdout for protocol messages and
  stderr for logs; Streamable HTTP servers should validate Origin and bind to localhost when
  local).
