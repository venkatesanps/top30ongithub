#!/usr/bin/env python3
"""RAG evaluation without a framework: retrieval metrics against a gold set, chunk health, grounding
checks on answers, and a 2x2 that says whether a failure is retrieval's or generation's.
Standard library only. Never calls a model or a vector store.

    rag_eval.py gold gold.jsonl chunks.jsonl [--json]
    rag_eval.py retrieval gold.jsonl run.jsonl [--k 1,3,5,10] [--min-recall 5=0.8] [--json]
    rag_eval.py chunks chunks.jsonl [--min-tokens 50] [--max-tokens 1000] [--json]
    rag_eval.py answers answers.jsonl [--judge-out judge_cases.jsonl] [--json]
    rag_eval.py diagnose gold.jsonl run.jsonl verdicts.jsonl [--k 5] [--json]

gold.jsonl     {"qid": "q1", "question": "...", "relevant": ["doc3#2", "doc9#0"]}
               or graded: {"qid": "q1", "relevant": {"doc3#2": 2, "doc9#0": 1}}
run.jsonl      {"qid": "q1", "retrieved": ["doc3#2", "doc1#4", ...]}   (ranked, best first)
chunks.jsonl   {"id": "doc3#2", "text": "...", "source": "policies/refunds.md"}
answers.jsonl  {"qid": "q1", "question": "...", "answer": "...", "contexts": ["...", "..."]}
verdicts.jsonl {"qid": "q1", "verdict": "pass" | "fail"}   (from your judge or human review)

Exit codes: 0 ok, 1 a --min-recall threshold failed or the gold set has errors, 2 bad input.
"""
import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        die(f"{path}:{n} is not JSON ({e})")
    except FileNotFoundError:
        die(f"{path} not found")
    return out


def emit(obj, as_json, text):
    print(json.dumps(obj, indent=2) if as_json else text)


def tokens(text):
    """Rough token count: ~0.75 words per token for English prose."""
    return math.ceil(len(text.split()) * 4 / 3)


# ---------------------------------------------------------------- retrieval


def load_gold(path):
    gold = {}
    for g in read_jsonl(path):
        if "qid" not in g or "relevant" not in g:
            die(f"gold row lacks qid or relevant: {g}")
        rel = g["relevant"]
        gold[str(g["qid"])] = {str(k): float(v) for k, v in rel.items()} if isinstance(rel, dict) \
            else {str(k): 1.0 for k in rel}
    return gold


def load_run(path):
    run = {}
    for r in read_jsonl(path):
        if "qid" not in r or "retrieved" not in r:
            die(f"run row lacks qid or retrieved: {r}")
        run[str(r["qid"])] = [str(x) for x in r["retrieved"]]
    return run


def metrics_for(rel, ret, k):
    top = ret[:k]
    hits = [d for d in top if rel.get(d, 0) > 0]
    n_rel = sum(1 for v in rel.values() if v > 0)
    dcg = sum((2 ** rel.get(d, 0) - 1) / math.log2(i + 2) for i, d in enumerate(top))
    ideal = sorted((v for v in rel.values() if v > 0), reverse=True)[:k]
    idcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(ideal))
    return {"hit": 1.0 if hits else 0.0, "recall": len(set(hits)) / n_rel if n_rel else 0.0,
            "precision": len(hits) / k, "ndcg": dcg / idcg if idcg else 0.0}


def rr(rel, ret):
    for i, d in enumerate(ret):
        if rel.get(d, 0) > 0:
            return 1 / (i + 1)
    return 0.0


def cmd_retrieval(a):
    gold, run = load_gold(a.gold), load_run(a.run)
    ks = sorted({int(x) for x in a.k.split(",")})
    missing = [q for q in gold if q not in run]
    qids = [q for q in gold if q in run]
    if not qids:
        die("no qid appears in both files")
    agg = {k: defaultdict(float) for k in ks}
    per_q = {}
    for q in qids:
        per_q[q] = {k: metrics_for(gold[q], run[q], k) for k in ks}
        for k in ks:
            for m, v in per_q[q][k].items():
                agg[k][m] += v
    n = len(qids)
    table = {k: {m: v / n for m, v in agg[k].items()} for k in ks}
    mrr = sum(rr(gold[q], run[q]) for q in qids) / n
    kmax = max(ks)
    misses = [q for q in qids if per_q[q][kmax]["hit"] == 0]
    partial = [q for q in qids if 0 < per_q[q][kmax]["recall"] < 1]
    res = {"queries": n, "missing_from_run": missing, "mrr": mrr,
           "at_k": {str(k): v for k, v in table.items()}, "miss_at_max_k": misses, "partial_at_max_k": partial}
    fail = []
    for spec in a.min_recall or []:
        try:
            k, thr = spec.split("=")
            k, thr = int(k), float(thr)
        except ValueError:
            die(f"--min-recall wants K=VALUE, got {spec}")
        if k not in table:
            die(f"--min-recall k={k} not in --k {a.k}")
        if table[k]["recall"] < thr:
            fail.append(f"recall@{k} {table[k]['recall']:.3f} < {thr}")
    res["failed_thresholds"] = fail
    t = [f"queries {n}   MRR {mrr:.3f}" + (f"   ({len(missing)} gold queries missing from run)" if missing else "")]
    t.append("  k     hit  recall  precision   nDCG")
    for k in ks:
        r = table[k]
        t.append(f"{k:>3}  {r['hit']:.3f}   {r['recall']:.3f}      {r['precision']:.3f}  {r['ndcg']:.3f}")
    if misses:
        t.append(f"no relevant chunk in top {kmax} ({len(misses)}): " + ", ".join(misses[:15]))
    if partial:
        t.append(f"some relevant chunks missing at {kmax} ({len(partial)}): " + ", ".join(partial[:15]))
    t += [f"FAIL: {f}" for f in fail]
    emit(res, a.json, "\n".join(t))
    return 1 if fail else 0


def cmd_gold(a):
    rows = read_jsonl(a.gold)
    ids = {str(c.get("id")) for c in read_jsonl(a.chunks)}
    seen, dup_q, unknown, unanswerable, no_q = set(), [], [], [], []
    for g in rows:
        q = str(g.get("qid"))
        if q in seen:
            dup_q.append(q)
        seen.add(q)
        if not str(g.get("question", "")).strip():
            no_q.append(q)
        rel = g.get("relevant") or {}
        rel = list(rel) if isinstance(rel, dict) else rel
        if not rel:
            unanswerable.append(q)
        unknown += [(q, r) for r in rel if str(r) not in ids]
    res = {"questions": len(rows), "duplicate_qids": dup_q, "missing_question_text": no_q,
           "unanswerable": unanswerable, "unknown_chunk_ids": unknown[:50]}
    t = [f"questions {len(rows)}   unanswerable (no relevant ids) {len(unanswerable)}   duplicate qids {len(dup_q)}"
         f"   missing question text {len(no_q)}"]
    t.append(f"relevant ids not in the chunk export: {len(unknown)} " + ", ".join(f"{q}->{r}" for q, r in unknown[:10]))
    if not unanswerable:
        t.append("add a few questions the corpus can't answer, so abstention gets tested")
    bad = bool(dup_q or unknown)
    t.append("FAIL: fix the gold set before scoring" if bad else "gold set OK")
    emit(res, a.json, "\n".join(t))
    return 1 if bad else 0


# ---------------------------------------------------------------- chunks


def shingles(text, n=5):
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))} if w else set()


def minhash(sh, perms=32):
    if not sh:
        return tuple([0] * perms)
    return tuple(min(int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8, salt=str(p).encode()).digest(), "big")
                     for s in sh) for p in range(perms))


def cmd_chunks(a):
    rows = read_jsonl(a.chunks)
    if not rows:
        die("no chunks")
    for r in rows:
        if "text" not in r:
            die(f"chunk lacks text: {str(r)[:80]}")
    sizes = [tokens(r["text"]) for r in rows]
    srt = sorted(sizes)

    def pct(p):
        return srt[min(len(srt) - 1, int(p * len(srt)))]
    tiny = [r.get("id", i) for i, (r, s) in enumerate(zip(rows, sizes)) if s < a.min_tokens]
    huge = [r.get("id", i) for i, (r, s) in enumerate(zip(rows, sizes)) if s > a.max_tokens]
    cut_end = [r.get("id", i) for i, r in enumerate(rows)
               if r["text"].strip() and not re.search(r"[.!?:;)\]\"'`|]\s*$", r["text"].strip())]
    cut_start = [r.get("id", i) for i, r in enumerate(rows) if re.match(r"\s*[a-z]", r["text"])]
    no_src = [r.get("id", i) for i, r in enumerate(rows) if not (r.get("source") or r.get("metadata"))]
    norm = defaultdict(list)
    for i, r in enumerate(rows):
        norm[re.sub(r"\W+", " ", r["text"].lower()).strip()].append(r.get("id", i))
    exact = [v for v in norm.values() if len(v) > 1]
    near = []
    if len(rows) <= 20000:
        sh = [shingles(r["text"]) for r in rows]
        mh = [minhash(s) for s in sh]
        buckets = defaultdict(list)
        for i, m in enumerate(mh):
            for b in range(8):
                buckets[(b, m[b * 4:(b + 1) * 4])].append(i)
        seen = set()
        for idx in buckets.values():
            for x in range(len(idx)):
                for y in range(x + 1, len(idx)):
                    i, j = idx[x], idx[y]
                    if (i, j) in seen:
                        continue
                    seen.add((i, j))
                    inter = len(sh[i] & sh[j])
                    union = len(sh[i] | sh[j]) or 1
                    jac = inter / union
                    if 0.8 <= jac < 1.0 and norm_key(rows[i]) != norm_key(rows[j]):
                        near.append((rows[i].get("id", i), rows[j].get("id", j), round(jac, 2)))
    n = len(rows)
    res = {"chunks": n, "tokens": {"min": srt[0], "p10": pct(0.1), "median": statistics.median(srt),
                                   "p90": pct(0.9), "max": srt[-1]},
           "tiny": tiny[:50], "huge": huge[:50], "cut_mid_sentence_end": len(cut_end),
           "starts_lowercase": len(cut_start), "no_source": len(no_src), "exact_duplicate_groups": exact[:20],
           "near_duplicates": near[:30]}
    t = [f"chunks {n}   tokens (est.) min {srt[0]}  p10 {pct(0.1)}  median {statistics.median(srt):g}  "
         f"p90 {pct(0.9)}  max {srt[-1]}"]
    t.append(f"under {a.min_tokens} tokens: {len(tiny)} ({len(tiny) / n:.0%})   over {a.max_tokens}: "
             f"{len(huge)} ({len(huge) / n:.0%})")
    t.append(f"end mid-sentence: {len(cut_end)} ({len(cut_end) / n:.0%})   start lowercase (cut): "
             f"{len(cut_start)} ({len(cut_start) / n:.0%})")
    t.append(f"no source/metadata (can't cite): {len(no_src)}   exact duplicate groups: {len(exact)}   "
             f"near-duplicate pairs (Jaccard 0.8-1.0): {len(near)}")
    if near:
        t.append("  e.g. " + ", ".join(f"{x}~{y} ({j})" for x, y, j in near[:5]))
    if len(cut_end) / n > 0.3:
        t.append("many chunks end mid-sentence: split on sentence or heading boundaries (recursive or "
                 "structure-based chunking)")
    if len(tiny) / n > 0.1:
        t.append("many tiny chunks: merge short sections with their heading or neighbour")
    emit(res, a.json, "\n".join(t))
    return 0


def norm_key(r):
    return re.sub(r"\W+", " ", r["text"].lower()).strip()


# ---------------------------------------------------------------- answers


IDK = re.compile(r"\b(i don'?t know|not sure|cannot find|can'?t find|no information|not mentioned|"
                 r"unable to (?:find|answer)|the context does not)\b", re.I)
STOP = set("the a an and or of to in on for is are was were be been it this that with as by at from "
           "you your we our i they their can will would should could not no yes do does did".split())


def content_words(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 2}


def cmd_answers(a):
    rows = read_jsonl(a.answers)
    if not rows:
        die("no answers")
    out_rows = []
    low_overlap, idk, empty_ctx, numbers_unseen = [], [], [], []
    for r in rows:
        for k in ("qid", "answer"):
            if k not in r:
                die(f"answer row lacks {k}")
        ctx = " ".join(r.get("contexts") or [])
        if not ctx.strip():
            empty_ctx.append(r["qid"])
        if IDK.search(r["answer"]):
            idk.append(r["qid"])
        aw, cw = content_words(r["answer"]), content_words(ctx)
        ov = len(aw & cw) / len(aw) if aw else 1.0
        if ctx.strip() and ov < 0.5 and not IDK.search(r["answer"]):
            low_overlap.append((r["qid"], round(ov, 2)))
        nums = set(re.findall(r"\d[\d,.%$]*", r["answer"])) - set(re.findall(r"\d[\d,.%$]*", ctx))
        if nums and ctx.strip():
            numbers_unseen.append((r["qid"], sorted(nums)[:5]))
        for check, q in (("faithfulness", "Is every claim in the answer supported by the contexts? "
                          "Quote any claim that is not."),
                         ("answer_relevance", "Does the answer address the question that was asked?"),
                         ("context_sufficiency", "Do the contexts contain what is needed to answer the question?")):
            out_rows.append({"case_id": f"{r['qid']}:{check}", "qid": r["qid"], "check": check, "instruction": q,
                             "question": r.get("question", ""), "answer": r["answer"],
                             "contexts": r.get("contexts") or []})
    if a.judge_out:
        with open(a.judge_out, "w", encoding="utf-8") as fh:
            for o in out_rows:
                fh.write(json.dumps(o) + "\n")
    n = len(rows)
    res = {"answers": n, "abstained": idk, "no_context": empty_ctx, "low_overlap": low_overlap,
           "numbers_not_in_context": numbers_unseen, "judge_cases": len(out_rows) if a.judge_out else 0}
    t = [f"answers {n}   abstained {len(idk)} ({len(idk) / n:.0%})   no context retrieved {len(empty_ctx)}"]
    t.append(f"low word overlap with context (<50%, possible ungrounded): {len(low_overlap)} "
             + ", ".join(f"{q}({o})" for q, o in low_overlap[:10]))
    t.append(f"numbers in the answer that appear in no context: {len(numbers_unseen)} "
             + ", ".join(f"{q}{v}" for q, v in numbers_unseen[:10]))
    if a.judge_out:
        t.append(f"wrote {len(out_rows)} judge cases (faithfulness, answer relevance, context sufficiency) to "
                 f"{a.judge_out}; calibrate that judge with the llm-judge skill before trusting it")
    emit(res, a.json, "\n".join(t))
    return 0


# ---------------------------------------------------------------- diagnose


def cmd_diagnose(a):
    gold, run = load_gold(a.gold), load_run(a.run)
    ver = {str(v["qid"]): str(v.get("verdict", "")).strip().lower() for v in read_jsonl(a.verdicts)}
    cells = defaultdict(list)
    for q, v in ver.items():
        if q not in gold or q not in run or v not in ("pass", "fail"):
            continue
        hit = metrics_for(gold[q], run[q], a.k)["hit"] > 0
        cells[(hit, v)].append(q)
    n = sum(len(x) for x in cells.values())
    if not n:
        die("no qid has gold, run and a pass/fail verdict")
    names = {(True, "pass"): "retrieved + answered well",
             (True, "fail"): "GENERATION problem: right chunk retrieved, answer still wrong",
             (False, "fail"): "RETRIEVAL problem: no relevant chunk in top k",
             (False, "pass"): "passed without the gold chunk (gold set incomplete, or answered from memory)"}
    res = {"k": a.k, "n": n, "cells": {names[c]: cells.get(c, []) for c in names}}
    t = [f"{n} answered queries, relevant chunk judged at k={a.k}"]
    for c, name in names.items():
        q = cells.get(c, [])
        t.append(f"{len(q):>4} ({len(q) / n:.0%})  {name}" + (f": {', '.join(q[:8])}" if q and c != (True, 'pass') else ""))
    gen, ret = len(cells.get((True, "fail"), [])), len(cells.get((False, "fail"), []))
    if gen or ret:
        t.append("fix first: " + ("generation (prompt, context order, model)" if gen > ret
                                  else "retrieval (chunking, hybrid search, reranker, query rewrite)"))
    emit(res, a.json, "\n".join(t))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("gold")
    s.add_argument("gold")
    s.add_argument("chunks")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("retrieval")
    s.add_argument("gold")
    s.add_argument("run")
    s.add_argument("--k", default="1,3,5,10")
    s.add_argument("--min-recall", action="append")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("chunks")
    s.add_argument("chunks")
    s.add_argument("--min-tokens", type=int, default=50)
    s.add_argument("--max-tokens", type=int, default=1000)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("answers")
    s.add_argument("answers")
    s.add_argument("--judge-out")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("diagnose")
    s.add_argument("gold")
    s.add_argument("run")
    s.add_argument("verdicts")
    s.add_argument("--k", type=int, default=5)
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    return {"gold": cmd_gold, "retrieval": cmd_retrieval, "chunks": cmd_chunks, "answers": cmd_answers,
            "diagnose": cmd_diagnose}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
