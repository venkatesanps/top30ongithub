# Fine-tuning methods and starting settings

Summarised from the sources at the end (checked 2026-12-16). Defaults are starting points to
change one at a time, not tuned values.

## Which method

| Method | What trains | Use when | Watch for |
|---|---|---|---|
| Full fine-tuning | all weights | large, clean dataset; big domain shift; hardware for ~16 bytes/param | forgetting, cost, one full copy per task |
| LoRA | low-rank adapters on chosen matrices (often attention q,k,v,o; sometimes MLP too) | most supervised fine-tuning | rank too low for the task; target modules matter |
| QLoRA | LoRA adapters over a 4-bit (NF4) frozen base | memory is the limit (70B on one 80 GB GPU) | slower per step; activations still 16-bit |
| DoRA | splits weights into magnitude and direction, adapts the direction with LoRA | LoRA underfits | newer, fewer tools |
| Adapters / prefix / prompt tuning | small inserted layers or learned prompt vectors | many tasks on one base, tiny budgets | usually behind LoRA on quality |
| Half fine-tuning | freezes half the parameters each round | limiting forgetting in continual training | less common tooling |
| DPO / ORPO | policy from chosen vs rejected pairs (ORPO folds SFT and preference into one stage) | after SFT, for preferences easier to judge than to write | needs good pairs; DPO needs a reference model |
| PPO (RLHF) | policy against a reward model | when a reward model exists and DPO isn't enough | complex, unstable, expensive |
| Distillation | small model on a large model's outputs | cost and latency once quality is proven | check licences of the teacher's outputs |

Several LoRA adapters can share one base model at serving time, and adapters can be merged into
the base for a single deployable model. Model merging (averaging or combining weights of
fine-tuned variants) can combine tasks without retraining.

## Starting settings for LoRA SFT

| Setting | Start | Notes |
|---|---|---|
| rank r | 8-16 | raise to 32-64 if it underfits a hard task |
| alpha | 2 x r | scale of the adapter update |
| dropout | 0.05 | |
| target modules | q,k,v,o (add MLP up/down/gate for harder tasks) | more modules = more trainable params |
| learning rate | 1e-4 to 2e-4 (LoRA); about 1e-5 (full) | lower if loss spikes |
| epochs | 1-3 | more epochs on small data overfit fast |
| batch | as memory allows, with gradient accumulation | |
| max length | p95 of your examples | from `ft_plan.py data` |
| precision | bf16 where supported | |

## Seven stages (from the CeADAR guide)

1. Dataset preparation: collect, clean, format, balance, split (de-duplicate before splitting).
2. Model initialisation: base model choice, tokenizer and chat template.
3. Training environment: hardware, framework, hyperparameters, optimizer (AdamW is the default).
4. Fine-tuning: full or parameter-efficient.
5. Evaluation and validation: held-out set, task metrics, safety checks.
6. Deployment: merge or serve adapters, quantize if needed.
7. Monitoring and maintenance: drift, feedback, scheduled re-training.

## Memory rules of thumb (Huyen, chapter 7)

- Inference: parameters x bytes per parameter x about 1.2 (the 20% covers activations and KV
  cache at modest context and batch). A 13B model in 16-bit needs about 31 GB.
- Training adds gradients and optimizer states for each trainable parameter: Adam keeps two
  values, momentum one, SGD none. Full Adam on 13B in 16-bit: 13B x 3 x 2 bytes = 78 GB on top of
  the weights. With 1B trainable parameters it is about 6 GB, which is why PEFT helps.
- Activations can exceed the weights for long sequences; gradient checkpointing recomputes them
  to save memory at the cost of time.

## Sources

- Chip Huyen, *AI Engineering* (O'Reilly, 2024), chapter 7 "Finetuning" and chapter 8 "Dataset
  Engineering".
- Venkatesh Balavadhani Parthasarathy, Ahtsham Zafar, Aafaq Khan and Arsalan Shahid, "The
  Ultimate Guide to Fine-Tuning LLMs from Basics to Breakthroughs" (v1.1), CeADAR, October 2024,
  https://arxiv.org/abs/2408.13296
- Avi Chawla and Akshay Pachaar, *AI Engineering* (Daily Dose of Data Science, 2025 edition),
  "Fine-tuning" chapter (LoRA, QLoRA, generating an instruction dataset).
