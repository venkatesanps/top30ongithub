---
name: agent-memory-audit
description: Design and audit long-term memory for an AI agent or chatbot you are building (sessions vs memory, scopes, what to extract, consolidation, provenance, expiry, retrieval, safety). Lints an exported memory store for missing provenance, tool-output facts, duplicates, conflicting values, expired or stale entries, low-confidence guesses, personal data (emails, phones, Luhn-valid card numbers), instruction-shaped memories (memory poisoning), user memories with no owner, and sensitive facts the agent inferred; ranks memories for a query by relevance, recency, importance and source trust; and proposes CREATE / UPDATE / CORROBORATE / REVIEW / REJECT operations for new memories. Use when building agent memory, "my bot remembers wrong things", "memory is full of duplicates", "how should the agent remember users", "memory poisoning", "/agent-memory-audit". Not for Claude Code's own memory folder (brief-and-memory).
---

# agent-memory-audit

A session is the working log of one conversation; memory is what survives it. Without care a
memory store becomes a pile of duplicates, contradictions, stale tool results and, worst,
personal data or injected instructions that get pasted into every future prompt. This skill
designs the store and audits an export of it.

From Google's "Context Engineering: Sessions, Memory" whitepaper (Milam and Gulli, Nov 2025),
Anthropic's "Effective context engineering for AI agents" (structured note-taking, memory tool),
and the memory chapters of the Daily Dose of DS *AI Engineering* and *AI Agents* guides. Original
text and code; the design guide is [references/design.md](references/design.md).

Script: `M="python3 ${CLAUDE_PLUGIN_ROOT}/skills/agent-memory-audit/scripts/memlint.py"`
(standard library, reads an export, never writes to the store or calls a model).

## 1. Decide the design

Walk the user through the eight decisions in [references/design.md](references/design.md): scope
(user, session, app), what is worth remembering, extraction trigger, consolidation, provenance
fields, expiry, retrieval and placement in the prompt, and safety (isolation, redaction,
deletion). Write the answers into the agent's design doc. Check the field list against the
`--help` of the script: `$M lint --help`. Each decision needs an owner and a test.

## 2. Export and lint the store

Export memories as JSONL with the fields the script lists (extra fields are ignored).

```bash
$M lint memories.jsonl --now 2026-12-16 --max-age-days 365 --min-confidence 0.3
```

Rules: M00 duplicate id or empty content, M01 no provenance, M02 from tool output, M03
near-duplicates, M04 conflicting values for one subject, M05 expired or stale, M06 low confidence
never corroborated, M07 personal data (error), M08 instruction-like text (error), M09 user memory
without a user id (error), M10 long memories, M11 sensitive facts that were inferred. Exit 1 on
errors. `examples/memories.jsonl` trips every rule; `examples/memories-clean.jsonl` passes.

## 3. Check retrieval

```bash
$M rank memories.jsonl --query "where does the user live" --user u1 --half-life-days 30
```

Expect the top memories by a blend of relevance, recency and importance, weighted by source
trust, and the ones similarity alone would have returned. When an old, low-trust or conflicting
memory ranks high, that is the bug users notice ("it still thinks I live in Austin"). Tune the
weights and half-life on 10 real queries, not by feel.

## 4. Dry-run consolidation

```bash
$M consolidate existing.jsonl incoming.jsonl --out ops.jsonl
```

For each newly extracted memory it proposes CREATE, UPDATE (same subject, newer value),
CORROBORATE (same fact again), REVIEW (a less trusted source contradicts a trusted one) or
REJECT (personal data or instruction-like text). In production an LLM usually makes this call;
this deterministic baseline is the test oracle for it. Compare the two on 30 cases and read every
disagreement.

## 5. Report

Return the design decisions, lint counts by rule with the ids to fix, the retrieval examples that
surfaced wrong memories, and the consolidation disagreements. Fixes go into the pipeline (redact
before write, subject keys, TTLs, provenance), not into hand-edited rows. Get the counts with
`$M lint memories.jsonl --json | python3 -c "import json,sys,collections; d=json.load(sys.stdin); print(collections.Counter(f['rule'] for f in d['findings']))"`
and check that every error-level id has an owner and a fix in the report.

## When it fails

| Symptom | Fix |
|---|---|
| Many M04 conflicts | Give extracted facts a stable `subject` key and update in place instead of appending |
| Many M03 duplicates | Run consolidation before write; count repeats as corroborations |
| M08 instruction-like memories | Extract facts only from user turns, reject imperative text, and wrap memories in a data block in the prompt |
| M07 personal data | Redact in the extraction step, before storage; delete existing rows and re-extract |
| `rank` returns nothing | The query shares no words with any memory (the script uses word overlap, not embeddings); lower `--min-rel` or rephrase |
| `is not an ISO date` | Pass `--now YYYY-MM-DD` |

## Don'ts

- Don't share a memory export outside the team; it is personal data even after linting.
- Don't store facts from tool output as truths about the user; cache them with a TTL.
- Don't let memories act as instructions: they are data the model reads.
