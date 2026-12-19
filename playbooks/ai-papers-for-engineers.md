# Playbook: ten AI papers for software engineers, a checked reading list (checked December 2026)

A widely shared post lists ten papers "for software engineers" and ends with an advert for a paid
cohort. The list is sound: these are foundation papers behind today's language models, embeddings
and vector search. On 2026-12-19 every arXiv link was opened, and each one points to the paper the
post names. The post's short labels are loose in three places, corrected below. The YouTube video
the post recommends before paper 7 couldn't be opened (the fetch service's limit), so it isn't
reviewed here, and neither is the cohort.

This playbook adds what each paper changes for someone building systems on models, not training
them, a reading order that suits engineers better than the post's, the kit tool that puts each idea
to work, and five papers the list leaves out.

## The list

| # | Paper (year) | What it showed | Why it matters when you build on models | In this kit |
|---|---|---|---|---|
| 1 | [Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/abs/1701.06538) (Shazeer et al., 2017) | A learned gate sends each input to a few of thousands of expert sub-networks, so the model grows without compute growing with it | Many large models are mixtures of experts: parameter count no longer tells you cost or speed. Compare models on measured latency, price and quality on your task | background; `finetune-planner` (model choice) |
| 2 | [Neural Machine Translation of Rare Words with Subword Units](https://arxiv.org/abs/1508.07909) (Sennrich et al., 2015) | Splitting rare words into subword pieces (byte-pair encoding) gives an open vocabulary | Models see tokens, not characters or words. Token counts drive cost and context limits, vary by model, and run higher for code, numbers, IDs and non-English text | `context-audit` (token budgets) |
| 3 | [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531) (Hinton, Vinyals, Dean, 2015) | One small model can learn what an expensive ensemble knows by training on its outputs | The route from "works on the big model" to "cheap enough at volume": a small model trained on a large model's answers for one narrow task. Check the provider's terms before training on its outputs | `finetune-planner` |
| 4 | [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903) (Wei et al., 2022) | Few-shot examples that show intermediate steps raise scores on arithmetic, commonsense and symbolic tasks in very large models | Asking for the reasoning before the answer still helps on multi-step work, and costs tokens. Current models often reason on their own (extended thinking); test both on your evals instead of adding "think step by step" everywhere | `llm-judge` (reason, then verdict), `prompt-clinic` |
| 5 | [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929) (Dosovitskiy et al., 2020) | A plain Transformer over image patches classifies images as well as convolutional networks when pre-trained on enough data | Why one architecture now reads text, images and documents: the basis of models that take screenshots, scanned forms and charts as input | background |
| 6 | [Learning Transferable Visual Models From Natural Language Supervision](https://arxiv.org/abs/2103.00020) (CLIP; Radford et al., 2021) | Training images and captions into one shared space, on 400 million web pairs, gives image features that classify new concepts with no task-specific training | Text and images in one embedding space: search images by description, tag or deduplicate assets. Measure retrieval on your own data before trusting it | `rag-eval` (retrieval quality) |
| 7 | [Billion-scale Similarity Search with GPUs](https://arxiv.org/abs/1702.08734) (Faiss; Johnson, Douze, Jégou, 2017) | GPU designs for exact, approximate and product-quantised nearest-neighbour search, with large speedups at a billion vectors | The engine room of vector search and RAG. Approximate indexes trade recall for speed and memory, so measure recall@k against exact search on a sample before tuning anything else | `rag-eval` |
| 8 | [Attention Is All You Need](https://arxiv.org/abs/1706.03762) (Vaswani et al., 2017) | The Transformer: attention alone, no recurrence or convolution, trains faster and set new translation results | Every model you call is built on this. Standard attention costs grow quickly with context length, which is why long prompts are slower and dearer and why context is a budget | `context-audit` |
| 9 | [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155) (InstructGPT; Ouyang et al., 2022) | Supervised fine-tuning on demonstrations, then reinforcement learning from human preferences, made smaller models preferred over much larger base models | Why chat models follow instructions, and the template for adapting one: examples first, then preference data. Also why clear instructions beat clever prompt tricks | `finetune-planner`, `llm-judge` |
| 10 | [BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://arxiv.org/abs/1810.04805) (Devlin et al., 2018) | Pre-training a model to read context in both directions, then fine-tuning with one added layer, set new results on many language tasks | Encoder models are still the cheap workhorse for embeddings, classification and reranking in a RAG pipeline: often better value than a large model for one narrow job | `rag-eval` (rerankers), `ml-data-check` |

### Where the post's labels mislead

- **"Tokenization"** (paper 2) is about translating rare words with subword units. It introduced
  byte-pair encoding for neural models, which is where today's tokenizers come from, but it isn't a
  paper about tokenizers in general.
- **"Outrageously Large Neural Networks"** (paper 1) is the mixture-of-experts paper. The point for
  engineers is sparse activation, not size.
- **"Chain of Thought"** (paper 4) is a prompting result on very large models with worked examples.
  The paper reports the effect at large scale; don't expect it from small models.

## A better order for engineers

The post lists the papers in no particular order. If you build on models, read them in this order:

1. **Attention Is All You Need** (8): the architecture under everything.
2. **Subword units** (2): what a token is, and why it's the unit of cost.
3. **BERT** (10): encoders, embeddings and fine-tuning.
4. **InstructGPT** (9): how a base model becomes an assistant.
5. **Chain of thought** (4): prompting for multi-step work.
6. **Faiss** (7): vector search, the retrieval half of RAG.
7. **Distillation** (3) and **mixture of experts** (1): cost and serving.
8. **ViT** (5) and **CLIP** (6): images and multimodal search.

Read the abstract, introduction, the main figure and the conclusion first. Go back for the method
only when you need it.

## Five the list leaves out

| Paper (year) | Why it belongs on an engineer's list | In this kit |
|---|---|---|
| [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401) (Lewis et al., 2020) | Named the pattern: a generator paired with a dense retrieval index, more factual than the model alone | `rag-eval` |
| [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) (Yao et al., 2022) | Interleaving reasoning with actions (searches, tool calls) is the loop inside today's agents | `agent-pattern-picker`, `first-ai-team` |
| [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685) (Hu et al., 2021) | Freeze the model, train small added matrices: the usual way to fine-tune at a fraction of the cost | `finetune-planner` |
| [Scaling Laws for Neural Language Models](https://arxiv.org/abs/2001.08361) (Kaplan et al., 2020) | Loss falls as a power law with model size, data and compute; the reasoning behind model sizes and prices | background |
| The [Anthropic engineering posts](anthropic-engineering-reading-list.md) | Not papers, but the practical layer on top: context engineering, tools, evals, long-running agents | that playbook |

## For data engineers

- Tokens are the billing unit: count them on a sample of your real records (IDs, amounts, codes)
  with your provider's token-counting endpoint, not by words. Once an agent runs,
  `context-audit budget` shows where its tokens go per request.
- A vector index is an approximate index. Keep an exact-search sample to measure recall@k, and
  re-measure after re-embedding or changing index settings.
- Embeddings are data: version the model that produced them, store it alongside each vector, and
  never mix vectors from two models in one index.
- For one narrow, high-volume task (classifying, extracting, routing), an encoder or a distilled
  small model often beats a large model on cost. `finetune-planner` walks the decision.

## Caveats

- These are research papers from 2015 to 2022. They explain how today's systems work but not how a
  current model behaves; for that, test on your own evals.
- The summaries here are paraphrases of each abstract. Results quoted in the papers come from the
  papers' own benchmarks.

Sources (checked 2026-12-19): each paper's arXiv abstract page, linked above. Not reviewed: the
YouTube video recommended before paper 7 (couldn't be fetched) and the cohort advertised at the end
of the post.
