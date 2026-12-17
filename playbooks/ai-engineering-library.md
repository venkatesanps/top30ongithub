# Playbook: an AI-engineering reading list, turned into checks (checked December 2026)

Twelve books, papers and guides on building with LLMs and ML, read for one question: what in
each can be turned into something you run on your own work? The answer became the
`top30-aieng` plugin (seven skills, four reviewer agents). This page is the map: what each source
is good for, its few ideas worth keeping, and where they live in the kit.

The notes are paraphrased; no text, figures or code from the books is copied here, and the PDFs
are not in this repo. Get the books from their publishers.

```bash
claude plugin marketplace add venkatesanps/top30ongithub
claude plugin install top30-aieng@top30ongithub
```

## The map

| Source | Read it for | Turned into |
|---|---|---|
| Chip Huyen, *AI Engineering* (O'Reilly, Dec 2024, ISBN 978-1-098-16630-4) | the whole stack: evaluation, prompts, RAG, agents, fine-tuning, data, inference, architecture | `llm-judge`, `rag-eval`, `finetune-planner` |
| Chip Huyen, *Designing Machine Learning Systems* (O'Reilly, May 2022, ISBN 978-1-098-10796-3) | ML in production: data, features, leakage, deployment, drift, monitoring | `ml-data-check`, `ml-design-reviewer` |
| Aurélien Géron, *Hands-On Machine Learning with Scikit-Learn and TensorFlow* (O'Reilly, 1st ed. 2017) | classical ML end to end, and the project checklist | `ml-data-check` (split rules, checklist) |
| Parthasarathy et al., "The Ultimate Guide to Fine-Tuning LLMs" (CeADAR, [arXiv 2408.13296](https://arxiv.org/abs/2408.13296), Oct 2024) | a survey of fine-tuning: seven-stage pipeline, PEFT, DPO/PPO/ORPO | `finetune-planner` |
| Galileo, *Mastering LLM as a Judge* (e-book) | judge scoring styles, biases, validation metrics | `llm-judge`, `judge-auditor` |
| Pratik Bhavsar, *Mastering Multi-Agent Systems* (Galileo, v1.01) | when several agents help, architectures, observability metrics | `context-audit` (redundant calls), and the existing `agent-pattern-picker` |
| Anthropic, "[Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)" (Sep 2025) | context as a budget; tools, examples, just-in-time retrieval, compaction, notes, sub-agents | `context-audit`, `context-reviewer` |
| Yichao Ji, "[Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)" (Jul 2025) | KV-cache-first design, masking tools, files as memory, recitation, keeping errors | `context-audit` (rules C01-C12) |
| Milam and Gulli, "Context Engineering: Sessions, Memory" (Google whitepaper, Nov 2025) | sessions in production, memory extraction, consolidation, provenance, retrieval | `agent-memory-audit` |
| Chawla and Pachaar, *AI Engineering* (Daily Dose of DS, 2025 ed.) | short illustrated patterns: chunking, RAG variants, agents, MCP, evaluation, deployment | `rag-eval`, `llm-judge` |
| Chawla and Pachaar, *AI Agents: The Illustrated Guidebook* (Daily Dose of DS, 2025 ed.) | agent building blocks, five design patterns, five autonomy levels, project walkthroughs | existing `agent-pattern-picker`, `first-ai-team` |
| Chawla and Pachaar, *MCP: The Illustrated Guidebook* (Daily Dose of DS, 2025 ed.) | host/client/server, tools vs resources vs prompts, eleven MCP projects | `mcp-server-lint`, `mcp-server-reviewer` |

## What each one adds

**AI Engineering (Huyen).** The most useful single book here. Three ideas carry most of the
weight. Evaluation comes first and is the hardest part, and an AI judge is a model you must
evaluate too. Fine-tuning is for behaviour and form, retrieval is for facts. Memory math (weights
x bytes x about 1.2 for inference; gradients and optimizer states on top for training) decides
what hardware a plan needs before anyone books it. Chapters 3-4 feed `llm-judge`, 6 feeds
`rag-eval`, 7-8 feed `finetune-planner`.

**Designing Machine Learning Systems (Huyen).** Written for classical ML but more relevant than
ever to data engineers: most of its chapter on leakage (random splits of time-correlated data,
duplicates across splits, group leakage, statistics computed before splitting, fields filled by
the outcome) is checkable from the data alone, which is what `ml-data-check split` does. Its
chapter on distribution shift (covariate, label, concept) is behind `ml-data-check drift`.

**Hands-On ML (Géron).** The appendix checklist (frame, get data, explore, prepare, shortlist,
fine-tune, present, launch) is still the best one-page review template; `ml-design-reviewer`
uses a condensed version. The first edition's TensorFlow chapters are dated; the method isn't.

**Fine-tuning guide (CeADAR).** A survey rather than a how-to, but a good map of PEFT methods
(LoRA, QLoRA, DoRA, adapters, half fine-tuning) and alignment methods (PPO, DPO, ORPO). Its
seven-stage pipeline is in `finetune-planner/references/methods.md`.

**Mastering LLM as a Judge (Galileo).** A clear catalogue of judge biases (self-preference,
verbosity, position, authority, formatting, missed reasoning errors, long-context attention) and
of validation with precision/recall, AUROC and Cohen's kappa. The vendor product chapters are
skippable. `llm-judge` turns the catalogue into measurements.

**Mastering Multi-Agent Systems (Galileo).** Useful for when *not* to split into many agents and
for its production metrics (action completion, tool selection quality, latency breakdown,
detecting agents re-asking for information or making redundant retrieval calls). The kit already
covers architecture choice (`agent-pattern-picker`); the redundant-call check went into
`context-audit` (C08).

**Anthropic's context-engineering post.** Short and the clearest statement of the principle:
the smallest set of high-signal tokens. Its practical parts: prompts at the right altitude, a
minimal unambiguous tool set, a few canonical examples, references loaded just in time, and three
long-run techniques (compaction, structured notes, sub-agents) with when to use each.

**Manus's lessons.** The most operational of the twelve. Its six rules (stable prefix and
append-only context for the KV-cache; mask rather than remove tools; files as unlimited memory
with restorable compression; recite the plan; keep errors in; avoid few-shot ruts) each map to a
check in `context-audit`, because each leaves a trace in a request log.

**Sessions & Memory (Google).** The best design reference for agent memory: production rules
for sessions (isolation, redaction before storage, TTL, ordering), the extraction and
consolidation lifecycle, provenance and trust, forgetting, and retrieval by relevance, recency
and importance. `agent-memory-audit` lints a store against it.

**Daily Dose of DS guides (three).** Visual one-page explanations; the best of the twelve for
quick team onboarding, the thinnest for depth. The chunking strategies and RAG variants are in
`rag-eval/references/fixes.md`; the MCP primitives in `mcp-server-lint/references/rules.md`.

## Where to start

| You are | Read | Run |
|---|---|---|
| Building a RAG or support bot | Huyen ch. 3, 4, 6 | `rag-eval`, then `llm-judge` |
| Building an agent | Anthropic post, Manus post | `context-audit` on a recorded session |
| Adding memory to an agent | Sessions & Memory | `agent-memory-audit` |
| Asked "should we fine-tune?" | Huyen ch. 7 | `finetune-planner decide`, then `memory` |
| Shipping a classical model | DMLS ch. 5, 8; Géron appendix B | `ml-data-check`, `ml-design-reviewer` |
| Writing or installing an MCP server | MCP guidebook, MCP spec | `mcp-server-lint`, `mcp-server-reviewer` |

## Caveats

- Rules of thumb in the skills (kappa 0.6 for dashboards and 0.8 for gates, PSI bands, 300-1,000
  examples for LoRA) are this kit's working defaults, labelled as such, not findings from the
  sources.
- The memory estimates are planning numbers; activations and KV cache depend on sequence length,
  batch, attention type and framework.
- MCP details were checked against the 2025-06-18 specification (transports, tools pages) on
  2026-12-16; the spec moves, so re-check before relying on a specific requirement.
