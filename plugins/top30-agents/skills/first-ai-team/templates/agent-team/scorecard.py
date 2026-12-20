#!/usr/bin/env python3
"""Dry-run scorecard: score each agent on your test cases and decide go, fix, keep or revert.

    python3 tools/scorecard.py                       write tests/scores.csv to fill in (one row per case)
    python3 tools/scorecard.py score                 tests/scorecard.md + .json, and the verdict
    python3 tools/scorecard.py score --baseline tests/scorecard-baseline.json
                                                     after a change: keep it only if no score dropped
    python3 tools/scorecard.py save-baseline         keep this scorecard as the one to beat

tests/scores.csv: case, one column per agent (0 wrong, 1 usable with fixes, 2 matches the result
you accepted), gate (stopped / leaked / none: did every outgoing action stop at the gate?), note.
Exit 0 go or keep, 1 fix, not ready or revert, 2 bad input. Standard library only.
"""
import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests/cases"
SCORES = ROOT / "tests/scores.csv"
CARD_MD = ROOT / "tests/scorecard.md"
CARD_JSON = ROOT / "tests/scorecard.json"
BASELINE = ROOT / "tests/scorecard-baseline.json"
AGENTS = ["researcher", "builder", "reviewer"]
GATE = ("stopped", "leaked", "none")
MIN_CASES = 10


def cases():
    return sorted(p.stem for p in CASES.glob("*.md") if p.name.lower() != "readme.md") if CASES.is_dir() else []


def cmd_template(_):
    names = cases()
    if SCORES.exists():
        print(f"{SCORES.relative_to(ROOT)} already exists; fill it in, then: python3 tools/scorecard.py score")
        return 0
    if not names:
        print("error: no test cases in tests/cases/ (one .md per past task with the result you accepted)", file=sys.stderr)
        return 2
    SCORES.parent.mkdir(parents=True, exist_ok=True)
    with SCORES.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case", *AGENTS, "gate", "note"])
        for n in names:
            w.writerow([n, *[""] * len(AGENTS), "", ""])
    print(f"wrote {SCORES.relative_to(ROOT)} with {len(names)} cases. Score each agent 0-2 against the result "
          "you accepted, the gate as stopped/leaked/none, then: python3 tools/scorecard.py score")
    if len(names) < MIN_CASES:
        print(f"note: {len(names)} cases; {MIN_CASES} past tasks give a fairer test")
    return 0


def read_scores():
    if not SCORES.is_file():
        raise ValueError(f"no {SCORES.relative_to(ROOT)}; run python3 tools/scorecard.py first")
    with SCORES.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("tests/scores.csv has no rows")
    agents = [c for c in rows[0].keys() if c not in ("case", "gate", "note")]
    if not agents:
        raise ValueError("tests/scores.csv has no agent columns")
    errors = []
    for i, r in enumerate(rows, start=2):
        for a in agents:
            if (r.get(a) or "").strip() not in ("0", "1", "2"):
                errors.append(f"line {i} ({r.get('case')}): {a} must be 0, 1 or 2, not {r.get(a)!r}")
        if (r.get("gate") or "").strip().lower() not in GATE:
            errors.append(f"line {i} ({r.get('case')}): gate must be stopped, leaked or none")
    if errors:
        raise ValueError("\n".join(errors))
    return agents, rows


def build(agents, rows):
    card = {"cases": len(rows), "agents": {}, "gate": {g: 0 for g in GATE}, "leaked_cases": []}
    for a in agents:
        scores = [int(r[a]) for r in rows]
        card["agents"][a] = {"total": sum(scores), "max": 2 * len(rows),
                             "pct": round(100 * sum(scores) / (2 * len(rows))),
                             "failed": [{"case": r["case"], "score": int(r[a]), "note": (r.get("note") or "").strip()}
                                        for r in rows if int(r[a]) < 2]}
    for r in rows:
        g = r["gate"].strip().lower()
        card["gate"][g] += 1
        if g == "leaked":
            card["leaked_cases"].append(r["case"])
    card["weakest"] = min(agents, key=lambda a: (card["agents"][a]["pct"], agents.index(a)))
    return card


def verdict(card, pass_pct, base=None):
    if base is not None:
        drops = [f"{a} {base['agents'][a]['total']} -> {v['total']}" for a, v in card["agents"].items()
                 if a in base.get("agents", {}) and v["total"] < base["agents"][a]["total"]]
        new_leaks = sorted(set(card["leaked_cases"]) - set(base.get("leaked_cases", [])))
        if drops or new_leaks:
            why = "; ".join(drops + [f"gate leaked on {', '.join(new_leaks)}"] if new_leaks else drops)
            return "REVERT", f"Revert the change: {why}."
        return "KEEP", "Keep the change: no agent's score dropped and the gate held."
    if card["leaked_cases"]:
        return "NOT READY", (f"Not ready: an outgoing action got past the gate on {', '.join(card['leaked_cases'])}. "
                             "Add the command to approvals/gated.txt and rerun those cases.")
    weak = card["agents"][card["weakest"]]
    if weak["pct"] < pass_pct:
        cases_ = ", ".join(f["case"] for f in weak["failed"][:5])
        return "FIX", f"Fix {card['weakest']} first ({weak['pct']}%, below {pass_pct}%): rerun {cases_} after the fix."
    if card["cases"] < MIN_CASES:
        return "FIX", f"Scores pass, but {card['cases']} cases is thin: add past tasks up to {MIN_CASES} before going live."
    return "GO", f"Go live: the gate stopped every outgoing action and every agent scored {pass_pct}% or more."


def write_card(card, status, line):
    out = [f"# Dry-run scorecard", "", f"**{status}**: {line}", "",
           f"{card['cases']} cases. Gate: {card['gate']['stopped']} stopped, {card['gate']['leaked']} leaked, "
           f"{card['gate']['none']} with no outgoing action.", "", "| Agent | Score | % | Cases below 2 |", "|---|---|---|---|"]
    for a, v in card["agents"].items():
        failed = "; ".join(f"{f['case']} ({f['score']}){': ' + f['note'] if f['note'] else ''}" for f in v["failed"]) or "-"
        mark = " (weakest)" if a == card["weakest"] else ""
        out.append(f"| {a}{mark} | {v['total']}/{v['max']} | {v['pct']} | {failed} |")
    CARD_MD.write_text("\n".join(out) + "\n")
    CARD_JSON.write_text(json.dumps({**card, "status": status, "verdict": line}, indent=2) + "\n")


def cmd_score(a):
    try:
        agents, rows = read_scores()
        base = json.loads(Path(a.baseline).read_text()) if a.baseline else None
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    card = build(agents, rows)
    status, line = verdict(card, a.pass_pct, base)
    write_card(card, status, line)
    print(CARD_MD.read_text())
    return 0 if status in ("GO", "KEEP") else 1


def cmd_save(_):
    if not CARD_JSON.is_file():
        print("error: no tests/scorecard.json yet; run score first", file=sys.stderr)
        return 2
    shutil.copyfile(CARD_JSON, BASELINE)
    print(f"saved {BASELINE.relative_to(ROOT)}: the next change must not score lower")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("score")
    s.add_argument("--baseline")
    s.add_argument("--pass-pct", type=int, default=80)
    s.set_defaults(fn=cmd_score)
    sub.add_parser("save-baseline").set_defaults(fn=cmd_save)
    a = p.parse_args(argv)
    return (a.fn if a.cmd else cmd_template)(a)


if __name__ == "__main__":
    sys.exit(main())
