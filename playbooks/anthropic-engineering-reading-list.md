# Playbook: Anthropic's engineering posts on agents, a fact-checked reading list (checked December 2026)

A widely shared post calls twenty Anthropic engineering articles a free "textbook" on building
agents and suggests reading three tonight. The list is good. It isn't a textbook: these are
separate blog posts written over two years (September 2024 to November 2026), so the older ones
describe older models. On 2026-12-17 and 2026-12-18 every link was found on Anthropic's site.
The posts now live under `anthropic.com/research/` (older links under `/engineering/` and `/news/` still
show up in search). Seven of the post's one-line summaries were checked against the articles:
three hold up and four needed a correction (below). Each article is mapped to the tool in this kit that puts it
to work.

**Status:** *Checked* means the article was opened and the post's claim compared with it.
*Listed* means the title, path and date were confirmed on Anthropic's engineering index and the
summary wasn't re-checked.

## The list

| # | Article (date) | Status | Take from it | In this kit |
|---|---|---|---|---|
| 1 | [Building effective agents](https://www.anthropic.com/research/building-effective-agents) (Dec 19, 2024) | Checked | Start with the simplest thing; workflows (chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) before autonomous agents | `agent-pattern-picker`, `agent-graph-designer` |
| 2 | [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) (Jun 2025) | Listed | A lead agent plans and spawns parallel subagents; it pays off on breadth-first questions and costs far more tokens; poor fit when agents must share context | `first-ai-team`, `agent-pattern-picker` |
| 3 | [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) (Sep 29, 2025) | Checked | Smallest set of high-signal tokens; compaction, notes files, sub-agents, just-in-time retrieval | `context-audit`, `brief-and-memory` |
| 4 | [Introducing Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) (Sep 19, 2024) | Checked | Prepend chunk context before embedding; combine embeddings with BM25; rerank. Top-20 retrieval failures fell 35% with contextual embeddings, 49% adding contextual BM25, 67% adding a reranker | `rag-eval` (`references/fixes.md`) |
| 5 | [Writing effective tools for agents, with agents](https://www.anthropic.com/research/writing-tools-for-agents) (Sep 11, 2025) | Listed | Build tools for the agent's task, not one per endpoint; evaluate them and let Claude improve the descriptions | `mcp-server-lint`, `mcp-server-reviewer` |
| 6 | [Introducing advanced tool use](https://www.anthropic.com/research/advanced-tool-use) (Nov 24, 2025) | Checked; **corrected** | Tool Search loads tools on demand, programmatic tool calling keeps intermediate results out of context, tool-use examples teach parameters | `context-audit` (C10 tool sets), `mcp-server-lint` (S04) |
| 7 | [Code execution with MCP](https://www.anthropic.com/research/code-execution-with-mcp) (Nov 4, 2025) | Checked | Call MCP tools from code so big results never pass through the model | `context-audit budget`, `mcp-server-lint` (S13) |
| 8 | [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills) (Oct 16, 2025) | Listed | Progressive disclosure: only the description is always loaded; SKILL.md and files load when the task matches | `skill-evals`, `scripts/skill_lint.py` |
| 9 | [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) (Nov 26, 2025) | Checked ([harness playbook](harness-engineering.md)) | Initializer session, feature list, progress file, one feature per session | `harness-starter` |
| 10 | [Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps) (Mar 24, 2026) | Checked ([harness playbook](harness-engineering.md)) | Planner, builder, separate skeptical evaluator | `harness-starter`, `harness-evaluator` |
| 11 | [Scaling Managed Agents: decoupling the brain from the hands](https://www.anthropic.com/research/managed-agents) (Apr 8, 2026) | Listed | The harness (brain) and the sandboxed containers (hands) scale separately | background |
| 12 | [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) (Jan 9, 2026) | Listed | Code graders, model graders and humans; grade outcomes and transcripts | `llm-judge`, `skill-evals`, `judge-auditor` |
| 13 | [Beyond permission prompts: making Claude Code more secure and autonomous](https://www.anthropic.com/research/claude-code-sandboxing) (Oct 20, 2025) | Listed | OS-level file and network isolation for shell commands | `long-session-setup` (point 4), `agent-setup-audit` |
| 14 | [How we built Claude Code auto mode](https://www.anthropic.com/research/claude-code-auto-mode) (Mar 25, 2026) | Checked; **added context** | A classifier stands in for the approver on risky actions | `long-session-setup` (points 2-3) |
| 15 | [How we contain Claude across products](https://www.anthropic.com/research/how-we-contain-claude) (May 25, 2026) | Listed | Layers of containment, each limiting the blast radius of the one before | `long-session-setup`, `agent-setup-audit --untrusted` |
| 16 | [Confidential Inference via Trusted Virtual Machines](https://www.anthropic.com/research/confidential-inference-trusted-vms) (Jun 18, 2025) | Listed | Attested environments that protect prompts and weights | background |
| 17 | [Quantifying infrastructure noise in agentic coding evals](https://www.anthropic.com/research/infrastructure-noise) (Feb 5, 2026) | Checked; **corrected** | Pin and report CPU, memory and timeouts before comparing agent scores | `llm-judge repeat`, `skill-evals` |
| 18 | [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/research/building-c-compiler) (Feb 5, 2026) | Checked; **corrected** | Parallel agents held to a test suite as the oracle | `harness-starter`, `agent-loop` |
| 19 | [Migrating our Messages API to Rust](https://www.anthropic.com/research/migrating-api-to-rust) (Nov 25, 2026) | Checked | The old system is the oracle: shadow traffic, step-by-step checkpoints, fingerprinted diffs | `long-session-setup` (acceptance tests), Oracle-to-Snowflake tools in `top30-data` |
| 20 | [Redesigning source control at Anthropic](https://www.anthropic.com/research/redesigning-source-control) (Oct 13, 2026) | Checked; **corrected** | When agents multiply merges, source control becomes the bottleneck | background |

## What the post got wrong or left out

| # | The post says | The article says |
|---|---|---|
| 6 | "programmatic calls across 1,000+ tools" | No 1,000 figure; it talks about agents working across hundreds or thousands of tools. Its numbers: a 58-tool, five-server setup costs about 55K tokens before the conversation starts; Tool Search cut one example from about 77K to 8.7K tokens (85%); tool-use examples raised accuracy on complex parameters from 72% to 90% in internal tests |
| 7 | 150,000 to 2,000 tokens, 98.7% | Accurate, for the article's worked example |
| 14 | "users approve 93% of prompts" | Accurate: the 93% is the article's evidence of approval fatigue. Left out: the two-stage classifier's false-positive rate is 0.4% on internal traffic, and it missed 17% of real overeager actions in their test. It lowers the risk; it doesn't remove it |
| 17 | infrastructure can affect benchmarks "more than the model itself" | Overstated. Resource settings moved Terminal-Bench 2.0 scores by 6 points between the most and least resourced setups (about 1.5 points on SWE-bench). The article says that can exceed the few points separating top leaderboard spots, and advises skepticism about gaps under 3 points until configurations match. It doesn't compare with model-to-model gaps in general |
| 18 | "can boot the Linux kernel" | It *builds* Linux 6.9 on x86, ARM and RISC-V: 16 agents, a Rust compiler of about 100,000 lines using only the Rust standard library. On x86 the 16-bit real-mode step still calls GCC |
| 20 | "builds a new VCS around Scion" | Scion *is* the new version control system. Merges per day went from about 2,500 (May 2026) to over 30,000 (September), and the monorepo moved off git in five months |

Also worth reading, not on the list: "The components of agent memory" (Nov 6, 2026), "Building
strong safety evaluations" (Nov 13, 2026), "Designing AI-resistant technical evaluations"
(Jan 21, 2026), and "Rethinking Claude Code best practices" (Dec 16, 2026; see
[long-running-sessions.md](long-running-sessions.md)).

## Reading order

The post's three for tonight (1, 3, 7) are a good start: one on design, one on context, one on
cost. Then, by what you're doing:

| You are | Read | Then run |
|---|---|---|
| Designing an agent | 1, 2, 5 | `agent-pattern-picker`, `mcp-server-lint` |
| Fighting cost or context limits | 3, 6, 7 | `context-audit` on a request log |
| Building RAG | 4 | `rag-eval` |
| Running Claude Code unattended | 9, 10, 13, 14, 15 | `long-session-setup` |
| Measuring agents | 12, 17 | `llm-judge`, `skill-evals` |
| Migrating a system | 19, 18 | see below |

## For a data team

Article 19 is the most useful for warehouse migrations (Oracle or Informatica to Snowflake). Its
lessons carry over directly: the ported tests passed while only about a quarter of real inputs
matched, so the old system's output became the test. For a migration that means running both
pipelines on the same inputs and comparing results step by step (row counts, keys, checksums
per stage). Group each difference by where it first appears, so one bug isn't counted as
hundreds. Keep a person as the last gate: a matching output says nothing about whether the
fix is good enough to ship. Engineers' corrections became rules, tests and lints, so later
agents didn't repeat the mistake.

## Sources

The twenty articles linked above, opened or confirmed on Anthropic's engineering index on
2026-12-17 and 2026-12-18. The post being checked circulated on social media in December 2026.
