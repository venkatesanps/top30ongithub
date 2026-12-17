#!/usr/bin/env python3
"""LLM-as-a-judge toolkit: lint a judge prompt, calibrate the judge against human labels, and
measure its biases. Standard library only. Never calls a model.

    judge.py lint judge_prompt.md [--json]
    judge.py calibrate labels.csv --human human --judge judge [--positive pass] [--segment col]
                       [--human2 col] [--ordinal] [--id col] [--json]
    judge.py auroc labels.csv --human human --score judge_score [--positive pass] [--json]
    judge.py swap pairs.jsonl --out cases.jsonl
    judge.py position cases.jsonl results.jsonl [--json]
    judge.py length labels.csv --text output --score judge_score [--json]
    judge.py repeat runs.csv --id id --judge judge [--json]

Exit codes: 0 ok, 1 a check failed its threshold (lint error, kappa below --min-kappa,
position consistency below --min-consistency), 2 bad input.
"""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# ---------------------------------------------------------------- helpers


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except FileNotFoundError:
        die(f"{path} not found")
    if not rows:
        die(f"{path} has no rows")
    return rows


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


def need_cols(rows, *cols):
    missing = [c for c in cols if c and c not in rows[0]]
    if missing:
        die(f"column(s) {', '.join(missing)} not in CSV (has: {', '.join(rows[0])})")


def norm(v):
    return str(v).strip().lower()


def emit(obj, as_json, text):
    if as_json:
        print(json.dumps(obj, indent=2))
    else:
        print(text)


# ---------------------------------------------------------------- lint

CRITERIA_WORDS = ["accuracy", "accurate", "correct", "relevance", "relevant", "fluency", "fluent", "coherence",
                  "coherent", "helpful", "completeness", "complete", "tone", "safety", "safe", "concise",
                  "conciseness", "faithful", "grounded", "groundedness", "clarity", "clear", "style", "format"]
SLOT = re.compile(r"(\{\{?\s*[\w.]+\s*\}?\}|<<\s*\w+\s*>>|\$\{\w+\}|\[[A-Z_]{3,}\])")


def lint_prompt(text):
    low = text.lower()
    lines = text.split("\n")
    f = []

    def add(rule, sev, msg, line=None):
        f.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    def line_of(pattern):
        for i, ln in enumerate(lines, 1):
            if re.search(pattern, ln, re.I):
                return i
        return None

    wide = re.search(r"\b(?:1|0)\s*(?:-|to|–)\s*(10|100)\b|\bout of (10|100)\b|/\s*10\b", low)
    if wide:
        add("J01", "warning", "Scale wider than 1-5. Judges spread scores unevenly on wide scales; use pass/fail "
            "per criterion or a 3-point scale with anchors.", line_of(re.escape(wide.group(0))))
    has_scale = re.search(r"\b(score|rate|rating|scale)\b", low)
    anchors = len(re.findall(r"^\s*[-*]?\s*\(?[0-5]\)?\s*(?:=|:|-|–)\s*\w", text, re.M))
    if has_scale and not re.search(r"\b(pass|fail)\b", low) and anchors < 2:
        add("J02", "warning", "Numeric score with no anchors. Describe what each level looks like "
            "(\"1 = ...\", \"2 = ...\").", line_of(r"\b(score|rate|rating|scale)\b"))
    if not re.search(r"\b(quote|evidence|cite|excerpt|span)\b", low):
        add("J03", "warning", "No evidence requirement. Ask for the exact quote from the output that supports "
            "each verdict; verdicts without evidence can't be audited.")
    crit = sorted({w for w in CRITERIA_WORDS if re.search(rf"\b{w}\b", low)})
    n_scores = len(re.findall(r"\"?\b\w*(score|verdict|label)\b\"?\s*:", low))
    if len({c[:5] for c in crit}) >= 3 and n_scores <= 1:
        add("J04", "warning", f"Several criteria ({', '.join(crit[:6])}) folded into one score. Give each "
            "criterion its own verdict so a failure says which one.")
    if not re.search(r"\bjson\b|\"\w+\"\s*:|^\s*(verdict|score|label)\s*:", text, re.I | re.M):
        add("J05", "error", "No output format. Specify exact fields (for example JSON with reasoning, "
            "evidence, verdict) so the verdict can be parsed.")
    else:
        rpos = re.search(r"(reason|reasoning|explanation|rationale|critique)\"?\s*:", low)
        vpos = re.search(r"(verdict|score|label)\"?\s*:", low)
        if rpos and vpos and vpos.start() < rpos.start():
            add("J06", "info", "Verdict comes before reasoning in the output format. Put reasoning first so the "
                "verdict is conditioned on it.", line_of(r"(verdict|score|label)\"?\s*:"))
    pairwise = re.search(r"\b(response a|response b|output a|output b|which (?:response|answer|output) is better|"
                         r"pairwise|assistant a|assistant b)\b", low)
    if pairwise:
        if not re.search(r"\b(length|longer|verbose|verbosity)\b", low):
            add("J07", "warning", "Pairwise prompt without a length rule. Say that length is not quality "
                "(verbosity bias).", line_of(pairwise.group(0)))
        if not re.search(r"\b(order|position|presented first)\b", low):
            add("J07b", "warning", "Pairwise prompt without an order rule. Say the order is random, and run each "
                "pair both ways (`judge.py swap`).", line_of(pairwise.group(0)))
    if not re.search(r"(cannot[ _](?:be[ _])?(?:judge|determine|assess)|insufficient|not enough information|"
                     r"unknown|n/a|unsure|can't tell)", low):
        add("J08", "info", "No way to abstain. Allow \"cannot judge\" with a reason so the judge doesn't guess "
            "when the input is missing context.")
    slots = SLOT.findall(text)
    for s in slots:
        i = next((k for k, ln in enumerate(lines, 1) if s in ln), None)
        ln = lines[i - 1] if i else ""
        around = "\n".join(lines[max(0, (i or 1) - 2): (i or 1) + 1])
        if not re.search(r"(<\w+>|</\w+>|```|\"\"\"|###|'''|\"" + re.escape(s) + r"\")", around):
            add("J09", "error", f"Slot {s} is not delimited. Wrap the output being judged in tags so text inside "
                "it can't pose as instructions to the judge.", i)
            break
    if re.search(r"\b(correct|accurate|accuracy|factual|true)\b", low) and not re.search(
            r"\b(reference|gold|expected answer|ground truth|source|context)\b", low):
        add("J10", "warning", "Judges correctness with no reference answer or source. Without one the judge "
            "grades plausibility, not truth; pass a reference or the retrieved context.",
            line_of(r"\b(correct|accurate|accuracy|factual)\b"))
    return f


def cmd_lint(a):
    try:
        text = Path(a.prompt).read_text(encoding="utf-8")
    except FileNotFoundError:
        die(f"{a.prompt} not found")
    f = lint_prompt(text)
    errors = sum(1 for x in f if x["severity"] == "error")
    out = [f"{x['rule']:4} {x['severity']:7} line {x['line'] or '-':>3}  {x['message']}" for x in f]
    emit({"file": a.prompt, "findings": f, "errors": errors}, a.json,
         "\n".join(out) if out else "no findings")
    return 1 if errors else 0


# ---------------------------------------------------------------- agreement


def cohen_kappa(x, y, weights=None):
    labels = sorted(set(x) | set(y), key=lambda v: (not _isnum(v), float(v) if _isnum(v) else 0, v))
    n = len(x)
    if n == 0:
        return float("nan")
    idx = {lab: i for i, lab in enumerate(labels)}
    k = len(labels)
    if k == 1:
        return 1.0
    obs = [[0] * k for _ in range(k)]
    for a, b in zip(x, y):
        obs[idx[a]][idx[b]] += 1
    rx = [sum(r) for r in obs]
    cy = [sum(obs[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        if weights == "quadratic":
            vals = [float(v) for v in labels]
            span = (max(vals) - min(vals)) or 1
            return ((vals[i] - vals[j]) / span) ** 2
        return 0.0 if i == j else 1.0

    po = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    pe = sum(w(i, j) * rx[i] * cy[j] for i in range(k) for j in range(k)) / (n * n)
    if pe == 0:
        return 1.0
    return 1 - po / pe


def _isnum(v):
    try:
        float(v)
        return True
    except ValueError:
        return False


def kappa_band(k):
    if k != k:
        return "n/a"
    return ("poor" if k < 0.2 else "fair" if k < 0.4 else "moderate" if k < 0.6
            else "substantial" if k < 0.8 else "near perfect")


def prf(x, y, pos):
    tp = sum(1 for h, j in zip(x, y) if h == pos and j == pos)
    fp = sum(1 for h, j in zip(x, y) if h != pos and j == pos)
    fn = sum(1 for h, j in zip(x, y) if h == pos and j != pos)
    tn = len(x) - tp - fp - fn
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * p * r / (p + r) if p == p and r == r and p + r else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": p, "recall": r, "f1": f1}


def fmt(v):
    return "n/a" if v != v else f"{v:.3f}"


def cmd_calibrate(a):
    rows = read_csv(a.file)
    need_cols(rows, a.human, a.judge, a.segment, a.human2, a.id)
    rows = [r for r in rows if norm(r[a.human]) and norm(r[a.judge])]
    h = [norm(r[a.human]) for r in rows]
    j = [norm(r[a.judge]) for r in rows]
    if a.ordinal and not all(_isnum(v) for v in h + j):
        die("--ordinal needs numeric labels in both columns")
    n = len(h)
    agree = sum(1 for p, q in zip(h, j) if p == q) / n
    kap = cohen_kappa(h, j)
    res = {"n": n, "agreement": agree, "kappa": kap, "kappa_band": kappa_band(kap),
           "human_dist": dict(Counter(h)), "judge_dist": dict(Counter(j))}
    if a.ordinal:
        res["weighted_kappa_quadratic"] = cohen_kappa(h, j, "quadratic")
    labels = sorted(set(h) | set(j))
    res["confusion"] = {f"human={x}": {f"judge={y}": sum(1 for p, q in zip(h, j) if p == x and q == y)
                                       for y in labels} for x in labels}
    pos = norm(a.positive) if a.positive else None
    if pos:
        res["positive"] = pos
        res["prf"] = prf(h, j, pos)
    if a.human2:
        h2 = [norm(r[a.human2]) for r in rows]
        res["human_human_kappa"] = cohen_kappa(h, h2)
    if a.segment:
        seg = defaultdict(list)
        for r, p, q in zip(rows, h, j):
            seg[r[a.segment]].append((p, q))
        res["segments"] = {s: {"n": len(v), "agreement": sum(p == q for p, q in v) / len(v),
                               "kappa": cohen_kappa([p for p, _ in v], [q for _, q in v])}
                           for s, v in sorted(seg.items())}
    ids = [r[a.id] if a.id else str(i + 2) for i, r in enumerate(rows)]
    res["disagreements"] = [{"id": i, "human": p, "judge": q} for i, p, q in zip(ids, h, j) if p != q][:50]
    fail = a.min_kappa is not None and (kap != kap or kap < a.min_kappa)
    res["passed"] = not fail
    t = [f"rows {n}   agreement {agree:.1%}   Cohen's kappa {fmt(kap)} ({kappa_band(kap)})"]
    if a.ordinal:
        t.append(f"quadratic weighted kappa {fmt(res['weighted_kappa_quadratic'])}")
    if a.human2:
        t.append(f"human-vs-human kappa {fmt(res['human_human_kappa'])}  (the ceiling a judge can reach)")
    t.append(f"human labels {res['human_dist']}   judge labels {res['judge_dist']}")
    if pos:
        m = res["prf"]
        t.append(f"positive='{pos}': precision {fmt(m['precision'])} recall {fmt(m['recall'])} "
                 f"f1 {fmt(m['f1'])}  (tp {m['tp']} fp {m['fp']} fn {m['fn']} tn {m['tn']})")
    t.append("confusion (rows human, cols judge):")
    t.append("            " + " ".join(f"{y:>10}" for y in labels))
    for x in labels:
        t.append(f"{x:>10}  " + " ".join(f"{res['confusion'][f'human={x}'][f'judge={y}']:>10}" for y in labels))
    if a.segment:
        t.append(f"by {a.segment}:")
        for s, v in res["segments"].items():
            t.append(f"  {s:20} n={v['n']:<5} agreement {v['agreement']:.1%}  kappa {fmt(v['kappa'])}")
    if res["disagreements"]:
        t.append("first disagreements (read these): " +
                 ", ".join(f"{d['id']}(h={d['human']},j={d['judge']})" for d in res["disagreements"][:10]))
    if a.min_kappa is not None:
        t.append(("PASS" if not fail else "FAIL") + f": kappa {fmt(kap)} vs --min-kappa {a.min_kappa}")
    emit(res, a.json, "\n".join(t))
    return 1 if fail else 0


def auroc(labels, scores):
    pos = [s for lab, s in zip(labels, scores) if lab]
    neg = [s for lab, s in zip(labels, scores) if not lab]
    if not pos or not neg:
        return float("nan")
    # Mann-Whitney U with average ranks for ties
    allv = sorted((s, i) for i, s in enumerate(scores))
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(allv):
        k = i
        while k + 1 < len(allv) and allv[k + 1][0] == allv[i][0]:
            k += 1
        for m in range(i, k + 1):
            ranks[allv[m][1]] = (i + k) / 2 + 1
        i = k + 1
    rp = sum(r for r, lab in zip(ranks, labels) if lab)
    u = rp - len(pos) * (len(pos) + 1) / 2
    return u / (len(pos) * len(neg))


def cmd_auroc(a):
    rows = read_csv(a.file)
    need_cols(rows, a.human, a.score)
    pos = norm(a.positive)
    data = [(norm(r[a.human]) == pos, float(r[a.score])) for r in rows if _isnum(r[a.score]) and norm(r[a.human])]
    if not data:
        die("no rows with a numeric score")
    labels, scores = [d[0] for d in data], [d[1] for d in data]
    auc = auroc(labels, scores)
    best = None
    for t in sorted(set(scores)):
        tp = sum(1 for lab, s in data if lab and s >= t)
        fn = sum(1 for lab, s in data if lab and s < t)
        fp = sum(1 for lab, s in data if not lab and s >= t)
        tn = sum(1 for lab, s in data if not lab and s < t)
        tpr = tp / (tp + fn) if tp + fn else 0
        fpr = fp / (fp + tn) if fp + tn else 0
        if best is None or tpr - fpr > best[1]:
            best = (t, tpr - fpr, tpr, fpr)
    res = {"n": len(data), "auroc": auc, "best_threshold": best[0], "youden_j": best[1],
           "tpr_at_best": best[2], "fpr_at_best": best[3]}
    emit(res, a.json, f"rows {len(data)}  AUROC {fmt(auc)}  best threshold score >= {best[0]:g} "
                      f"(TPR {best[2]:.1%}, FPR {best[3]:.1%}, Youden J {best[1]:.3f})")
    return 0


# ---------------------------------------------------------------- position bias


def cmd_swap(a):
    pairs = read_jsonl(a.pairs)
    out = []
    for p in pairs:
        for k in ("id", "a", "b"):
            if k not in p:
                die(f"pair {p.get('id', '?')} lacks '{k}' (need id, a, b and optional question)")
        base = {k: v for k, v in p.items() if k not in ("a", "b", "id")}
        out.append({**base, "case_id": f"{p['id']}#ab", "pair_id": p["id"], "order": "ab",
                    "first": p["a"], "second": p["b"]})
        out.append({**base, "case_id": f"{p['id']}#ba", "pair_id": p["id"], "order": "ba",
                    "first": p["b"], "second": p["a"]})
    with open(a.out, "w", encoding="utf-8") as fh:
        for c in out:
            fh.write(json.dumps(c) + "\n")
    print(f"wrote {len(out)} cases ({len(pairs)} pairs, both orders) to {a.out}. Run each through the judge and "
          "write {\"case_id\": ..., \"winner\": \"first\"|\"second\"|\"tie\"} lines, then `judge.py position`.")
    return 0


def cmd_position(a):
    cases = {c["case_id"]: c for c in read_jsonl(a.cases)}
    res = read_jsonl(a.results)
    by_pair = defaultdict(dict)
    first_wins = decided = 0
    for r in res:
        c = cases.get(r.get("case_id"))
        if not c:
            die(f"result for unknown case_id {r.get('case_id')}")
        w = norm(r.get("winner", ""))
        if w not in ("first", "second", "tie"):
            die(f"case {r['case_id']}: winner must be first, second or tie (got {w!r})")
        if w != "tie":
            decided += 1
            first_wins += w == "first"
        under = "tie" if w == "tie" else (("a" if w == "first" else "b") if c["order"] == "ab"
                                          else ("b" if w == "first" else "a"))
        by_pair[c["pair_id"]][c["order"]] = under
    complete = {p: v for p, v in by_pair.items() if "ab" in v and "ba" in v}
    consistent = [p for p, v in complete.items() if v["ab"] == v["ba"]]
    flips = [p for p, v in complete.items() if v["ab"] != v["ba"]]
    cons = len(consistent) / len(complete) if complete else float("nan")
    fwr = first_wins / decided if decided else float("nan")
    fail = a.min_consistency is not None and (cons != cons or cons < a.min_consistency)
    out = {"pairs_scored_both_ways": len(complete), "consistency": cons, "first_slot_win_rate": fwr,
           "flipped_pairs": flips[:50], "passed": not fail}
    txt = [f"pairs judged both ways {len(complete)}   consistent {fmt(cons)}   first-slot win rate {fmt(fwr)} "
           "(0.5 = no position bias)"]
    if flips:
        txt.append("verdict flipped with order (count these as ties or re-judge): " + ", ".join(map(str, flips[:15])))
    if a.min_consistency is not None:
        txt.append(("PASS" if not fail else "FAIL") + f": consistency vs --min-consistency {a.min_consistency}")
    emit(out, a.json, "\n".join(txt))
    return 1 if fail else 0


# ---------------------------------------------------------------- length bias / repeat


def spearman(x, y):
    def rank(v):
        s = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(s):
            k = i
            while k + 1 < len(s) and v[s[k + 1]] == v[s[i]]:
                k += 1
            for m in range(i, k + 1):
                r[s[m]] = (i + k) / 2 + 1
            i = k + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((p - mx) * (q - my) for p, q in zip(rx, ry))
    den = math.sqrt(sum((p - mx) ** 2 for p in rx) * sum((q - my) ** 2 for q in ry))
    return num / den if den else float("nan")


def cmd_length(a):
    rows = read_csv(a.file)
    need_cols(rows, a.text, a.score, a.human)
    data = [(len(r[a.text].split()), float(r[a.score]), r.get(a.human)) for r in rows if _isnum(r[a.score])]
    if len(data) < 5:
        die("need at least 5 rows with a numeric score")
    rho = spearman([d[0] for d in data], [d[1] for d in data])
    res = {"n": len(data), "spearman_length_vs_judge": rho}
    txt = [f"rows {len(data)}  Spearman(words, judge score) {fmt(rho)}"]
    if a.human:
        hd = [(d[0], float(d[2])) for d in data if d[2] is not None and _isnum(d[2])]
        if len(hd) >= 5:
            rh = spearman([d[0] for d in hd], [d[1] for d in hd])
            res["spearman_length_vs_human"] = rh
            txt.append(f"Spearman(words, human score) {fmt(rh)}  (compare: if the judge's is much higher, "
                       "it rewards length humans don't)")
    if rho == rho and abs(rho) > 0.3:
        txt.append("length and judge score move together; check against human scores before trusting it "
                   "(verbosity bias)")
    emit(res, a.json, "\n".join(txt))
    return 0


def cmd_repeat(a):
    rows = read_csv(a.file)
    need_cols(rows, a.id, a.judge)
    runs = defaultdict(list)
    for r in rows:
        runs[r[a.id]].append(norm(r[a.judge]))
    multi = {k: v for k, v in runs.items() if len(v) >= 2}
    if not multi:
        die("no item has two or more runs")
    stable = [k for k, v in multi.items() if len(set(v)) == 1]
    pairs = agree = 0
    for v in multi.values():
        for i in range(len(v)):
            for k in range(i + 1, len(v)):
                pairs += 1
                agree += v[i] == v[k]
    unstable = {k: dict(Counter(v)) for k, v in multi.items() if len(set(v)) > 1}
    res = {"items": len(multi), "all_runs_agree": len(stable) / len(multi), "pairwise_agreement": agree / pairs,
           "unstable": dict(list(unstable.items())[:50])}
    txt = [f"items {len(multi)}  all runs agree {res['all_runs_agree']:.1%}  pairwise agreement "
           f"{res['pairwise_agreement']:.1%}"]
    if unstable:
        txt.append("unstable items (majority-vote these or tighten the rubric): " +
                   ", ".join(f"{k}{v}" for k, v in list(unstable.items())[:10]))
    emit(res, a.json, "\n".join(txt))
    return 0


# ---------------------------------------------------------------- main


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint")
    s.add_argument("prompt")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("calibrate")
    s.add_argument("file")
    s.add_argument("--human", required=True)
    s.add_argument("--judge", required=True)
    s.add_argument("--positive")
    s.add_argument("--segment")
    s.add_argument("--human2")
    s.add_argument("--id")
    s.add_argument("--ordinal", action="store_true")
    s.add_argument("--min-kappa", type=float)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("auroc")
    s.add_argument("file")
    s.add_argument("--human", required=True)
    s.add_argument("--score", required=True)
    s.add_argument("--positive", default="pass")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("swap")
    s.add_argument("pairs")
    s.add_argument("--out", required=True)
    s = sub.add_parser("position")
    s.add_argument("cases")
    s.add_argument("results")
    s.add_argument("--min-consistency", type=float)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("length")
    s.add_argument("file")
    s.add_argument("--text", required=True)
    s.add_argument("--score", required=True)
    s.add_argument("--human")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("repeat")
    s.add_argument("file")
    s.add_argument("--id", required=True)
    s.add_argument("--judge", required=True)
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    return {"lint": cmd_lint, "calibrate": cmd_calibrate, "auroc": cmd_auroc, "swap": cmd_swap,
            "position": cmd_position, "length": cmd_length, "repeat": cmd_repeat}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
