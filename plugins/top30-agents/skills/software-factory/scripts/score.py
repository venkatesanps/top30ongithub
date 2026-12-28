#!/usr/bin/env python3
"""score.py - score the factory by what a merged change really costs, thrown-away tries included.

    python3 score.py template > log.csv     # header plus one example row
    python3 score.py log.csv --rate 60      # rate = what an hour of a person's time costs

log.csv has one row per attempt, kept or not:
    date,job,outcome,ai_cost,human_minutes
outcome is merged, thrown (closed without merging) or reverted (merged, then undone).

Cost per merged change = (all AI cost + all human time x rate) / changes merged and kept.
Every attempt counts in the cost; only kept changes count as output. Standard library only.
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date

FIELDS = ["date", "job", "outcome", "ai_cost", "human_minutes"]
OUTCOMES = {"merged", "thrown", "reverted"}
TOO_FEW = 20


def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"log.csv is missing column(s): {', '.join(missing)}")
        for i, r in enumerate(reader, start=2):
            outcome = (r["outcome"] or "").strip().lower()
            if outcome not in OUTCOMES:
                raise ValueError(f"row {i}: outcome must be merged, thrown or reverted, not {r['outcome']!r}")
            try:
                ai, mins = float(r["ai_cost"] or 0), float(r["human_minutes"] or 0)
                day = date.fromisoformat(r["date"].strip())
            except ValueError as e:
                raise ValueError(f"row {i}: {e}") from None
            if ai < 0 or mins < 0:
                raise ValueError(f"row {i}: cost and minutes can't be negative")
            rows.append({"date": day, "job": r["job"], "outcome": outcome, "ai": ai, "mins": mins})
    return rows


def score(rows, rate):
    n = len(rows)
    kept = sum(r["outcome"] == "merged" for r in rows)
    reverted = sum(r["outcome"] == "reverted" for r in rows)
    thrown = sum(r["outcome"] == "thrown" for r in rows)
    ai = sum(r["ai"] for r in rows)
    human = sum(r["mins"] for r in rows) / 60 * rate
    wasted_ai = sum(r["ai"] for r in rows if r["outcome"] != "merged")
    return {
        "attempts": n, "kept": kept, "thrown": thrown, "reverted": reverted,
        "ai_cost": round(ai, 2), "human_cost": round(human, 2),
        "cost_per_kept": round((ai + human) / kept, 2) if kept else None,
        "ai_per_kept": round(ai / kept, 2) if kept else None,
        "kept_rate": round(kept / n, 3) if n else None,
        "revert_rate": round(reverted / (kept + reverted), 3) if kept + reverted else None,
        "wasted_ai_share": round(wasted_ai / ai, 3) if ai else None,
    }


def money(x):
    return "n/a" if x is None else f"${x:,.2f}"


def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cost per merged change from log.csv.")
    ap.add_argument("log", help="log.csv, or 'template' to print a header and example row")
    ap.add_argument("--rate", type=float, default=0.0, help="cost of one hour of a person's time")
    ap.add_argument("--by-week", action="store_true", help="also show each ISO week")
    a = ap.parse_args(argv)
    if a.log == "template":
        print(",".join(FIELDS))
        print("2027-01-04,fix-cart-total,merged,1.80,12")
        return 0
    try:
        rows = load(a.log)
    except (OSError, ValueError) as e:
        print(f"can't score: {e}", file=sys.stderr)
        return 2
    s = score(rows, a.rate)
    print(f"attempts {s['attempts']}: {s['kept']} merged and kept, {s['thrown']} thrown away, "
          f"{s['reverted']} reverted")
    print(f"AI cost {money(s['ai_cost'])}, people's time {money(s['human_cost'])} at {money(a.rate)}/hour")
    print(f"cost per merged change: {money(s['cost_per_kept'])} (AI alone {money(s['ai_per_kept'])})")
    print(f"kept {pct(s['kept_rate'])} of attempts; reverted {pct(s['revert_rate'])} of merges; "
          f"{pct(s['wasted_ai_share'])} of AI spend went to work that wasn't kept")
    if not a.rate:
        print("note: --rate not given, so people's time counts as $0; the real cost is higher")
    if s["attempts"] < TOO_FEW:
        print(f"note: {s['attempts']} attempts is too few to compare setups; aim for {TOO_FEW}+ per setup")
    if a.by_week:
        weeks = defaultdict(list)
        for r in rows:
            y, w, _ = r["date"].isocalendar()
            weeks[f"{y}-W{w:02d}"].append(r)
        print("\nweek      attempts kept  cost/merged")
        for wk in sorted(weeks):
            ws = score(weeks[wk], a.rate)
            print(f"{wk}  {ws['attempts']:>8} {ws['kept']:>4}  {money(ws['cost_per_kept'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
