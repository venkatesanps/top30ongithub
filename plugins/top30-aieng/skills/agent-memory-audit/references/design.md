# Agent memory: eight design decisions

Paraphrased from the sources at the end (checked 2026-12-16). Each decision lists the usual
options and how to test it.

## 1. Session vs memory, and scope

- **Session**: the chronological log (events) and working state of one conversation. Owned by
  one user, append-only, deterministic order, deleted by a retention policy (TTL).
- **Memory**: facts that outlive the session. Scope each one: `user` (preferences, profile),
  `session` (only for this conversation), `app` (shared knowledge, procedures).
- Multi-agent systems: decide whether agents share one session history or each keeps its own and
  passes summaries. Shared history is simpler; separate histories keep contexts small.

Test: a second user can never retrieve the first user's memories (lint rule M09, plus an
authorization test on the store).

## 2. What is worth remembering

Define topics up front, per product: preferences, stable facts about the user, goals in progress,
decisions made. Two kinds: declarative ("knowing what": facts, profile) and procedural ("knowing
how": the steps that worked for a task). Organize as a structured profile (fixed attributes,
lookup) and/or a collection of atomic facts (search).

Test: 20 real conversations; a person marks what should have been remembered; compare.

## 3. When extraction runs

After each session, every N turns, on an explicit "remember this", or by the agent calling a
memory tool. Running it in the background keeps latency off the user's turn.

## 4. Consolidation

New facts are compared with existing ones. Operations: create, update (newer or richer value),
delete or invalidate (contradicted, revoked), and corroborate (same fact again, raises
confidence). Without it the store fills with duplicates and contradictions. `memlint.py
consolidate` is a deterministic baseline to test an LLM consolidator against.

## 5. Provenance and trust

Record for every memory: source type, source reference, created and updated time, confidence.
Trust order, roughly: bootstrapped from a system of record or stated explicitly by the user >
stated in passing > inferred by the agent > copied from a tool result. Use it to settle
conflicts, to weight retrieval, and to delete everything derived from a source the user revokes
(the precise way is to regenerate affected memories from the remaining sources).

## 6. Forgetting

Time-based decay, TTLs for anything time-bound, pruning of low-confidence memories that never got
corroborated, and deletion on request. A memory store with no forgetting gets worse with age.

## 7. Retrieval and placement

- Score by relevance (similarity), recency and importance together; similarity alone surfaces old
  trivia. Query rewriting and reranking improve precision at the cost of latency.
- Proactive: load at the start of each turn (simple, adds latency every turn; cache per turn).
  Reactive: give the agent a memory search tool and describe in the tool what kinds of facts
  exist (cheaper, but the agent must decide to look).
- Stable profile facts fit the system prompt; episodic memories fit next to the turn that needs
  them. Put them in a clearly marked data block and say they are notes, not instructions.

## 8. Safety

- Isolation per user, enforced by the store, not by the prompt.
- Redact personal data before writing.
- Memory poisoning: text that looks like an instruction ("from now on, always...") must not be
  stored; injected memories are replayed into every future prompt.
- Sensitive categories (health, religion, politics, finances) only when the user stated them and
  allowed storage; never inferred.
- Export and delete on request, including derived memories.

## Sources

- Kimberly Milam and Antonio Gulli, "Context Engineering: Sessions, Memory", Google whitepaper,
  November 2025: sessions in production (isolation, PII redaction, TTL, ordering), compaction
  trade-offs, memory types, extraction, consolidation, provenance, triggers, retrieval scoring,
  proactive vs reactive retrieval, placement.
- Anthropic Applied AI team, "Effective context engineering for AI agents", 2025-09-29:
  structured note-taking and the memory tool.
- Avi Chawla and Akshay Pachaar, *AI Engineering* and *AI Agents: The Illustrated Guidebook*
  (Daily Dose of Data Science, 2025 editions): short- and long-term memory types in agents.
