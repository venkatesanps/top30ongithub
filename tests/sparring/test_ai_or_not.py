"""Checks ai_or_not.py: each verdict, the hard limits, the time rule, triage and bad input.

python3 tests/sparring/test_ai_or_not.py   (no dependencies, no network)
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "plugins/top30-sparring/skills/ai-or-not/scripts/ai_or_not.py"
fails = []


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        fails.append(m)


def run(*a):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, a)], capture_output=True, text=True, timeout=60)


def verdict(**kw):
    args = []
    for k, v in kw.items():
        args += [f"--{k}", v]
    r = run("check", *args, "--json")
    return json.loads(r.stdout) if r.returncode == 0 else {"verdict": f"exit {r.returncode}", "err": r.stderr}


def main():
    base = dict(kind="summarize", check="minutes", stakes="low", judge="yes")
    cases = [
        ("repeated, safe, inside → automate", dict(base, repeat="weekly"), "automate"),
        ("one-off, safe, inside → delegate", base, "delegate"),
        ("instant check boilerplate → delegate", dict(base, kind="boilerplate", check="instant"), "delegate"),
        ("medium stakes draft → draft", dict(base, kind="draft", stakes="medium"), "draft"),
        ("medium stakes, weekly → not automated past draft", dict(base, kind="draft", stakes="medium", repeat="weekly"), "draft"),
        ("data not allowed → not-here", dict(base, data="no"), "not-here"),
        ("data unknown → ask-first", dict(base, data="ask", repeat="daily"), "ask-first"),
        ("outside the frontier caps at critic", dict(base, kind="exact-numbers", check="instant"), "critic"),
        ("outside and high stakes → yourself", dict(kind="judgment", check="hard", stakes="high", judge="partly"), "yourself"),
        ("can't judge, costs something → yourself", dict(base, kind="research", stakes="medium", judge="no"), "yourself"),
        ("can't judge, nothing at stake → AI may still draft", dict(base, judge="no"), "draft"),
        ("irreversible caps at draft", dict(kind="boilerplate", check="instant", stakes="irreversible", judge="yes"), "draft"),
        ("relationship caps at critic", dict(base, kind="draft", own="relationship"), "critic"),
        ("learning caps at critic", dict(base, kind="boilerplate", check="instant", own="learning"), "critic"),
        ("voice caps at draft", dict(base, kind="draft", own="voice", repeat="daily"), "draft"),
        ("accountable caps at draft", dict(base, kind="analysis", own="accountable"), "draft"),
        ("quicker by hand, one-off → yourself", dict(base, kind="format", check="instant", minutes="3"), "yourself"),
        ("quicker by hand but daily → still automate", dict(base, kind="format", check="instant", minutes="3", repeat="daily"),
         "automate"),
    ]
    for label, kw, want in cases:
        r = verdict(**kw)
        check(r["verdict"] == want, f"{label} (got {r['verdict']})")

    r = verdict(**dict(base, kind="draft", own="relationship"))
    check("yours" in r["main_reason"] and "check_step" not in r, "the main reason names what capped it; critic has no check step")
    r = verdict(**dict(base, kind="format", check="instant", minutes="3"))
    check(r["time"] == {"by_hand": 3.0, "with_ai": 5} and "quicker by hand" in r["how"], "time comparison and its advice")
    r = verdict(**dict(base, repeat="weekly", minutes="30"))
    check(r.get("time_note") and r.get("check_step"), "handed-over work gets a check step and the timing note")

    t = run("check", "--kind", "draft", "--check", "minutes", "--stakes", "low", "--judge", "yes")
    check(t.returncode == 0 and t.stdout.startswith("AI does it, you spot-check") and "check:" in t.stdout, "text output")

    for cmd, want in (("questions", "data: May this material"), ("kinds", "outside the frontier")):
        r = run(cmd)
        check(r.returncode == 0 and want in r.stdout, f"{cmd} prints its list")

    r = run("check", "--kind", "nope", "--check", "minutes", "--stakes", "low", "--judge", "yes")
    check(r.returncode == 2, "unknown kind is refused")
    r = run("check", "--kind", "draft", "--check", "minutes", "--stakes", "low", "--judge", "yes", "--minutes", "-4")
    check(r.returncode == 2 and "more than 0" in r.stderr, "negative minutes are refused")

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "tasks.csv"
        rows = [
            ["task", "kind", "check", "stakes", "judge", "own", "data", "repeat", "minutes"],
            ["Weekly status summary", "summarize", "minutes", "low", "yes", "", "", "weekly", "30"],
            ["Condolence note", "draft", "minutes", "medium", "yes", "relationship", "ok", "once", ""],
            ["Client contract summary", "summarize", "minutes", "high", "yes", "none", "ask", "once", ""],
            ["Pick a vendor", "judgment", "hard", "high", "partly", "accountable", "ok", "once", ""],
        ]
        with p.open("w", newline="") as f:
            csv.writer(f).writerows(rows)
        r = run("triage", p)
        out = r.stdout
        check(r.returncode == 0 and out.index("Weekly status summary") < out.index("Condolence note") < out.index("Pick a vendor")
              < out.index("Client contract summary"), "triage sorts from automate to ask first")
        check("Double down first (repeated and safe to hand over): Weekly status summary" in out, "triage names what to automate first")
        j = json.loads(run("triage", p, "--json").stdout)
        check([x["verdict"] for x in j] == ["automate", "critic", "yourself", "ask-first"], "triage --json verdicts")

        bad = Path(tmp) / "bad.csv"
        bad.write_text("task,kind,check,judge\nThing,draft,minutes,yes\nOther,poem,minutes,yes\n")
        r = run("triage", bad)
        check(r.returncode == 2 and "stakes is missing" in r.stderr and "kind 'poem'" in r.stderr, "triage reports every bad row")
        empty = Path(tmp) / "empty.csv"
        empty.write_text("task,kind,check,stakes,judge\n")
        check(run("triage", empty).returncode == 2, "an empty list is refused")
        check(run("triage", Path(tmp) / "missing.csv").returncode == 2, "a missing file is refused")

    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
