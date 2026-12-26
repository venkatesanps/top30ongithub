#!/usr/bin/env python3
"""Weekly digest for the weekly-coach: what kept failing, what the person kept changing, what waited.

    python3 tools/digest.py [--days 7] [--json]

Reads reviews/log.md, reviews/numbers.md, approvals/requests.md and decisions.md,
.team/gate-events.jsonl, tests/scorecard.json and memory/changes.md. Writes nothing.

The five numbers, this week against the week before: fix rounds per draft and your edits and
skips come from the logs; bugs found after PASS, usage and minutes saved come from the lines you
add to reviews/numbers.md, and show as "not recorded" when there are none. Standard library only.
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THIN = 10


def parse_date(s):
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip()[:len(datetime.now().strftime(fmt))], fmt)
        except ValueError:
            continue
    return None


def reviews(since):
    out = {"reviews": 0, "pass_first_round": 0, "first_rounds": 0, "fails_by_check": Counter(),
           "repeated_reasons": Counter(), "three_rounds": set()}
    p = ROOT / "reviews/log.md"
    if not p.is_file():
        return out
    seen = set()
    for line in p.read_text().splitlines():
        parts = [x.strip() for x in line.lstrip("-* ").split("|")]
        if len(parts) < 4 or not re.match(r"\d{4}-\d\d-\d\d", parts[0]):
            continue
        d = parse_date(parts[0])
        if not d or d < since:
            continue
        draft, rnd, result = parts[1], parts[2], parts[3].upper()
        n = int(re.sub(r"\D", "", rnd) or 1)
        key = (draft, n)
        if key not in seen:
            seen.add(key)
            out["reviews"] += 1
            if n == 1:
                out["first_rounds"] += 1
        if result == "PASS" and n == 1:
            out["pass_first_round"] += 1
        if result == "FAIL" and len(parts) >= 5:
            out["fails_by_check"][parts[4].upper()] += 1
            if len(parts) >= 6 and parts[5]:
                out["repeated_reasons"][parts[5].lower().rstrip(".")] += 1
        if n >= 3:
            out["three_rounds"].add(draft)
    return out


def approvals(since):
    req_ids = []
    rp = ROOT / "approvals/requests.md"
    if rp.is_file():
        req_ids = re.findall(r"^##\s+(REQ-\d+)\s*$", rp.read_text(), re.M)
    decided, counts, notes = {}, Counter(), []
    dp = ROOT / "approvals/decisions.md"
    if dp.is_file():
        for line in dp.read_text().splitlines():
            m = re.match(r"^[-*]?\s*(REQ-\d+)\s+(APPROVE|EDIT|SKIP)\b\s*(\d{4}-\d\d-\d\d(?: \d\d:\d\d)?)?\s*(.*)$", line.strip())
            if not m:
                continue
            when = parse_date(m.group(3) or "")
            decided[m.group(1)] = when
            if when is None or when >= since:
                counts[m.group(2)] += 1
                if m.group(2) != "APPROVE" and m.group(4):
                    notes.append(f"{m.group(1)} {m.group(2)}: {m.group(4)}")
    waits, first_seen, gate = [], {}, Counter()
    ep = ROOT / ".team/gate-events.jsonl"
    if ep.is_file():
        for line in ep.read_text().splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            t = parse_date(e.get("time", ""))
            if e.get("request") and t:
                first_seen.setdefault(e["request"], t)
            if t and t >= since:
                gate[e.get("event", "?")] += 1
    for r, t0 in first_seen.items():
        t1 = decided.get(r)
        if t1 and t1 >= since and t1 >= t0:
            waits.append(round((t1 - t0).total_seconds() / 3600, 1))
    waiting = [r for r in req_ids if r not in decided]
    return {"requests": len(req_ids), "decisions": dict(counts), "edit_skip_notes": notes, "waiting": waiting,
            "wait_hours": sorted(waits), "gate_events": dict(gate)}


WORSE = {
    "fix rounds per draft": "the plans aren't clear enough: add detail to the planner's job lines",
    "your edits and skips": "add one line to .claude/CLAUDE.md for the correction you made most",
    "bugs after PASS": "give the reviewer the exact test that would have caught it",
    "usage per task": "move one agent's effort down a level, or use fewer agents for this kind of task",
    "minutes saved per task": "this kind of task may not need the team: do it in one session",
}
HIGHER_IS_BETTER = {"minutes saved per task"}


def five_numbers(since, until):
    """The five numbers for [since, until). None where nothing was recorded."""
    rounds, edits = {}, 0
    p = ROOT / "reviews/log.md"
    if p.is_file():
        for line in p.read_text().splitlines():
            parts = [x.strip() for x in line.lstrip("-* ").split("|")]
            d = parse_date(parts[0]) if len(parts) >= 4 else None
            if d and since <= d < until:
                rounds[parts[1]] = max(rounds.get(parts[1], 0), int(re.sub(r"\D", "", parts[2]) or 1))
    dp = ROOT / "approvals/decisions.md"
    if dp.is_file():
        for line in dp.read_text().splitlines():
            m = re.match(r"^[-*]?\s*REQ-\d+\s+(EDIT|SKIP)\b\s*(\d{4}-\d\d-\d\d)", line.strip())
            if m and since <= (parse_date(m.group(2)) or since - timedelta(1)) < until:
                edits += 1
    bugs, usage, saved, tasks = [], [], [], 0
    np_ = ROOT / "reviews/numbers.md"
    if np_.is_file():
        for line in np_.read_text().splitlines():
            parts = [x.strip() for x in line.lstrip("-* ").split("|")]
            d = parse_date(parts[0]) if len(parts) >= 3 and re.match(r"\d{4}-\d\d-\d\d", parts[0]) else None
            if not d or not (since <= d < until):
                continue
            tasks += 1
            for part in parts[2:]:
                key, _, val = part.partition(":")
                num = re.search(r"-?\d+(\.\d+)?", val)
                if not num:
                    continue
                key = key.strip().lower()
                if key.startswith("bugs"):
                    bugs.append(float(num.group(0)))
                elif key.startswith("usage"):
                    usage.append(float(num.group(0)))
                elif key.startswith("minutes"):
                    saved.append(float(num.group(0)))
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    return {"fix rounds per draft": avg([r - 1 for r in rounds.values()]) if rounds else None,
            "your edits and skips": edits if (rounds or edits) else None,
            "bugs after PASS": sum(bugs) if bugs else None,
            "usage per task": avg(usage), "minutes saved per task": avg(saved), "tasks logged": tasks}


def scorecard():
    p = ROOT / "tests/scorecard.json"
    try:
        c = json.loads(p.read_text())
        return {"status": c.get("status"), "verdict": c.get("verdict"),
                "agents": {a: v["pct"] for a, v in c.get("agents", {}).items()}}
    except (OSError, json.JSONDecodeError, KeyError, AttributeError):
        return None


def changes():
    p = ROOT / "memory/changes.md"
    if not p.is_file():
        return []
    return [l for l in p.read_text().splitlines() if re.match(r"^- \d{4}-\d\d-\d\d", l)][-5:]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    since = datetime.now() - timedelta(days=a.days)
    rv, ap_, sc, ch = reviews(since), approvals(since), scorecard(), changes()
    now = datetime.now()
    nums, prev = five_numbers(since, now + timedelta(seconds=1)), five_numbers(since - timedelta(days=a.days), since)
    thin = rv["reviews"] < THIN
    if a.json:
        print(json.dumps({"days": a.days, "thin_week": thin,
                          "reviews": {**rv, "fails_by_check": dict(rv["fails_by_check"]),
                                      "repeated_reasons": dict(rv["repeated_reasons"].most_common(5)),
                                      "three_rounds": sorted(rv["three_rounds"])},
                          "approvals": ap_, "scorecard": sc, "recent_changes": ch,
                          "numbers": nums, "numbers_previous": prev}, indent=2))
        return 0
    first = f"{round(100 * rv['pass_first_round'] / rv['first_rounds'])}%" if rv["first_rounds"] else "-"
    print(f"# Weekly digest, last {a.days} days\n")
    if thin:
        print(f"Thin week: {rv['reviews']} reviews (fewer than {THIN}). Propose nothing unless one problem is obvious.\n")
    print(f"## Reviews\n{rv['reviews']} reviews; passed on the first round: {first}.")
    if rv["fails_by_check"]:
        print("Failures by check: " + ", ".join(f"{k} {v}" for k, v in rv["fails_by_check"].most_common()))
    rep = [(r, n) for r, n in rv["repeated_reasons"].most_common(5) if n > 1]
    if rep:
        print("Repeated reasons: " + "; ".join(f"{r} (x{n})" for r, n in rep))
    if rv["three_rounds"]:
        print("Went to the person after three rounds: " + ", ".join(sorted(rv["three_rounds"])))
    print(f"\n## Approvals\n{ap_['requests']} requests in total; this period: "
          + (", ".join(f"{k} {v}" for k, v in ap_["decisions"].items()) or "no decisions") + ".")
    if ap_["edit_skip_notes"]:
        print("Your edits and skips:\n" + "\n".join(f"- {n}" for n in ap_["edit_skip_notes"]))
    if ap_["waiting"]:
        print("Still waiting for you: " + ", ".join(ap_["waiting"]))
    if ap_["wait_hours"]:
        w = ap_["wait_hours"]
        print(f"Wait from request to your reply: median {w[len(w) // 2]} h, longest {w[-1]} h.")
    if ap_["gate_events"]:
        print("Gate: " + ", ".join(f"{k} {v}" for k, v in sorted(ap_["gate_events"].items())))
    print(f"\n## Five numbers (this period vs the one before; {nums['tasks logged']} tasks in reviews/numbers.md)")
    for k in WORSE:
        cur, old = nums[k], prev[k]
        shown = "not recorded" if cur is None else cur
        trend = ""
        if cur is not None and old is not None and cur != old:
            worse = cur < old if k in HIGHER_IS_BETTER else cur > old
            trend = f" (was {old}; {'worse: ' + WORSE[k] if worse else 'better'})"
        elif old is not None:
            trend = f" (was {old})"
        print(f"- {k}: {shown}{trend}")
    print("\n## Dry run")
    print(f"{sc['status']}: {sc['verdict']} ({', '.join(f'{k} {v}%' for k, v in sc['agents'].items())})" if sc
          else "No tests/scorecard.json yet: run the dry run before changing anything.")
    if ch:
        print("\n## Recent changes\n" + "\n".join(ch))
    print("\nPropose at most three fixes: FIX | EVIDENCE | WHAT CHANGES | RISK, and one line that can be deleted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
