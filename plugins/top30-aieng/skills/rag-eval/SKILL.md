---
name: rag-eval
description: Evaluate and fix a RAG pipeline without a framework. Builds a small gold set, scores retrieval (hit@k, recall@k, precision@k, MRR, nDCG, graded relevance), checks chunk health (size spread, mid-sentence cuts, tiny chunks, duplicates, chunks with no source to cite), flags ungrounded answers (low overlap with context, numbers that appear in no context), writes faithfulness / answer-relevance / context-sufficiency cases for a judge, and splits failures into retrieval vs generation so you fix the right half. Use when someone says "evaluate my RAG", "retrieval is bad", "chatbot hallucinates from docs", "which chunk size", "should I add a reranker", "hybrid search", "HyDE", "/rag-eval". Not for judging free-form outputs with no retrieval (llm-judge).
---

# rag-eval

Most RAG complaints are "the answer was wrong", and the first question is which half failed:
did retrieval miss the right chunk, or did generation ignore or misread it? This skill answers
that with numbers before anyone changes chunk size, embeddings or the model.

Ideas from Chip Huyen's *AI Engineering* (O'Reilly, 2024) chapter 6, the Daily Dose of DS *AI
Engineering* guide (chunking strategies, RAG variants, HyDE, agentic RAG) and Anthropic's
"Effective context engineering for AI agents" (just-in-time retrieval). Original text and code.

Script: `R="python3 ${CLAUDE_PLUGIN_ROOT}/skills/rag-eval/scripts/rag_eval.py"` (standard library,
never calls a model or a vector store). File formats are in the script's `--help`.

## 1. Build a gold set

Collect 30-100 real questions (from logs if there are any, not invented by the developer), and for
each the chunk ids that answer it. Use graded relevance (2 = answers it, 1 = helps) when several
chunks matter. Save `gold.jsonl`, export the index's chunks to `chunks.jsonl`, and include about
10% questions the corpus can't answer (empty `relevant`), so abstention gets tested.

```bash
$R gold gold.jsonl chunks.jsonl
```

Expect "gold set OK". It fails on duplicate qids and on relevant ids that aren't in the chunk
export (usually ids changed when the index was rebuilt).

## 2. Check the chunks

```bash
$R chunks chunks.jsonl --min-tokens 50 --max-tokens 1000
```

Expect a size spread, mid-sentence endings, lowercase starts (cut chunks), tiny chunks, chunks
with no source (the answer can't cite them), exact and near-duplicate chunks. More than 30% cut
mid-sentence means switch to sentence, recursive or heading-based splitting. Duplicates crowd the
top k with the same text: dedupe before indexing. Sizes are estimates from word counts.

## 3. Score retrieval

The user exports, per gold question, the ranked chunk ids their retriever returns (`run.jsonl`).

```bash
$R retrieval gold.jsonl run.jsonl --k 1,3,5,10 --min-recall 5=0.8
```

Expect hit@k, recall@k, precision@k, nDCG@k, MRR and the queries with no relevant chunk in the
top k. Exit 1 if a `--min-recall` threshold fails, so it can gate CI. Read three missed queries
in full before choosing a fix: vocabulary mismatch, a question that spans chunks and a missing
document need different fixes.

## 4. Check the answers

The user exports `answers.jsonl` with the question, the answer and the contexts actually sent.

```bash
$R answers answers.jsonl --judge-out judge_cases.jsonl
```

Expect: abstention rate, answers with little word overlap with their context, and numbers in the
answer that appear in no context (the cheapest hallucination signal there is). The judge file has
three cases per answer: faithfulness, answer relevance, context sufficiency. Run them through a
judge built and calibrated with the `llm-judge` skill, then collect `{"qid", "verdict"}` lines.

## 5. Diagnose which half failed

```bash
$R diagnose gold.jsonl run.jsonl verdicts.jsonl --k 5
```

The 2x2: retrieved and right, retrieved but wrong (generation), not retrieved and wrong
(retrieval), not retrieved but right (gold set incomplete or answered from model memory). It says
which half to fix first. Pick fixes from [references/fixes.md](references/fixes.md), change one
thing, and re-run steps 3-5 on the same gold set. Report before and after numbers side by side.

## When it fails

| Symptom | Fix |
|---|---|
| `no qid appears in both files` | qids differ in type or spelling; export both with the same string ids |
| Recall fine, answers still wrong | Generation: put the best chunk first and last, cut k, tell the model to quote and to say when the context lacks the answer |
| Recall low on exact names, codes, ids | Add keyword search (BM25) next to vectors and merge the lists (hybrid) |
| Recall low on vague questions | Query rewriting or HyDE (embed a drafted answer); test both on the gold set |
| Relevant chunk at rank 8-20 | Add a reranker over the top 20-50 and keep the top 3-5 |
| Many "passed without gold chunk" | The gold set misses valid chunks; add them, or the model answered from memory: require citations |
| Near-duplicate chunks fill top k | Dedupe before indexing; keep the newest version of a document |

## Don'ts

- Don't tune on the gold set you report; hold back a third of it.
- Don't change chunking, embeddings and the prompt in one go; you won't know which helped.
- Don't trust a judge's faithfulness score until it has been calibrated on 30+ labelled answers.
