# Context engineering principles, mapped to audit rules

Paraphrased from the sources listed at the end; checked 2026-12-16.

## Keep the front of the context identical (C01, C02, C05)

The prompt cache reuses work only for a prefix that is byte-identical to an earlier request. One
changed character, such as a timestamp near the top, re-bills everything after it. In agents the
input is often around a hundred times the output, so the cache decides most of the bill and the
time to first token; Manus reports cached input on one provider costing a tenth of uncached.

- Put the date, user name, request id and anything else per-request in the latest user message.
- Serialize tool inputs and results with sorted keys (`json.dumps(x, sort_keys=True)`).
- Where the provider needs explicit cache breakpoints, put one at least at the end of the system
  prompt, and remember entries expire (minutes by default).
- Self-hosting: turn on prefix caching and route a session's requests to the same worker.

## Don't add or remove tools mid-session (C03, C09)

Tool definitions sit at the front, so any change re-bills the rest, and earlier calls that name a
vanished tool confuse the model. Keep one fixed set and restrict what the model may pick by state:
`tool_choice`, a response prefill up to the tool name, or constrained decoding. Shared prefixes
(`browser_`, `shell_`, `db_`) make "only this group" easy to enforce.

## Fewer, clearer tools (C10)

If an engineer can't say which tool fits a situation, the model can't either. Each tool should do
one thing, say when to use it and what it returns, and take descriptive, unambiguous parameters.
Return only what the next step needs; large raw payloads are the main source of context bloat.

## Append-only history, deliberate compaction (C04, C07)

Rewriting old turns breaks the cache and can drop evidence. Compact on purpose instead:

1. **Tool-result clearing** (lightest): replace old raw results with a stub that keeps the path,
   URL or query, so the agent can fetch them again. Manus calls this restorable compression.
2. **Summarizing compaction**: near a threshold, summarize the history (decisions, open bugs,
   current state, files touched) and start a fresh window with the summary plus the latest few
   items. Tune the summary prompt for recall first, then precision, on real long traces.
3. **Session filtering** for chat agents: keep the last N turns plus a running summary, and drop
   tool outputs that no longer matter (Google's whitepaper lists token, turn and recursive
   summarization triggers).

## Keep the wrong stuff in (C12)

Failed calls and their error messages are evidence the model learns from within the session.
Scrubbing them invites the same mistake again. Retry with the error visible.

## Avoid falling into a rut (C08, C08b)

Models imitate the pattern in their context. Long runs of near-identical action/result pairs make
an agent repeat itself (Manus's example: reviewing a batch of resumes). Vary result templates a
little, let a tool take a list instead of being called twenty times, and cache repeated lookups.

## Recite the plan (C11)

In runs of dozens of tool calls, the goal drifts out of attention. Having the agent keep a todo
or notes file and rewrite it as it goes pushes the plan back to the end of the context, where it
gets attention. The same notes survive compaction and context resets.

## Just-in-time retrieval and sub-agents

Instead of loading everything up front, give the agent lightweight references (paths, saved
queries, links) and tools to open them when needed; names, folder structure and sizes are
signals it can use. Hybrid works well: load a small stable core (like CLAUDE.md) up front, fetch
the rest on demand. For wide searches, a sub-agent explores in its own window and returns a
summary of one to two thousand tokens, so the lead agent's context stays clean.

## Which long-run technique

| Task shape | Technique |
|---|---|
| Long back-and-forth conversation | compaction |
| Iterative work with milestones | notes or todo file |
| Broad research, parallel exploration | sub-agents returning summaries |

## Sources

- Anthropic Applied AI team, "Effective context engineering for AI agents", 2025-09-29,
  https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Yichao "Peak" Ji, "Context Engineering for AI Agents: Lessons from Building Manus", 2025-07-18,
  https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
- Kimberly Milam and Antonio Gulli, "Context Engineering: Sessions, Memory", Google whitepaper,
  November 2025.
- Pratik Bhavsar, *Mastering Multi-Agent Systems* (Galileo), chapter 5: redundant retrieval calls
  and context loss across handoffs.
