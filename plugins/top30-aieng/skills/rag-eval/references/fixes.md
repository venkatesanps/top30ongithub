# RAG fixes, by the failure you measured

Change one thing at a time and re-run `rag_eval.py retrieval` and `diagnose` on the same gold set.

## Retrieval misses (diagnose says RETRIEVAL)

| Failure seen in the missed queries | Try | Cost |
|---|---|---|
| Exact terms (product codes, error ids, names) not found | Hybrid search: BM25 or keyword index next to vectors, merge with reciprocal rank fusion | low |
| Question words differ from document words | Query rewriting (an LLM restates the question), or HyDE: draft a hypothetical answer and embed that | one extra LLM call per query |
| Right chunk ranked 8-20 | Cross-encoder or LLM reranker over the top 20-50, keep top 3-5 | latency per query |
| Answer spans two chunks | Bigger chunks with overlap, parent-document retrieval (match small, return the section), or contextual headers on each chunk | index rebuild |
| Chunk lacks the subject ("it costs $15") | Prepend document title and section path to each chunk before embedding (contextual chunking) | index rebuild |
| Wrong version of a policy retrieved | Metadata filters (effective date, product, region), drop superseded docs | pipeline change |
| Question needs several lookups | Agentic RAG: let the model call search more than once, with a step cap | latency, cost |
| Question needs relationships across documents | Graph RAG or a structured query (SQL) for that question type | high |

Chunking strategies, cheapest first: fixed size with overlap; recursive (split on headings, then
paragraphs, then sentences); document-structure-based (one section per chunk); semantic (split
where embedding similarity between sentences drops); LLM-based (a model decides boundaries). Pick
by testing two on the gold set, not by a rule of thumb; "300-800 tokens" is a starting point only.

## Generation misses (diagnose says GENERATION)

| Failure | Try |
|---|---|
| Ignores the retrieved chunk | Put the best chunk first and last; cut k from 10 to 3-5; tell the model the context is the only source |
| Answers when the context lacks it | Allow and reward "the documents don't say"; add unanswerable questions to the gold set |
| Mixes up two similar chunks | Show source and date with each chunk; ask for a citation per claim |
| Right facts, wrong format | Output contract and one example (prompt-clinic) |
| Numbers changed | Ask for numbers to be quoted, check in code that each number appears in the context (`answers` already flags these) |

## When RAG is the wrong tool

- The whole corpus fits in the context window and changes rarely: load it all and use prompt
  caching (cache-augmented generation) instead of retrieval.
- The model needs a behaviour or format, not facts: fine-tuning or examples (see
  `finetune-planner`).
- The data is tabular: query it with SQL through a tool instead of embedding rows.
