#!/usr/bin/env python3
"""Data leakage and distribution drift checks for tabular ML data in CSV files.
Standard library only; reads files, trains nothing, sends nothing.

    leak.py split train.csv test.csv --target y [--id col] [--time col] [--group col] [--sample 200000] [--json]
    leak.py drift reference.csv current.csv [--cols a,b] [--bins 10] [--fail-psi 0.25] [--json]

split: duplicates, id, group and time overlap between the splits; single features that predict the
target almost perfectly; post-outcome column names; missingness tied to the target; id-like
features; target shift between splits.
drift: Population Stability Index per column (numeric by reference deciles, categorical by share),
new categories and null-rate change.

Exit: 0 ok, 1 errors found (split) or a column above --fail-psi (drift), 2 bad input.
"""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict

POST_OUTCOME = re.compile(r"(outcome|result|status|resolved|resolution|closed|approved_at|declined_at|refund(ed)?_|"
                          r"chargeback|charged_off|default(ed)?_|churn(ed)?_?date|cancel(l)?ed_at|final_|_after\b|"
                          r"post_|settled|paid_at|label|target|ground_?truth|is_fraud|fraud_flag)", re.I)


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def read(path, sample=None):
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            r = csv.DictReader(fh)
            rows = []
            for i, row in enumerate(r):
                if sample and i >= sample:
                    break
                rows.append(row)
            cols = r.fieldnames or []
    except FileNotFoundError:
        die(f"{path} not found")
    if not rows:
        die(f"{path} has no data rows")
    return cols, rows


def isnum(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def blank(v):
    return v is None or str(v).strip() == "" or str(v).strip().lower() in ("na", "nan", "null", "none")


def numeric_col(rows, c):
    vals = [r[c] for r in rows if not blank(r.get(c))]
    return bool(vals) and sum(isnum(v) for v in vals) / len(vals) >= 0.95


def emit(obj, as_json, lines):
    print(json.dumps(obj, indent=2) if as_json else "\n".join(lines))


# ---------------------------------------------------------------- split


def single_feature_power(rows, c, target, tnum):
    """How well column c alone predicts the target on these rows.
    categorical target: accuracy of predicting the majority target per value (numeric c binned in 20 quantiles)
    numeric target: |Spearman| between c and target."""
    pairs = [(r[c], r[target]) for r in rows if not blank(r.get(c)) and not blank(r.get(target))]
    if len(pairs) < 20:
        return None
    if tnum:
        xs = [(float(a), float(b)) for a, b in pairs if isnum(a) and isnum(b)]
        if len(xs) < 20:
            return None
        return abs(spearman([x for x, _ in xs], [y for _, y in xs]))
    if numeric_col(rows, c):
        vals = sorted(float(a) for a, _ in pairs if isnum(a))
        cuts = [vals[int(len(vals) * q / 20)] for q in range(1, 20)]
        key = lambda a: sum(float(a) > x for x in cuts) if isnum(a) else "na"  # noqa: E731
    else:
        key = lambda a: a  # noqa: E731
    by = defaultdict(Counter)
    for a, b in pairs:
        by[key(a)][b] += 1
    if len(by) > 0.5 * len(pairs):  # nearly unique values: purity is meaningless
        return None
    correct = sum(c_.most_common(1)[0][1] for c_ in by.values())
    return correct / len(pairs)


def spearman(x, y):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            k = i
            while k + 1 < len(order) and v[order[k + 1]] == v[order[i]]:
                k += 1
            for m in range(i, k + 1):
                r[order[m]] = (i + k) / 2
            i = k + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def cmd_split(a):
    tc, tr = read(a.train, a.sample)
    sc, te = read(a.test, a.sample)
    for c in [a.target, a.id, a.time, a.group]:
        if c and (c not in tc or c not in sc):
            die(f"column '{c}' missing from one of the files (train has: {', '.join(tc[:15])})")
    f = []

    def add(rule, sev, msg):
        f.append({"rule": rule, "severity": sev, "message": msg})

    feats = [c for c in tc if c in sc and c not in (a.target, a.id)]
    key = lambda r: tuple(r.get(c, "") for c in feats)  # noqa: E731
    trkeys = Counter(key(r) for r in tr)
    dup = sum(1 for r in te if key(r) in trkeys)
    if dup:
        add("L01", "error", f"{dup} test rows ({dup / len(te):.1%}) have an identical feature row in train. "
            "De-duplicate before splitting (and oversample only after).")
    within = sum(c - 1 for c in trkeys.values() if c > 1)
    if within / len(tr) > 0.05:
        add("L01b", "info", f"{within} duplicate feature rows inside train ({within / len(tr):.0%}).")
    if a.id:
        ov = {r[a.id] for r in tr} & {r[a.id] for r in te}
        if ov:
            add("L02", "error", f"{len(ov)} ids appear in both splits (e.g. {', '.join(sorted(ov)[:5])}).")
    if a.group:
        ov = {r[a.group] for r in tr} & {r[a.group] for r in te}
        if ov:
            add("L03", "error", f"{len(ov)} {a.group} values appear in both splits (e.g. {', '.join(sorted(ov)[:5])}). "
                "Rows of one group share outcomes; split by group so a whole group is in one split.")
    if a.time:
        def t(v):
            return str(v).strip()
        tr_max = max(t(r[a.time]) for r in tr if not blank(r[a.time]))
        te_min = min(t(r[a.time]) for r in te if not blank(r[a.time]))
        if te_min < tr_max:
            share = sum(1 for r in te if not blank(r[a.time]) and t(r[a.time]) < tr_max) / len(te)
            add("L04", "warning", f"{share:.0%} of test rows are earlier than the latest train row ({te_min} < "
                f"{tr_max}). For time-correlated data, train on the past and test on the later period.")
    tvals = [r[a.target] for r in tr if not blank(r[a.target])]
    tnum = numeric_col(tr, a.target) and len(set(tvals)) > 20
    base = None
    if not tnum:
        cnt = Counter(tvals)
        base = cnt.most_common(1)[0][1] / len(tvals)
    for c in feats:
        if c in (a.time, a.group):
            continue
        nonblank = [r[c] for r in tr if not blank(r.get(c))]
        uniq = len(set(nonblank))
        if nonblank and uniq / len(nonblank) > 0.95 and not numeric_col(tr, c):
            add("L08", "warning", f"'{c}' is unique per row ({uniq} values): an id used as a feature memorizes "
                "rows. Drop it or derive something general from it.")
            continue
        p = single_feature_power(tr, c, a.target, tnum)
        if p is None:
            continue
        if tnum and p > 0.95:
            add("L05", "error", f"'{c}' alone has Spearman {p:.2f} with the target. Find out how it is produced; "
                "a feature this strong is usually computed from the outcome.")
        elif not tnum and p > 0.98 and p - base > 0.1:
            add("L05", "error", f"'{c}' alone predicts the target with {p:.1%} accuracy (majority class is "
                f"{base:.1%}). Check it isn't recorded after or from the outcome.")
        elif not tnum and p > 0.9 and p - base > 0.25:
            add("L05b", "warning", f"'{c}' alone predicts the target with {p:.1%} accuracy (majority {base:.1%}). "
                "Strong on its own; confirm it exists at prediction time.")
        if POST_OUTCOME.search(c):
            add("L06", "info", f"'{c}' sounds like it is filled in after the outcome. Confirm it is known at "
                "prediction time.")
        if not tnum:
            miss = [r for r in tr if blank(r.get(c))]
            if 20 <= len(miss) <= len(tr) - 20:
                top = Counter(tvals).most_common(1)[0][0]
                rate_m = sum(r[a.target] == top for r in miss) / len(miss)
                rest = [r for r in tr if not blank(r.get(c))]
                rate_p = sum(r[a.target] == top for r in rest) / len(rest)
                if abs(rate_m - rate_p) > 0.3:
                    add("L07", "warning", f"when '{c}' is blank the target is '{top}' {rate_m:.0%} of the time vs "
                        f"{rate_p:.0%} when filled. Missingness that tracks the label often means the field is "
                        "filled in by the process that produces the outcome.")
    if not tnum:
        te_t = [r[a.target] for r in te if not blank(r[a.target])]
        if te_t:
            p_ = psi_cat(tvals, te_t)
            if p_ > 0.1:
                add("L09", "info", f"target distribution differs between splits (PSI {p_:.2f}): "
                    f"train {dict(Counter(tvals).most_common(4))} vs test {dict(Counter(te_t).most_common(4))}.")
    order = {"error": 0, "warning": 1, "info": 2}
    f.sort(key=lambda x: order[x["severity"]])
    errs = sum(1 for x in f if x["severity"] == "error")
    lines = [f"train {len(tr)} rows, test {len(te)} rows, {len(feats)} shared feature columns, target '{a.target}' "
             f"({'numeric' if tnum else 'categorical'})"]
    lines += [f"{x['rule']:4} {x['severity']:7} {x['message']}" for x in f] or ["no findings"]
    lines.append("Not checkable from data: scaling or imputing with statistics from all rows before splitting, "
                 "and tuning on the test set. Check the pipeline code for both.")
    emit({"train_rows": len(tr), "test_rows": len(te), "findings": f, "errors": errs}, a.json, lines)
    return 1 if errs else 0


# ---------------------------------------------------------------- drift


def psi(ref_share, cur_share):
    tot = 0.0
    for k in set(ref_share) | set(cur_share):
        r = max(ref_share.get(k, 0), 1e-4)
        c = max(cur_share.get(k, 0), 1e-4)
        tot += (c - r) * math.log(c / r)
    return tot


def shares(vals):
    n = len(vals) or 1
    return {k: v / n for k, v in Counter(vals).items()}


def psi_cat(ref, cur):
    return psi(shares(ref), shares(cur))


def band(p):
    return "stable" if p < 0.1 else "moderate shift" if p < 0.25 else "MAJOR shift"


def cmd_drift(a):
    rc, rr = read(a.reference)
    cc, cr = read(a.current)
    cols = [c.strip() for c in a.cols.split(",")] if a.cols else [c for c in rc if c in cc]
    missing = [c for c in cols if c not in rc or c not in cc]
    if missing:
        die(f"columns not in both files: {', '.join(missing)}")
    out = []
    for c in cols:
        rv = [r[c] for r in rr if not blank(r.get(c))]
        cv = [r[c] for r in cr if not blank(r.get(c))]
        null_r = 1 - len(rv) / len(rr)
        null_c = 1 - len(cv) / len(cr)
        if not rv or not cv:
            out.append({"column": c, "psi": None, "kind": "empty", "null_ref": null_r, "null_cur": null_c})
            continue
        if numeric_col(rr, c) and len(set(rv)) > a.bins:
            xs = sorted(float(v) for v in rv if isnum(v))
            cuts = sorted(set(xs[int(len(xs) * q / a.bins)] for q in range(1, a.bins)))

            def b(v):
                return sum(float(v) > x for x in cuts) if isnum(v) else "non-numeric"
            p = psi(shares([b(v) for v in rv]), shares([b(v) for v in cv]))
            ys = [float(v) for v in cv if isnum(v)]
            extra = {"ref_median": xs[len(xs) // 2], "cur_median": sorted(ys)[len(ys) // 2] if ys else None}
            kind = "numeric"
        else:
            p = psi_cat(rv, cv)
            new = sorted(set(cv) - set(rv))
            extra = {"new_categories": new[:10], "new_share": sum(1 for v in cv if v in set(new)) / len(cv)}
            kind = "categorical"
        out.append({"column": c, "psi": round(p, 4), "band": band(p), "kind": kind, "null_ref": round(null_r, 4),
                    "null_cur": round(null_c, 4), **extra})
    out.sort(key=lambda x: -(x["psi"] or 0))
    fail = [o["column"] for o in out if o["psi"] is not None and o["psi"] >= a.fail_psi]
    lines = [f"reference {len(rr)} rows, current {len(cr)} rows, {len(cols)} columns   "
             "(PSI < 0.1 stable, 0.1-0.25 moderate, > 0.25 major)"]
    for o in out:
        if o["psi"] is None:
            lines.append(f"  {o['column']:28} empty in one file")
            continue
        s = f"  {o['column']:28} PSI {o['psi']:.3f}  {o['band']:15}"
        if abs(o["null_cur"] - o["null_ref"]) > 0.05:
            s += f" nulls {o['null_ref']:.0%} -> {o['null_cur']:.0%}"
        if o["kind"] == "numeric":
            s += f" median {o['ref_median']:g} -> {o['cur_median']:g}" if o["cur_median"] is not None else ""
        elif o.get("new_categories"):
            s += f" new: {', '.join(o['new_categories'][:4])} ({o['new_share']:.0%} of rows)"
        lines.append(s)
    if fail:
        lines.append(f"FAIL: PSI >= {a.fail_psi} in {', '.join(fail)}. Check the pipeline first (units, joins, "
                     "defaults); if the change is real, re-train on recent data or re-weight.")
    emit({"columns": out, "failed": fail}, a.json, lines)
    return 1 if fail else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("train")
    s.add_argument("test")
    s.add_argument("--target", required=True)
    s.add_argument("--id")
    s.add_argument("--time")
    s.add_argument("--group")
    s.add_argument("--sample", type=int, default=200000)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("drift")
    s.add_argument("reference")
    s.add_argument("current")
    s.add_argument("--cols")
    s.add_argument("--bins", type=int, default=10)
    s.add_argument("--fail-psi", type=float, default=0.25)
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    return {"split": cmd_split, "drift": cmd_drift}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
