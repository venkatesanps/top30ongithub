# AI words for a data team (December 2026)

The same terms as the [AI words guide](README.md), said the way a warehouse team already thinks:
columns, jobs, backfills, quotas, tests and data classification. Examples use Snowflake and
BigQuery because both now do embeddings and vector search in SQL; check your platform's docs
before copying syntax, because these functions change often.

## The mapping

| AI word | In warehouse terms | What to do about it |
|---|---|---|
| Token | the billing and size unit, like bytes scanned | Count before you run; budget per job, not per month |
| Embedding | a `VECTOR` column computed from a text column | Store the model name and version beside it: vectors from different models don't compare |
| Changing embedding model | a full backfill of that column | Plan it like a schema change; keep the old column until the new one is checked |
| Vector database | a table plus a similarity function, or a vector index | Use the warehouse when the data already lives there; a separate store earns its place for low-latency, high-traffic lookups |
| Chunk | a transformation step that splits documents into rows | Keep `doc_id`, `chunk_id` and `source_version` so every answer can point back to its row |
| RAG | a join between the question and the chunk table, then a model call | Test the retrieval query on its own, like any join you can't eyeball |
| Grounding | lineage for an answer | Return the chunk ids with the answer and store them |
| Batch | a scheduled job that can wait | Run bulk scoring or summarising as a batch: cheaper, and off the interactive quota |
| Rate limit | a concurrency or quota limit | Retries with backoff, idempotent writes keyed by request id, a dead-letter table |
| Prompt caching | a result cache keyed on the start of the prompt | Keep the fixed instructions first and byte-identical between calls |
| Eval | data tests for prompts | A golden-set table of questions and expected answers, run on every prompt or model change, like a test suite |
| Data retention | where prompts, outputs and logs end up, and for how long | Apply your data classification to prompts, outputs, embeddings and logs, not just source tables |

## Embeddings and vector search in SQL

**Snowflake** has a `VECTOR` data type, an `AI_EMBED` function and similarity functions such as
`VECTOR_COSINE_SIMILARITY` ([Snowflake docs](https://docs.snowflake.com/en/user-guide/snowflake-cortex/vector-embeddings)):

```sql
ALTER TABLE doc_chunks ADD COLUMN chunk_vec VECTOR(FLOAT, 768);
UPDATE doc_chunks SET chunk_vec = AI_EMBED('snowflake-arctic-embed-m-v1.5', chunk_text);

SELECT chunk_id, doc_id,
       VECTOR_COSINE_SIMILARITY(chunk_vec, AI_EMBED('snowflake-arctic-embed-m-v1.5', :question)) AS score
FROM doc_chunks
ORDER BY score DESC
LIMIT 5;
```

**BigQuery** generates embeddings with `AI.GENERATE_EMBEDDING` over a remote model and searches
them with `VECTOR_SEARCH`, optionally with a vector index or hybrid keyword search
([BigQuery docs](https://docs.cloud.google.com/bigquery/docs/vector-search-intro)):

```sql
-- question_vec holds the embedded question (same model as doc_chunks)
SELECT base.chunk_id, base.doc_id, distance
FROM VECTOR_SEARCH(
  TABLE mydataset.doc_chunks, 'embedding',
  TABLE mydataset.question_vec,
  top_k => 5, distance_type => 'COSINE');
```

BigQuery's docs say plainly that embeddings from different models, or different versions of one
model, live in separate spaces and generally can't be compared. That's the reason for the
model-and-version column above.

## Batch jobs

Bulk work that nobody waits on (summarising last night's tickets, tagging a backlog, scoring an
eval set) fits a batch API. On Claude's Message Batches API, usage is billed at half the normal
price and a batch finishes within 24 hours
([Claude docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing)). Treat
it like any async job: submit, poll, land results in a table, and alert on expired requests.

## Classification and retention

- **Prompts, outputs and logs are data.** They inherit the classification of what went into them.
  A prompt with customer names in it is customer data.
- **Embeddings are not anonymous.** One study recovered 92% of short (32-token) texts exactly from
  their embeddings ([arXiv](https://arxiv.org/abs/2310.06816)). Protect vector columns like the text.
- **Retention depends on the contract, not the model.** Before any customer data goes to a model,
  check the provider's retention and training terms for your plan, and whether policy requires the
  model to run inside your platform.
- **Mask before you send.** Tokenize or drop identifiers in the transformation step, not in the prompt.

## Five checks before an AI feature ships

1. The retrieval query has a golden set and a hit rate, measured on its own.
2. Every answer stores the chunk ids it used.
3. The embedding column records the model and version, and a backfill plan exists.
4. Bulk jobs run as batches with retries, idempotent writes and a dead-letter table.
5. Prompts, outputs, embeddings and logs are classified, and retention is checked against the contract.

top30 tools for these: [`rag-eval`](../../plugins/top30-aieng/skills/rag-eval/) (retrieval and
answer checks), [`llm-judge`](../../plugins/top30-aieng/skills/llm-judge/) (grading answers),
[`context-audit`](../../plugins/top30-aieng/skills/context-audit/) (cache breakers and token
budget) and [`jargon-check`](../../plugins/top30-aieng/skills/jargon-check/) (wording in the
design doc).
