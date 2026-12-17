#!/usr/bin/env python3
"""Fine-tuning planner: should you fine-tune at all, how much GPU memory a run needs, and whether
the dataset is ready. Standard library only. Never downloads a model or calls an API.

    ft_plan.py decide --need facts,format [--labeled 800] [--changes-often] [--baseline-tried prompt,rag] [--json]
    ft_plan.py memory --params 8B --mode inference|full|lora|qlora [--bytes 2] [--optimizer adam]
                      [--hidden 4096 --layers 32 --rank 16 --modules 4] [--act 0.2] [--json]
    ft_plan.py data train.jsonl [--eval eval.jsonl] [--max-tokens 4096] [--label-field label] [--json]

Memory numbers are planning estimates (weights, gradients, optimizer states, a rough activation
share); real use depends on sequence length, batch size, framework and kernels. Check with a
short run before you book hardware.

Exit: 0 ok, 1 dataset has errors (data), 2 bad input.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter

GPUS = [("24 GB (RTX 4090 / L4 class)", 24), ("40 GB (A100 40G)", 40), ("48 GB (L40S / A6000)", 48),
        ("80 GB (A100 80G / H100)", 80), ("141 GB (H200)", 141)]


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def parse_params(s):
    m = re.fullmatch(r"\s*([\d.]+)\s*([kmbt]?)\s*", str(s).lower())
    if not m:
        die(f"--params wants a number like 8B, 70b, 350M (got {s})")
    return float(m.group(1)) * {"": 1, "k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[m.group(2)]


def gb(x):
    return x / 1e9


# ---------------------------------------------------------------- decide

LADDER = [
    ("prompt", "Write the task, format and 3-5 examples into the prompt; measure on 30-100 real cases."),
    ("rag", "Give the model the facts at query time (retrieval, tools, SQL); facts stay current and citable."),
    ("finetune-lora", "Supervised fine-tuning with LoRA/QLoRA on a few hundred to a few thousand examples of "
                      "the exact input-output behaviour."),
    ("preference", "Preference tuning (DPO/ORPO) on chosen-vs-rejected pairs, after SFT, for tone, safety or "
                   "ranking-style quality that is easy to judge but hard to demonstrate."),
    ("distill", "Distill a large model's outputs into a smaller one to cut cost and latency once quality is "
                "proven."),
]


def cmd_decide(a):
    needs = {n.strip() for n in (a.need or "").split(",") if n.strip()}
    known = {"facts", "fresh-facts", "format", "style", "behavior", "domain-language", "latency", "cost",
             "privacy", "reasoning"}
    bad = needs - known
    if bad:
        die(f"unknown --need {', '.join(sorted(bad))}; use any of {', '.join(sorted(known))}")
    tried = {t.strip() for t in (a.baseline_tried or "").split(",") if t.strip()}
    steps, notes = [], []
    if "prompt" not in tried:
        steps.append("prompt")
        notes.append("No prompt baseline yet: every later step is judged against it, so build it first.")
    if needs & {"facts", "fresh-facts"} or a.changes_often:
        if "rag" not in tried:
            steps.append("rag")
        notes.append("Facts, especially changing ones, belong in retrieval, not in weights: fine-tuning on facts "
                     "is slow to update, hard to cite and can raise hallucination on facts it half-learned.")
    if needs & {"format", "style", "behavior", "domain-language", "reasoning"}:
        if a.labeled is not None and a.labeled < 100:
            notes.append(f"Only {a.labeled} labelled examples: put them in the prompt as examples, or synthesize "
                         "and review more before fine-tuning (aim for 300-1,000+ good ones for LoRA SFT).")
        else:
            steps.append("finetune-lora")
            if "style" in needs or "behavior" in needs:
                notes.append("If 'good' is easier to judge than to write, collect chosen/rejected pairs for "
                             "preference tuning after SFT.")
                steps.append("preference")
    if needs & {"latency", "cost", "privacy"}:
        steps.append("distill")
        notes.append("Latency, cost or data residency point to a smaller self-hosted model: fine-tune or distill "
                     "into it once a bigger model's quality is the reference.")
    seen, plan = set(), []
    for s in steps:
        if s not in seen:
            seen.add(s)
            plan.append(s)
    if not plan:
        plan = ["prompt"]
    res = {"plan": [{"step": s, "what": dict(LADDER)[s]} for s in plan], "notes": notes}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for i, s in enumerate(plan, 1):
            print(f"{i}. {s}: {dict(LADDER)[s]}")
        for n in notes:
            print(f"- {n}")
        print("Move to the next step only when the current one is measured and falls short on the same eval set.")
    return 0


# ---------------------------------------------------------------- memory


def cmd_memory(a):
    n = parse_params(a.params)
    m = a.bytes
    opt_vals = {"sgd": 0, "momentum": 1, "adam": 2, "adamw": 2, "adam8bit": 0.5}[a.optimizer]
    parts = {}
    notes = []
    if a.mode == "inference":
        parts["weights"] = n * m
        parts["activations + KV cache (~20%)"] = n * m * 0.2
        if a.hidden and a.layers and a.seq:
            kv = 2 * a.layers * a.hidden * a.seq * a.batch * m
            parts["activations + KV cache (~20%)"] = max(parts["activations + KV cache (~20%)"], kv)
            notes.append(f"KV cache for {a.batch} x {a.seq} tokens: {gb(kv):.1f} GB (no grouped-query attention "
                         "assumed; GQA models need several times less).")
    elif a.mode == "full":
        parts["weights"] = n * m
        parts["gradients"] = n * m
        if a.mixed_precision:
            parts["fp32 master weights + optimizer states"] = n * (4 + 4 * opt_vals)
            notes.append("Mixed precision: fp32 master copy plus fp32 optimizer states (about 16 bytes per "
                         "parameter in all with Adam).")
        else:
            parts["optimizer states"] = n * opt_vals * m
        parts["activations (rough)"] = n * m * a.act
    else:
        if a.hidden and a.layers:
            trainable = a.layers * a.modules * 2 * a.hidden * a.rank
            notes.append(f"LoRA trainable params: {a.layers} layers x {a.modules} modules x 2 x {a.hidden} x r{a.rank} "
                         f"= {trainable / 1e6:.1f}M ({trainable / n:.3%} of the model).")
        else:
            trainable = n * 0.005
            notes.append("LoRA trainable params assumed 0.5% of the model; pass --hidden --layers --rank for a "
                         "real count.")
        base_bytes = 0.55 if a.mode == "qlora" else m
        parts["frozen base weights" + (" (4-bit NF4 + quant constants)" if a.mode == "qlora" else "")] = n * base_bytes
        parts["adapter weights + gradients + optimizer (fp32)"] = trainable * (4 + 4 + 4 * opt_vals)
        parts["activations (rough)"] = n * 2 * a.act
        if a.mode == "qlora":
            notes.append("QLoRA computes in 16-bit, so activations don't shrink with the 4-bit weights; paged "
                         "optimizers absorb spikes.")
    total = sum(parts.values())
    fits = [name for name, cap in GPUS if gb(total) <= cap * 0.9]
    res = {"params": n, "mode": a.mode, "parts_gb": {k: round(gb(v), 2) for k, v in parts.items()},
           "total_gb": round(gb(total), 1), "fits_single_gpu": fits[:1], "notes": notes}
    if a.json:
        print(json.dumps(res, indent=2))
        return 0
    print(f"{a.params} params, {a.mode}, {m} bytes/weight, optimizer {a.optimizer}")
    for k, v in parts.items():
        print(f"  {k:52} {gb(v):8.1f} GB")
    print(f"  {'total (estimate)':52} {gb(total):8.1f} GB")
    print("  smallest single GPU with 10% headroom: " + (fits[0] if fits else "none; shard across GPUs "
          "(FSDP/DeepSpeed ZeRO), use QLoRA, or a smaller model"))
    for x in notes:
        print(f"- {x}")
    if a.mode in ("full", "lora", "qlora"):
        print("- Activations grow with sequence length x batch and can exceed the weights; gradient "
              "checkpointing trades compute for memory.")
    return 0


# ---------------------------------------------------------------- data


def fmt_of(r):
    if isinstance(r.get("messages"), list):
        return "chat"
    if "prompt" in r and ("completion" in r or "response" in r):
        return "prompt-completion"
    if "instruction" in r and "output" in r:
        return "instruction"
    if "chosen" in r and "rejected" in r:
        return "preference"
    return "unknown"


def io_of(r, f):
    if f == "chat":
        msgs = r["messages"]
        prompt = "\n".join(str(m.get("content", "")) for m in msgs if m.get("role") != "assistant")
        last = msgs[-1] if msgs else {}
        out = str(last.get("content", "")) if last.get("role") == "assistant" else ""
        return prompt, out
    if f == "prompt-completion":
        return str(r["prompt"]), str(r.get("completion", r.get("response", "")))
    if f == "instruction":
        return str(r["instruction"]) + "\n" + str(r.get("input", "")), str(r["output"])
    if f == "preference":
        return str(r.get("prompt", "")), str(r["chosen"])
    return "", ""


def toks(s):
    return math.ceil(len(s.split()) * 4 / 3)


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def load(path):
    rows, bad = [], []
    try:
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        bad.append(n)
    except FileNotFoundError:
        die(f"{path} not found")
    return rows, bad


def cmd_data(a):
    rows, bad = load(a.train)
    if not rows:
        die("no rows")
    formats = Counter(fmt_of(r) for r in rows)
    errors, warns = [], []
    if bad:
        errors.append(f"{len(bad)} lines are not JSON (first: {bad[:5]})")
    if len(formats) > 1:
        errors.append(f"mixed formats {dict(formats)}; use one")
    if formats.get("unknown"):
        errors.append(f"{formats['unknown']} rows in no known format (chat messages, prompt/completion, "
                      "instruction/output, prompt/chosen/rejected)")
    ins, outs, sizes = [], [], []
    no_answer = []
    for i, r in enumerate(rows):
        f = fmt_of(r)
        p, o = io_of(r, f)
        ins.append(norm(p))
        outs.append(o)
        sizes.append(toks(p) + toks(o))
        if f != "unknown" and not o.strip():
            no_answer.append(i + 1)
        if f == "chat":
            roles = [m.get("role") for m in r["messages"]]
            if any(x not in ("system", "user", "assistant", "tool") for x in roles):
                warns.append(f"row {i + 1}: unexpected role in {roles}")
    if no_answer:
        errors.append(f"{len(no_answer)} rows end without an assistant answer / have an empty output "
                      f"(rows {no_answer[:8]})")
    dup = [k for k, c in Counter(zip(ins, map(norm, outs))).items() if c > 1]
    if dup:
        warns.append(f"{len(dup)} exact duplicate examples; dedupe so they don't get extra weight")
    answers = {}
    for p_, o_ in zip(ins, outs):
        answers.setdefault(p_, set()).add(norm(o_))
    conflicting = sum(1 for v in answers.values() if len(v) > 1)
    if conflicting:
        warns.append(f"{conflicting} prompts appear with different answers; check they don't contradict each other")
    over = sum(1 for s in sizes if s > a.max_tokens)
    if over:
        warns.append(f"{over} examples over {a.max_tokens} tokens (est.) will be truncated; split or raise the limit")
    short = sum(1 for o in outs if 0 < toks(o) < 5)
    if short / len(rows) > 0.3:
        warns.append(f"{short} outputs under 5 tokens: fine for labels, but the model will learn to answer tersely")
    systems = Counter(str(r["messages"][0].get("content", ""))[:200] for r in rows
                      if fmt_of(r) == "chat" and r["messages"] and r["messages"][0].get("role") == "system")
    if len(systems) > 5:
        warns.append(f"{len(systems)} different system prompts; train with the system prompt you'll use in "
                     "production")
    if a.label_field:
        labels = Counter(str(r.get(a.label_field)) for r in rows)
        top = labels.most_common(1)[0]
        if top[1] / len(rows) > 0.8 and len(labels) > 1:
            warns.append(f"label '{top[0]}' is {top[1] / len(rows):.0%} of rows; balance or the model will "
                         f"default to it ({dict(labels)})")
    leak = 0
    if a.eval:
        ev, evbad = load(a.eval)
        ev_in = {norm(io_of(r, fmt_of(r))[0]) for r in ev}
        leak = sum(1 for p in set(ins) if p in ev_in)
        if leak:
            errors.append(f"{leak} eval prompts also appear in train; remove them from train or the eval "
                          "will overstate quality")
    if len(rows) < 100:
        warns.append(f"only {len(rows)} examples; LoRA SFT usually needs a few hundred good ones to beat "
                     "few-shot prompting")
    srt = sorted(sizes)
    res = {"rows": len(rows), "formats": dict(formats), "tokens_est": {"median": srt[len(srt) // 2],
           "p95": srt[min(len(srt) - 1, int(0.95 * len(srt)))], "max": srt[-1], "total": sum(sizes)},
           "errors": errors, "warnings": warns, "train_eval_overlap": leak}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        t = res["tokens_est"]
        print(f"rows {len(rows)}  format {dict(formats)}  tokens/example (est.) median {t['median']} p95 {t['p95']} "
              f"max {t['max']}  total {t['total']:,}")
        for e in errors:
            print(f"ERROR {e}")
        for w in warns:
            print(f"warn  {w}")
        if not errors and not warns:
            print("no problems found")
    return 1 if errors else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("decide")
    s.add_argument("--need", required=True)
    s.add_argument("--labeled", type=int)
    s.add_argument("--changes-often", action="store_true")
    s.add_argument("--baseline-tried", default="")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("memory")
    s.add_argument("--params", required=True)
    s.add_argument("--mode", choices=["inference", "full", "lora", "qlora"], required=True)
    s.add_argument("--bytes", type=float, default=2, help="bytes per weight: 4 fp32, 2 bf16/fp16, 1 int8, 0.5 int4")
    s.add_argument("--optimizer", choices=["sgd", "momentum", "adam", "adamw", "adam8bit"], default="adamw")
    s.add_argument("--no-mixed-precision", dest="mixed_precision", action="store_false")
    s.add_argument("--hidden", type=int)
    s.add_argument("--layers", type=int)
    s.add_argument("--rank", type=int, default=16)
    s.add_argument("--modules", type=int, default=4, help="LoRA target matrices per layer (q,k,v,o = 4)")
    s.add_argument("--seq", type=int)
    s.add_argument("--batch", type=int, default=1)
    s.add_argument("--act", type=float, default=0.2, help="activation memory as a share of 16-bit weights")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("data")
    s.add_argument("train")
    s.add_argument("--eval")
    s.add_argument("--max-tokens", type=int, default=4096)
    s.add_argument("--label-field")
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    return {"decide": cmd_decide, "memory": cmd_memory, "data": cmd_data}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
