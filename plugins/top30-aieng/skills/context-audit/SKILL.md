---
name: context-audit
description: Audit the context an LLM agent actually sends, from its request log - prompt-cache breakers (timestamps or ids in the system prompt, tools added or removed mid-session, edited history, JSON keys in unstable order), the estimated prefix reuse and measured cache hit rate, a token budget by component (system, tools, history, tool results), stale tool output still sent every turn, errors scrubbed from history, repeated identical tool calls, bloated or overlapping tool sets, and long runs with no plan restated. Then picks fixes (compaction, tool-result clearing, notes files, sub-agents, just-in-time retrieval). Use when an agent is slow or expensive, "cache hit rate is low", "agent forgets the goal", "context window fills up", "too many tools", "context engineering review", "/context-audit". Not for one Claude Code session transcript (session-doctor) or a single prompt's wording (prompt-clinic).
---

# context-audit

Context is everything the model sees on a call: system prompt, tool definitions, retrieved text,
history and tool results. In agents it grows every step while the output stays short, so input
tokens dominate cost and latency, and the prompt cache only helps when the front of the context
stays byte-identical. This skill reads what the agent really sent and finds what breaks that.

From Anthropic's "Effective context engineering for AI agents" (Sep 2025), "Context Engineering
for AI Agents: Lessons from Building Manus" (Yichao Ji, Jul 2025), Google's "Context Engineering:
Sessions & Memory" whitepaper (Nov 2025), and *Mastering Multi-Agent Systems* (Galileo) on
redundant tool calls. Original text and code; principles in
[references/principles.md](references/principles.md).

Script: `C="python3 ${CLAUDE_PLUGIN_ROOT}/skills/context-audit/scripts/ctx_audit.py"` (standard
library, reads a log, never calls a model).

## 1. Get a request log

Ask for one session's model requests as sent, one JSON object per line: `system`, `tools`,
`messages` and, if the API returned it, `usage`. Sources: a logging proxy, the SDK's debug log,
LangSmith/Langfuse/Phoenix export, or a two-line hook in the agent that appends
`json.dumps(request)` to a file. Anthropic and OpenAI shapes both work. Check the first line
parses: `python3 -c "import json,sys; json.loads(open(sys.argv[1]).readline())" requests.jsonl`.
Scrub secrets and customer data before sharing it.

## 2. Run the audit

```bash
$C audit requests.jsonl --stale-after 10 --big 1500
```

The header shows estimated prefix reuse between consecutive requests and, when `usage` is in the
log, the measured cache hit rate. Findings, worst first:

| Rule | Severity | Finds |
|---|---|---|
| C01 | error | timestamp, UUID, date or request id in the system prompt or tool definitions |
| C02 | error | system prompt changed between requests of one session |
| C03 | warning | tools added, removed or edited mid-session |
| C04 | warning | an earlier message rewritten (history not append-only); info when history shrinks |
| C05 | warning | the same tool's input serialized with different key orders |
| C07 | info | a big tool result many messages old, still re-sent every turn |
| C08 / C08b | warning / info | identical tool call repeated; one tool called 5+ times in a row |
| C10, C10b-d | warning / info | over 20 tools, near-duplicate descriptions, thin descriptions, undocumented params |
| C09 | info | tool names with no shared prefixes (hard to restrict by group) |
| C11 | info | 30+ tool calls and no plan or todo restated near the end |
| C12 | warning | an error result removed or rewritten |

Exit 1 at `--fail-on` (default error), so it can run in CI against a recorded session. Compare
with `examples/requests.jsonl` (every rule fires) and `examples/requests-clean.jsonl` (none).

## 3. See where the tokens go

```bash
$C budget requests.jsonl --index -1
```

Expect tokens and share for tools, system, user text, assistant text, tool calls and tool results
in the last (or `--index N`) request. Tool results over half the context is the usual finding:
return less from tools (fields, limits, summaries) and clear old results.

## 4. Pick fixes

Map each finding to a fix in [references/principles.md](references/principles.md). In order of
payoff, usually: make the prefix stable (C01, C02, C05), stop tool churn (C03), shrink tool
results and clear stale ones (C07, budget), cut and sharpen the tool set (C10), then long-run
structure: a todo or notes file the agent rewrites (C11), compaction at a threshold, and
sub-agents that return short summaries for wide searches. For a design-level review of the agent
code itself, run the read-only `context-reviewer` agent with this audit's output. Save the
baseline first, `$C audit requests.jsonl --json > audit-before.json`, and check that every
finding you plan to fix has a named change and an expected effect (fewer tokens, higher reuse).

## 5. Re-measure

Record a new log after the change and re-run step 2:
`$C audit requests-after.jsonl --json > audit-after.json`. Report before and after: prefix reuse or
measured cache hit, tokens per request, and finding counts. Check task success on the same
inputs too; a smaller context that drops what the agent needed is a regression.

## When it fails

| Symptom | Fix |
|---|---|
| `is not JSON` on line N | The log has text lines or truncated objects; log one `json.dumps` per request |
| Prefix reuse low with no C01-C05 findings | Requests from different sessions are interleaved; add a `session` field |
| Measured cache hit 0% though the prefix is stable | Caching isn't on (no `cache_control` / provider setting), or the prefix is under the model's minimum cacheable length |
| C04 on every request | The framework re-renders history (summaries, trimmed tool output) each turn; make that a single compaction step |
| C08 on legitimate polling | Expected for status checks; give the poll a backoff and note it in the tool description |

## Don'ts

- Don't share raw logs outside the team before scrubbing secrets and customer data.
- Don't remove tool results that can't be fetched again; keep a pointer (path, URL, query).
- Don't treat these heuristics as verdicts: read the flagged request before changing code.
