# Agentic AI from Scratch, checked (January 2027)

Built from a post calling [Agentic AI from Scratch](https://github.com/Ramakm/agentic-ai-from-scratch)
(MIT, by Ramakrushna Mohapatra) "the most dangerous free agentic engineering curriculum". I cloned
the repo (commit `9bafead`, December 22, 2026), read the lessons, and checked the claims. This page
says what's real, what to correct, which 41 lessons a data engineer should take, and which top30
skill puts each phase to work.

**Verdict:** a real, well-built course, and the hype undersells its best feature: every lesson runs
offline against a scripted fake model, so the code is testable without an API key. Two things to
know: the capstone's MCP client is written for an older MCP version than the course's own MCP
phase, and the newest phases (13 to 15, added in December) are the least tested.

## How to use this

1. Read [the checks](#checks-and-corrections).
2. Take [the route](#a-route-for-a-data-engineer), not all 163 lessons. It skips what AI
   Engineering from Scratch already covered.
3. Before the capstone, apply [the MCP fix](#the-capstone-mcp-fix).
4. Use the [top30 map](#where-top30-puts-each-phase-to-work) to carry each phase into real work.
5. Try the [self-checks](#self-check).

## Checks and corrections

| The post says | Checked against | Verdict |
|---|---|---|
| 163 lessons, 16 phases | the repo at `9bafead` | true: 163 lesson folders, each with `docs/en.md`, code with tests (172 test files), a quiz and an artifact in `outputs/` |
| Every lesson: problem, build it, use it, ship an artifact | the lesson docs | true: all 163 have The Problem, Build It, Use It and Ship It sections |
| You write the loop before any framework | lesson 03.01 and phase 09 | true: the loop is a standard-library while-loop with a step limit; frameworks wait until phase 09 |
| Works with local models via Ollama | the lesson code | true, and better: each lesson defaults to a scripted fake model, and `AGENT_BASE_URL` points it at Ollama or any OpenAI-compatible endpoint |
| Raw HTTP through to a production harness | the curriculum | true: phase 00 calls the API by hand; phase 15 builds a harness with memory, MCP, subagents, permissions and evals |
| The 45 numbered lessons | the curriculum | they're the post's picks across phases, not lesson numbers: its "10, the agent loop in 120 lines" is lesson 03.01 |
| (implied) it's all finished | the course site ([site](https://agentic-ai-from-scratch.vercel.app/)), fetched December 31 | the site's header showed "4 live", while the repo has every lesson written. An earlier check (November 26) ran 135 of 137 lesson test suites green offline for phases 0 to 12; phases 13 to 15 came later and I haven't run them |
| MCP from scratch | lessons 07.01 to 07.11 and 15.04 to 15.08 | phase 07 teaches the current 2026-07-28 spec; the capstone from 15.04 on still speaks 2025-06-18. See below |

It also copies the layout of AI Engineering from Scratch (the same lesson folders, quiz format and
tutor skill names), so a tutor built for one can run the other.

## The capstone MCP fix

MCP version `2026-07-28` is the current spec ([versioning](https://modelcontextprotocol.io/docs/learn/versioning)).
It made the protocol stateless: every request carries its version, servers must answer
`server/discover`, and an unsupported version is rejected
([changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)). The course's
own lesson 07.06 server does exactly that: it accepts only `2026-07-28` and answers `2025-06-18`
with error `-32022`.

The capstone's client (`harness/mcp.py` in lessons 15.04 to 15.08) hard-codes
`PROTOCOL_VERSION = "2025-06-18"` and opens with the old `initialize` handshake, and its sample
servers answer the same way. So the capstone works against its own sample servers but not against
the server you built in phase 07.

Before lesson 15.04: rewrite the client to send `2026-07-28` in each request's `_meta` and the
`MCP-Protocol-Version` header, call `server/discover` instead of `initialize`, and test it against
your phase 07 server. Lessons 07.05 and 07.06 show both halves.

## A route for a data engineer

For building and reviewing data agents, skipping what's already done in AI Engineering from
Scratch (evals basics, prompt-injection defence, managed platforms, observability) and the parts
a daily Claude Code user won't need to rebuild (setup, frameworks tour, coding-agent internals,
voice and UI). Lesson numbers are phase.lesson; minutes are the course's own estimates.

**1. The loop you can review** (11 lessons, about 8.2 h): the parts a reviewer of a data agent has to understand.

| Lesson | Title | Minutes |
|---|---|---|
| 02.02 | Tool schemas from first principles | 50 |
| 02.03 | Writing a tool dispatcher | 60 |
| 02.05 | Tool errors as observations | 40 |
| 02.07 | Idempotency and side effects | 40 |
| 02.08 | Human approval gates | 45 |
| 02.09 | Tool results that fit the context | 40 |
| 03.01 | The agent loop in 120 lines | 60 |
| 03.03 | Stop conditions & max steps | 35 |
| 03.06 | Retries, backoff & recovery | 45 |
| 03.11 | Cost and step budgets | 35 |
| 03.12 | Debugging a stuck loop | 45 |

**2. Context and retrieval over your data** (7 lessons, about 5.2 h): what the agent sees, and finding the right rows and documents.

| Lesson | Title | Minutes |
|---|---|---|
| 04.01 | Context is the program | 40 |
| 04.09 | Context compaction | 45 |
| 04.11 | Memory poisoning & hygiene | 40 |
| 05.01 | Naive RAG and where it breaks | 45 |
| 05.03 | Hybrid search: BM25 + vectors | 55 |
| 05.06 | Retrieval as a tool | 45 |
| 05.10 | Evaluating retrieval quality | 45 |

**3. MCP for data tools** (5 lessons, about 4.3 h): a server and a client by hand, remote transport, auth, pitfalls.

| Lesson | Title | Minutes |
|---|---|---|
| 07.03 | Build an MCP server from scratch | 60 |
| 07.05 | Build an MCP client | 55 |
| 07.06 | Streamable HTTP transport | 50 |
| 07.07 | Auth for remote servers | 50 |
| 07.11 | MCP security pitfalls | 45 |

**4. Evals and safety (already in your queue)** (9 lessons, about 7.7 h): the nine lessons queued in November.

| Lesson | Title | Minutes |
|---|---|---|
| 11.03 | Trajectory evaluation | 50 |
| 11.04 | LLM-as-judge, carefully | 50 |
| 11.06 | Tracing with OpenTelemetry | 50 |
| 11.10 | Building an eval harness | 70 |
| 12.01 | The agent threat model | 45 |
| 12.02 | Prompt injection, direct & indirect | 55 |
| 12.03 | Data exfiltration paths | 45 |
| 12.04 | Least-privilege tools | 40 |
| 12.10 | Red-teaming your agent | 55 |

**5. Running it in production** (5 lessons, about 3.8 h): durable jobs, queues, caching, cost, rate limits.

| Lesson | Title | Minutes |
|---|---|---|
| 13.02 | Durable execution | 55 |
| 13.03 | Queues, workers & long jobs | 50 |
| 13.04 | Prompt caching & latency | 45 |
| 13.05 | Cost control at scale | 40 |
| 13.09 | Rate limits & backpressure | 40 |

**6. Capstone, with one fix** (4 lessons, about 4.2 h): your own harness; set its MCP client to the current spec first.

| Lesson | Title | Minutes |
|---|---|---|
| 15.02 | The core loop & tool registry | 70 |
| 15.04 | MCP client integration | 60 |
| 15.06 | Permissions & sandbox | 60 |
| 15.07 | Evals & traces | 60 |

Total: 41 of 163 lessons, about 34 hours of the course's own estimate.

Skip unless you need them: phases 00 and 01 (setup and LLM basics), 06 (planning), 08
(multi-agent), 09 (frameworks; take 09.09 "Choosing (or skipping) a framework" if a framework is
on the table), 10 (coding agents) and 14 (agent UX).

## Where top30 puts each phase to work

| Phase | top30 skill or guide |
|---|---|
| 02 Tool use | [`agent-card`](../../plugins/top30-agents/skills/agent-card/) (least access per tool) |
| 03 The agent loop | [`agent-loop`](../../plugins/top30-agents/skills/agent-loop/), [`software-factory`](../../plugins/top30-agents/skills/software-factory/) (the same-problem brake) |
| 04 Memory and context | [`context-audit`](../../plugins/top30-aieng/skills/context-audit/), [`agent-memory-audit`](../../plugins/top30-aieng/skills/agent-memory-audit/) |
| 05 Agentic RAG | [`rag-eval`](../../plugins/top30-aieng/skills/rag-eval/) |
| 07 MCP | [`mcp-server-lint`](../../plugins/top30-aieng/skills/mcp-server-lint/) |
| 08 Multi-agent | [`agent-graph-designer`](../../plugins/top30-agents/skills/agent-graph-designer/) |
| 09 Frameworks | [`agent-pattern-picker`](../../plugins/top30-agents/skills/agent-pattern-picker/) |
| 10 Coding agents | [`harness-starter`](../../plugins/top30-agents/skills/harness-starter/) |
| 11 Evals | [`skill-evals`](../../plugins/top30-agents/skills/skill-evals/), [`llm-judge`](../../plugins/top30-aieng/skills/llm-judge/) |
| 12 Safety | [`prompt-clinic`](../../plugins/top30-agents/skills/prompt-clinic/), [`agent-setup-audit`](../../plugins/top30-agents/skills/agent-setup-audit/) |
| 13 Production | [`software-factory`](../../plugins/top30-agents/skills/software-factory/) (cost per merged change), [`context-audit`](../../plugins/top30-aieng/skills/context-audit/) (cache breakers) |
| 15 Capstone | [`harness-starter`](../../plugins/top30-agents/skills/harness-starter/) |

Vocabulary for all of it: the [AI words guide](../ai-words/).

## Self-check

<details><summary>Your agent loop has no tool calls in the model's reply. What should happen, and what's the safety net?</summary>

No tool calls means the model is answering: stop and return it. The step budget (`max_steps`) is
the safety net for loops that never reach an answer, not the normal way out.
</details>

<details><summary>The capstone client connects to its sample server but your phase 07 server answers -32022. Why?</summary>

The capstone client sends MCP version 2025-06-18; the phase 07 server only accepts 2026-07-28 and
rejects other versions, as the current spec requires. Update the client, not the server.
</details>

<details><summary>A query tool returns 40,000 rows into the agent's context. Which lesson, and what's the fix?</summary>

02.09 "Tool results that fit the context": select only the fields needed, filter and sort inside
the tool, return a page with a total and a cursor, and let the agent ask for the next page.
</details>

<details><summary>Why does it matter that every lesson runs against a scripted model first?</summary>

The loop becomes deterministic, so the tests prove the code works before a real model's
randomness is involved; then you swap in Ollama or an API to see real behaviour.
</details>

## Sources

- The repo, cloned at commit `9bafead` (December 22, 2026), and its `curriculum.json` for lesson
  titles and minutes.
- The course site, fetched December 31, 2026.
- The MCP versioning page and 2026-07-28 changelog linked above.
