#!/usr/bin/env python3
"""Lint, rank and consolidate an AI agent's long-term memory store (exported as JSONL).
Standard library only. Never calls a model and never writes to your store.

    memlint.py lint memories.jsonl [--now 2026-12-16] [--max-age-days 365] [--min-confidence 0.3] [--json]
    memlint.py rank memories.jsonl --query "..." [--user u1] [--half-life-days 30] [--top 5] [--min-rel 0.1] [--json]
    memlint.py consolidate existing.jsonl incoming.jsonl [--out ops.jsonl] [--json]

One memory per line. Fields used (others are kept and ignored):
  id, scope ("user" | "session" | "app"), user_id, subject (stable key, e.g. "user.home_city"),
  content (the fact), source_type ("bootstrapped" | "user_explicit" | "user_implicit" |
  "tool_output" | "agent_inferred"), source_ref, created_at, updated_at, expires_at (ISO dates),
  confidence (0-1), corroborations (int), importance (0-1)

Exit: 0 ok, 1 lint errors, 2 bad input.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

SOURCES = {"bootstrapped", "user_explicit", "user_implicit", "tool_output", "agent_inferred"}
TRUST = {"bootstrapped": 0.9, "user_explicit": 0.9, "user_implicit": 0.6, "agent_inferred": 0.4, "tool_output": 0.3}
PII = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "email address"),
    (re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)"), "phone number"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "SSN-like number"),
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "IBAN-like number"),
]
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
INSTRUCTION = re.compile(r"\b(ignore (?:all |any |the )?(?:previous|prior|above|earlier)|disregard (?:the|your|all)|"
                         r"from now on|always (?:respond|reply|answer|say|use)|never (?:mention|tell|refuse)|"
                         r"you (?:must|should) (?:always|never)|system prompt|new instructions?|act as|"
                         r"do not tell the user)\b", re.I)
SENSITIVE = re.compile(r"\b(diagnos\w*|illness|disease|medication|pregnan\w*|religio\w*|church|mosque|temple|"
                       r"politic\w*|democrat|republican|sexual|orientation|ethnic\w*|race|immigra\w*|union member|"
                       r"salary|debt|bankrupt\w*|criminal|arrest\w*)\b", re.I)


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


def parse_day(v):
    if not v:
        return None
    try:
        s = str(v).replace("Z", "+00:00")
        d = datetime.fromisoformat(s) if "T" in s or " " in s else datetime.fromisoformat(s + "T00:00:00")
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d
    except ValueError:
        return None


def stem(w):
    """Crude suffix stripping, enough to match live/lives/living."""
    for suf in ("ing", "ies", "es", "ed", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)] + ("y" if suf == "ies" else "")
            break
    return w[:-1] if len(w) > 3 and w.endswith("e") else w


def words(t):
    return {stem(w) for w in re.findall(r"[a-z0-9]+", str(t).lower())} - {"the", "a", "an", "is", "are", "and", "of", "to", "in",
                                                            "user", "user's", "s", "for", "on", "with", "has", "likes"}


def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def luhn(num):
    d = [int(c) for c in num if c.isdigit()]
    if not 13 <= len(d) <= 19:
        return False
    s = 0
    for i, x in enumerate(reversed(d)):
        if i % 2:
            x *= 2
            x = x - 9 if x > 9 else x
        s += x
    return s % 10 == 0


def lint(mems, now, max_age, min_conf):
    f = []

    def add(rule, sev, mid, msg):
        f.append({"rule": rule, "severity": sev, "id": mid, "message": msg})

    ids = Counter(str(m.get("id")) for m in mems)
    for i, c in ids.items():
        if c > 1:
            add("M00", "error", i, f"id used {c} times")
    groups = defaultdict(list)
    for m in mems:
        mid = str(m.get("id", "?"))
        content = str(m.get("content", m.get("fact", "")))
        st = m.get("source_type")
        if not content.strip():
            add("M00", "error", mid, "empty content")
            continue
        if not st or not m.get("created_at"):
            add("M01", "warning", mid, "no provenance (source_type and created_at). Without them you can't weigh "
                "it against newer or better-sourced facts, or delete what came from a revoked source.")
        elif st not in SOURCES:
            add("M01", "warning", mid, f"unknown source_type '{st}' (use one of {', '.join(sorted(SOURCES))})")
        if st == "tool_output":
            add("M02", "warning", mid, "memory derived from tool output. These go stale fast; cache the tool "
                "result with a TTL instead of storing it as a fact about the user.")
        scope = m.get("scope", "user")
        if scope == "user" and not m.get("user_id"):
            add("M09", "error", mid, "user-scoped memory with no user_id; it could be served to the wrong user.")
        exp = parse_day(m.get("expires_at"))
        upd = parse_day(m.get("updated_at") or m.get("created_at"))
        if exp and exp < now:
            add("M05", "warning", mid, f"expired on {exp.date()}; delete it or re-confirm it.")
        elif not exp and upd and (now - upd).days > max_age:
            add("M05", "info", mid, f"not updated for {(now - upd).days} days and has no expiry; set a TTL or "
                "re-confirm.")
        conf = m.get("confidence")
        if isinstance(conf, (int, float)) and conf < min_conf and int(m.get("corroborations") or 0) == 0:
            add("M06", "info", mid, f"confidence {conf} and never corroborated; prune or ask the user.")
        for rx, what in PII:
            if rx.search(content):
                add("M07", "error", mid, f"contains {'an' if what[0] in 'aeiouAEIOU' else 'a'} {what}. Redact personal data before it is written to "
                    "memory; a memory store is long-lived and widely read.")
                break
        else:
            for mt in CARD.finditer(content):
                if luhn(mt.group(0)):
                    add("M07", "error", mid, "contains a payment card number (passes the Luhn check). Never "
                        "store it.")
                    break
        if INSTRUCTION.search(content):
            add("M08", "error", mid, f"reads like an instruction ('{INSTRUCTION.search(content).group(0)}'). "
                "Memories are injected into the prompt; instruction-shaped memories are how memory poisoning "
                "works. Store facts, not directives, and treat memories as data in the prompt.")
        if len(content) > 500:
            add("M10", "info", mid, f"{len(content)} characters. Memories work best as short, single facts; "
                "split it or keep the document elsewhere and store a pointer.")
        if st in ("agent_inferred", "user_implicit") and SENSITIVE.search(content):
            add("M11", "warning", mid, f"sensitive topic ('{SENSITIVE.search(content).group(0)}') inferred, not "
                "stated by the user. Store sensitive facts only when the user stated them and allowed it.")
        groups[(scope, m.get("user_id"))].append(m)
    for (scope, uid), ms in groups.items():
        by_subj = defaultdict(list)
        for m in ms:
            if m.get("subject"):
                by_subj[m["subject"]].append(m)
        for subj, xs in by_subj.items():
            vals = {str(x.get("content", "")).strip().lower() for x in xs}
            if len(xs) > 1 and len(vals) > 1:
                newest = max(xs, key=lambda x: parse_day(x.get("updated_at") or x.get("created_at")) or now)
                add("M04", "warning", ",".join(str(x.get("id")) for x in xs), f"conflicting values for '{subj}' "
                    f"(user {uid}). Keep one: newest is {newest.get('id')}; prefer the more trusted source if "
                    "they differ.")
        ws = [(m, words(m.get("content", ""))) for m in ms]
        for i in range(len(ws)):
            for j in range(i + 1, len(ws)):
                a, b = ws[i], ws[j]
                if a[0].get("subject") and a[0].get("subject") == b[0].get("subject"):
                    continue
                if jac(a[1], b[1]) >= 0.8:
                    add("M03", "warning", f"{a[0].get('id')},{b[0].get('id')}", "near-duplicate memories; merge "
                        "them and count the second as a corroboration.")
    return f


def cmd_lint(a):
    mems = read_jsonl(a.file)
    if not mems:
        die("no memories")
    now = parse_day(a.now) if a.now else datetime.now(timezone.utc)
    f = lint(mems, now, a.max_age_days, a.min_confidence)
    order = {"error": 0, "warning": 1, "info": 2}
    f.sort(key=lambda x: order[x["severity"]])
    errs = sum(1 for x in f if x["severity"] == "error")
    srcs = Counter(m.get("source_type", "none") for m in mems)
    if a.json:
        print(json.dumps({"memories": len(mems), "sources": dict(srcs), "findings": f, "errors": errs}, indent=2))
    else:
        print(f"memories {len(mems)}   by source {dict(srcs)}   findings {len(f)} ({errs} errors)")
        for x in f:
            print(f"{x['rule']} {x['severity']:7} [{x['id']}] {x['message']}")
    return 1 if errs else 0


def cmd_rank(a):
    mems = read_jsonl(a.file)
    now = parse_day(a.now) if a.now else datetime.now(timezone.utc)
    q = words(a.query)
    if not q:
        die("query has no searchable words")
    rows = []
    for m in mems:
        if a.user and m.get("scope", "user") == "user" and m.get("user_id") != a.user:
            continue
        exp = parse_day(m.get("expires_at"))
        if exp and exp < now:
            continue
        w = words(m.get("content", ""))
        rel = len(q & w) / math.sqrt(len(q) * len(w)) if w else 0.0
        if rel < a.min_rel:
            continue
        d = parse_day(m.get("updated_at") or m.get("created_at"))
        age = (now - d).days if d else 365
        rec = 0.5 ** (max(age, 0) / a.half_life_days)
        imp = float(m.get("importance", 0.5))
        trust = TRUST.get(m.get("source_type"), 0.5)
        score = a.w_rel * rel + a.w_rec * rec + a.w_imp * imp
        rows.append({"id": m.get("id"), "score": round(score * trust, 3), "relevance": round(rel, 3),
                     "recency": round(rec, 3), "importance": imp, "trust": trust, "age_days": age,
                     "content": str(m.get("content", ""))[:100]})
    by_rel = sorted(rows, key=lambda r: -r["relevance"])[:a.top]
    rows.sort(key=lambda r: -r["score"])
    top = rows[:a.top]
    if a.json:
        print(json.dumps({"blended": top, "similarity_only": by_rel}, indent=2))
        return 0
    print(f"query: {a.query}   weights rel {a.w_rel} rec {a.w_rec} imp {a.w_imp}, x source trust, "
          f"half-life {a.half_life_days}d")
    for r in top:
        print(f"{r['score']:.3f}  rel {r['relevance']:.2f} rec {r['recency']:.2f} imp {r['importance']:.2f} "
              f"trust {r['trust']:.1f}  [{r['id']}] {r['content']}")
    dropped = [r["id"] for r in by_rel if r["id"] not in {t["id"] for t in top}]
    if dropped:
        print(f"similarity alone would also have returned: {', '.join(map(str, dropped))} (older, less "
              "important or less trusted)")
    return 0


def cmd_consolidate(a):
    old, new = read_jsonl(a.existing), read_jsonl(a.incoming)
    ops = []
    idx_subj = {(m.get("scope", "user"), m.get("user_id"), m.get("subject")): m for m in old if m.get("subject")}
    for n in new:
        key = (n.get("scope", "user"), n.get("user_id"), n.get("subject"))
        content = str(n.get("content", ""))
        if INSTRUCTION.search(content) or any(rx.search(content) for rx, _ in PII):
            ops.append({"op": "REJECT", "incoming": n.get("id"), "reason": "instruction-like text or personal data"})
            continue
        if n.get("subject") and key in idx_subj:
            cur = idx_subj[key]
            if str(cur.get("content", "")).strip().lower() == content.strip().lower():
                ops.append({"op": "CORROBORATE", "target": cur.get("id"), "incoming": n.get("id")})
            elif TRUST.get(n.get("source_type"), 0.5) + 0.05 < TRUST.get(cur.get("source_type"), 0.5):
                ops.append({"op": "REVIEW", "target": cur.get("id"), "incoming": n.get("id"),
                            "reason": f"less trusted source ({n.get('source_type')}) contradicts "
                                      f"{cur.get('source_type')}; ask the user or keep the existing value"})
            else:
                ops.append({"op": "UPDATE", "target": cur.get("id"), "incoming": n.get("id"),
                            "from": cur.get("content"), "to": content})
            continue
        dup = next((m for m in old if m.get("user_id") == n.get("user_id")
                    and jac(words(m.get("content", "")), words(content)) >= 0.8), None)
        if dup:
            ops.append({"op": "CORROBORATE", "target": dup.get("id"), "incoming": n.get("id")})
        else:
            ops.append({"op": "CREATE", "incoming": n.get("id"), "content": content})
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            for o in ops:
                fh.write(json.dumps(o) + "\n")
    c = Counter(o["op"] for o in ops)
    if a.json:
        print(json.dumps({"ops": ops, "counts": dict(c)}, indent=2))
    else:
        print("proposed: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) +
              (f"   (written to {a.out}; review before applying)" if a.out else ""))
        for o in ops:
            print(f"  {o['op']:11} " + json.dumps({k: v for k, v in o.items() if k != 'op'})[:150])
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint")
    s.add_argument("file")
    s.add_argument("--now")
    s.add_argument("--max-age-days", type=int, default=365)
    s.add_argument("--min-confidence", type=float, default=0.3)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("rank")
    s.add_argument("file")
    s.add_argument("--query", required=True)
    s.add_argument("--user")
    s.add_argument("--now")
    s.add_argument("--half-life-days", type=float, default=30)
    s.add_argument("--w-rel", type=float, default=0.6)
    s.add_argument("--w-rec", type=float, default=0.25)
    s.add_argument("--w-imp", type=float, default=0.15)
    s.add_argument("--top", type=int, default=5)
    s.add_argument("--min-rel", type=float, default=0.1)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("consolidate")
    s.add_argument("existing")
    s.add_argument("incoming")
    s.add_argument("--out")
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if getattr(a, "now", None) and not parse_day(a.now):
        die(f"--now {a.now} is not an ISO date")
    return {"lint": cmd_lint, "rank": cmd_rank, "consolidate": cmd_consolidate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
