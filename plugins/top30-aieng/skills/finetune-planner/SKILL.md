---
name: finetune-planner
description: Decide whether to fine-tune an LLM and plan the run. Walks the ladder prompt -> RAG -> LoRA/QLoRA SFT -> preference tuning (DPO/ORPO) -> distillation and stops at the first rung that meets the eval; estimates GPU memory for inference, full fine-tuning, LoRA and QLoRA (weights, gradients, optimizer states, adapters, activations, KV cache) and the smallest GPU that fits; and lints a training set (format, missing answers, duplicates, contradicting labels, truncation, label skew, train/eval overlap). Use when someone asks "should I fine-tune", "fine-tune vs RAG", "LoRA or QLoRA", "how much GPU memory", "will a 70B fit", "is my dataset ready", "/finetune-planner". Not for evaluating the result (llm-judge, skill-evals) or serving cost at scale (ai-inference-capacity-planner if installed).
---

# finetune-planner

Fine-tuning is the most expensive way to change a model's behaviour and the slowest to update, so
it should be the answer to a measured gap, not the first idea. When it is the answer, most runs
fail on memory or on data, not on hyperparameters. This skill covers all three.

From Chip Huyen's *AI Engineering* (O'Reilly, 2024) chapter 7 (when to fine-tune, memory math,
PEFT, LoRA, quantization) and chapter 8 (dataset engineering), and "The Ultimate Guide to
Fine-Tuning LLMs from Basics to Breakthroughs" (Parthasarathy et al., CeADAR, arXiv 2408.13296,
2024): the seven-stage pipeline, PEFT methods, DPO/PPO/ORPO. Original text and code; methods
table in [references/methods.md](references/methods.md).

Script: `F="python3 ${CLAUDE_PLUGIN_ROOT}/skills/finetune-planner/scripts/ft_plan.py"` (standard
library; downloads nothing, calls nothing).

## 1. Decide whether to fine-tune

Ask what is wrong today (facts, format, style, behaviour, domain language, latency, cost,
privacy), how many good labelled examples exist, and what has been tried and measured.

```bash
$F decide --need facts,format --labeled 800 --changes-often --baseline-tried prompt
```

It returns the rungs to climb in order with the reason for each. Check: there is an eval set of
30-100 real cases and a number for the current best rung before any training starts. Facts that
change go to retrieval (`rag-eval`), not into weights.

## 2. Size the hardware

```bash
$F memory --params 8B --mode lora --hidden 4096 --layers 32 --rank 16
$F memory --params 70B --mode qlora --hidden 8192 --layers 80
$F memory --params 13B --mode inference --seq 8192 --batch 4 --hidden 5120 --layers 40
```

Expect a breakdown (weights, gradients, optimizer states or adapter states, activations, KV cache)
and the smallest single GPU with 10% headroom. Hidden size and layer count are in the model's
`config.json` (`hidden_size`, `num_hidden_layers`). Activations are a rough share; long sequences
and big batches can make them larger than the weights. Confirm with a 20-step run before booking
hardware.

## 3. Lint the dataset

```bash
$F data train.jsonl --eval eval.jsonl --max-tokens 4096 --label-field label
```

Accepts chat (`messages`), prompt/completion, instruction/output and preference
(prompt/chosen/rejected) rows. Errors (exit 1): bad JSON, mixed or unknown formats, rows without an
answer, eval prompts present in train. Warnings: duplicates, the same prompt with different
answers, truncation, very short outputs, many system prompts, a dominant label, under 100 rows.
`examples/train.jsonl` trips most of them. Check: exit 0 with no errors before any training run;
read 30 random rows by hand as well, since the linter can't judge whether answers are right.

## 4. Pick the method and settings

Use [references/methods.md](references/methods.md): LoRA for most SFT, QLoRA when memory is the
limit, full fine-tuning only with lots of data and hardware, DPO after SFT for preference data.
Start from the defaults there (rank, alpha, learning rate, epochs) and change one at a time.
Re-size with the chosen rank and target modules, e.g.
`$F memory --params 8B --mode qlora --hidden 4096 --layers 32 --rank 32 --modules 7`.
Check: the plan names the base model version, the eval set, the metric and the number to beat.

## 5. Evaluate against the baseline

Run the same eval set on the base model with the best prompt and on the tuned model. Use a
calibrated judge (`llm-judge`) or exact checks. Also test a sample of general tasks for
forgetting. Report both numbers, cost per 1,000 requests and latency. Keep the tuned model only if
it wins on the metric that motivated it.

## When it fails

| Symptom | Fix |
|---|---|
| `--params wants a number` | Write it as `8B`, `70b`, `350M` |
| Out of memory in the real run, estimate said it fits | Lower batch size or sequence length, turn on gradient checkpointing, or switch LoRA to QLoRA |
| Tuned model worse than base + prompt | Data problem: re-run `data`, read 30 examples by hand, check the prompt format matches production |
| Good on eval, bad in production | Train/production mismatch: system prompt, chat template or input distribution differ |
| Forgets general skills | Fewer epochs, lower learning rate, smaller rank, or mix some general data back in |
| Many contradicting labels | Write a labelling guide and re-label; the model can't learn a rule the labellers don't share |

## Don'ts

- Don't fine-tune to add facts that change; retrieve them.
- Don't report a tuned model's score without the base model's score on the same set.
- Don't train on data you may not use (licences, customer data without consent).
