#!/usr/bin/env python3
"""Should AI do this task? A short, explainable verdict instead of a habit.

  ai_or_not.py questions                      the eight questions, with their answers
  ai_or_not.py kinds                          task kinds and which side of the frontier they sit
  ai_or_not.py check --kind draft --check minutes --stakes medium --judge yes \
      [--own none] [--data ok] [--repeat once] [--minutes 30] [--json]
  ai_or_not.py triage tasks.csv [--json]      a list of tasks (same column names) as one table

Verdicts, from most AI to least:
  automate      repeated, cheap to check, low stakes: make it a skill or a scheduled task
  delegate      AI does it, you spot-check before it's used
  draft         AI drafts, you decide, rewrite and own it
  critic        you do it; AI questions, reviews or researches around it
  yourself      do it yourself (or with an expert or a proper tool); AI adds risk here
  not-here      the data may not go into this AI tool
  ask-first     find out whether the data may go into this tool, then run it again

Standard library only. Reads nothing but the CSV you give it and sends nothing anywhere.
"""
import argparse
import csv
import json
import sys

KINDS = {
    # inside the frontier: models are reliably good, and you can see a bad result
    "draft": ("inside", "first drafts of emails, docs, posts, specs"),
    "rewrite": ("inside", "shorten, restructure, change tone or audience"),
    "summarize": ("inside", "summaries of material you provide"),
    "translate": ("inside", "translation between languages you can at least spot-check"),
    "brainstorm": ("inside", "options, names, angles, questions to ask"),
    "extract": ("inside", "pull fields, actions or dates out of text you provide"),
    "classify": ("inside", "sort, tag or route items against rules you give"),
    "format": ("inside", "tables, markdown, JSON, cleanup of messy text"),
    "explain": ("inside", "explain a concept, a document or code you can check"),
    "boilerplate": ("inside", "scaffolding, tests for clear behaviour, glue code, scripts"),
    # on the edge: often good, sometimes confidently wrong; needs your check
    "analysis": ("edge", "analysis of data or evidence where the conclusion matters"),
    "research": ("edge", "current facts, prices, laws, people: needs sources you open"),
    "code-change": ("edge", "changes in a large codebase you know well"),
    "plan": ("edge", "plans, estimates and schedules"),
    "review": ("edge", "reviewing someone else's work for errors"),
    # outside: fails in ways that look right, or the point is human
    "judgment": ("outside", "a novel judgment call mixing numbers, interviews and context"),
    "exact-numbers": ("outside", "exact arithmetic, counts or totals without running code"),
    "no-source-facts": ("outside", "facts it must recall with no source to check against"),
    "other": ("edge", "anything else: treat as on the edge until you've tested it"),
}

CHOICES = {
    "check": {"instant": "it runs, matches a source, or a test says so in seconds",
              "minutes": "you can check it properly in a few minutes",
              "hard": "checking takes an expert, a long time, or isn't possible"},
    "stakes": {"low": "a mistake costs a few minutes",
               "medium": "a mistake is embarrassing or costs a day",
               "high": "a mistake costs money, trust or a customer",
               "irreversible": "a mistake can't be taken back once it's out"},
    "judge": {"yes": "you'd spot a plausible but wrong answer",
              "partly": "you'd catch obvious errors, not subtle ones",
              "no": "you couldn't tell a good answer from a confident wrong one"},
    "own": {"none": "nothing is lost if AI does it",
            "learning": "you're building this skill and need the practice",
            "voice": "it must sound like you and carry your name",
            "relationship": "it's personal: an apology, condolence, feedback, a thank-you",
            "accountable": "your judgment is the product: a decision, a sign-off, a grade"},
    "data": {"ok": "the material is allowed in this AI tool",
             "ask": "you don't know whether it's allowed",
             "no": "it isn't allowed here (client data, regulated, secret, someone else's)"},
    "repeat": {"once": "one-off", "monthly": "about monthly", "weekly": "weekly or more", "daily": "daily"},
}

QUESTIONS = [
    ("data", "May this material go into this AI tool under your company's or client's rules?"),
    ("own", "Is anything lost if you don't do it yourself: practice, your voice, a relationship, accountability?"),
    ("kind", "What kind of task is it? (ai_or_not.py kinds)"),
    ("judge", "Would you spot a confident, plausible, wrong answer?"),
    ("check", "How long does it take to check the result properly?"),
    ("stakes", "What does it cost if a mistake gets through?"),
    ("repeat", "How often do you do this?"),
    ("minutes", "How many minutes does it take you by hand? (optional)"),
]

ORDER = ["automate", "delegate", "draft", "critic", "yourself", "not-here", "ask-first"]
LABEL = {"automate": "Double down: automate it", "delegate": "AI does it, you spot-check",
         "draft": "AI drafts, you decide", "critic": "You do it, AI as critic",
         "yourself": "Do it yourself", "not-here": "Not in this tool", "ask-first": "Ask first"}
ROLE = {
    "automate": "Write the method once (a skill, a saved prompt or a scheduled task) with the check built in, "
                "then run it every time. Keep a sample of outputs to look at each week.",
    "delegate": "Give it the material and the rules, take the result, and do the check below before it's used.",
    "draft": "Let it produce a first version; you rewrite, correct and decide. Nothing goes out unread.",
    "critic": "Do the work yourself, then ask it for the weakest point, missing cases, or questions a reviewer "
              "would ask. It can also research around the task with sources you open.",
    "yourself": "Do it yourself, with an expert or with a proper tool (a spreadsheet, code you run, the "
                "official source). Use AI at most to learn which questions to ask.",
    "not-here": "Use a tool your organisation has approved for this data, remove what can't be shared, or do "
                "it by hand.",
    "ask-first": "Check your company's AI policy or ask the data owner. Run this again with --data ok or no.",
}
CHECK_STEP = {
    "instant": "Run it, diff it, or compare it with the source; don't skip it because it looks right.",
    "minutes": "Read it all against the source or your notes; check every number, name and date.",
    "hard": "Have someone who knows the area check it, or check each claim against a primary source.",
}
CHECK_MIN = {"instant": 2, "minutes": 10, "hard": 30}
PROMPT_MIN = 3
SCORE = {"kind": {"inside": 2, "edge": 1, "outside": 0}, "check": {"instant": 2, "minutes": 1, "hard": 0},
         "judge": {"yes": 2, "partly": 1, "no": 0}}
PENALTY = {"low": 0, "medium": 1, "high": 2, "irreversible": 3}


def cap(verdict, limit):
    """Move a verdict down to `limit` if it's more AI than that."""
    return limit if ORDER.index(verdict) < ORDER.index(limit) else verdict


def decide(a):
    """a: dict with kind, check, stakes, judge, own, data, repeat, minutes (optional). Returns a result dict."""
    zone = KINDS[a["kind"]][0]
    if a["data"] == "no":
        return result(a, "not-here", ["the material isn't allowed in this tool, whatever else is true"], zone)
    if a["data"] == "ask":
        return result(a, "ask-first", ["you don't know yet whether the material may go into this tool"], zone)

    score = SCORE["kind"][zone] + SCORE["check"][a["check"]] + SCORE["judge"][a["judge"]] - PENALTY[a["stakes"]]
    if score >= 5 and a["stakes"] == "low" and a["check"] == "instant":
        verdict = "delegate"
    elif score >= 3:
        verdict = "draft"
    elif score >= 1:
        verdict = "critic"
    else:
        verdict = "yourself"
    where = {"inside": "inside the frontier", "edge": "on the edge of the frontier", "outside": "outside the frontier"}[zone]
    why = [f"fit score {score}: {where} ({KINDS[a['kind']][1]}), checking is {a['check']}, "
           f"you can judge it: {a['judge']}, stakes {a['stakes']}"]
    main = why[0]

    def step(new, reason):
        nonlocal verdict, main
        why.append(reason)
        if new != verdict:
            verdict, main = new, reason

    if verdict == "draft" and a["stakes"] == "low" and a["check"] in ("instant", "minutes") and a["judge"] == "yes" \
            and zone == "inside":
        step("delegate", "low stakes, quick to check and you can judge it, so a spot-check is enough")
    if zone == "outside":
        step(cap(verdict, "critic"), "this kind of task fails in ways that look right; keep AI out of the answer itself")
    if a["judge"] == "no" and PENALTY[a["stakes"]] >= 1:
        step(cap(verdict, "yourself"), "you couldn't catch its mistakes and they'd cost something: do it with someone who can")
    if a["stakes"] == "irreversible":
        step(cap(verdict, "draft"), "irreversible: a second person reads it before it goes out")
    if a["own"] == "relationship":
        step(cap(verdict, "critic"), "personal messages land because they're yours; write it, then ask AI what's unclear")
    elif a["own"] == "learning":
        step(cap(verdict, "critic"), "you're building this skill: do it first, then compare with AI's version")
    elif a["own"] == "voice":
        step(cap(verdict, "draft"), "it carries your name, so you rewrite it in your voice and decide")
    elif a["own"] == "accountable":
        step(cap(verdict, "draft"), "the decision is yours to own; AI can prepare it, not make it")

    time, how = None, None
    if a.get("minutes"):
        ai_min = PROMPT_MIN + CHECK_MIN[a["check"]] + (5 if verdict == "draft" else 0)
        time = {"by_hand": a["minutes"], "with_ai": ai_min}
        if verdict in ("delegate", "draft") and a["minutes"] <= ai_min and a["repeat"] == "once":
            how = "It's quicker by hand than writing the prompt and checking the answer. Just do it."
            step("yourself", f"about {num(a['minutes'])} min by hand vs ~{ai_min} min to prompt and check: just do it")

    if verdict == "delegate" and a["repeat"] in ("weekly", "daily") and a["stakes"] in ("low", "medium") \
            and a["check"] != "hard":
        step("automate", f"you do it {a['repeat']} and it's safe to hand over: write the method once")
    return result(a, verdict, why, zone, time, how, main)


def num(x):
    return f"{x:g}"


def result(a, verdict, why, zone, time=None, how=None, main=None):
    out = {"verdict": verdict, "label": LABEL[verdict], "main_reason": main or why[0], "why": why, "how": how or ROLE[verdict], "zone": zone,
           "answers": {k: a.get(k) for k in ("kind", "check", "stakes", "judge", "own", "data", "repeat", "minutes")}}
    if verdict in ("automate", "delegate", "draft"):
        out["check_step"] = CHECK_STEP[a["check"]]
    if time:
        out["time"] = time
        if verdict in ("automate", "delegate", "draft"):
            out["time_note"] = ("People expect a bigger speed-up than they get; time the first few runs against "
                                "doing it by hand.")
    return out


def text(r, title=None):
    lines = [f"{title}: " if title else ""]
    lines[0] += f"{r['label']} ({r['verdict']})"
    lines.append(f"  main reason: {r['main_reason']}")
    lines += [f"  also: {w}" for w in r["why"] if w != r["main_reason"]]
    lines.append(f"  how: {r['how']}")
    if r.get("check_step"):
        lines.append(f"  check: {r['check_step']}")
    if r.get("time"):
        lines.append(f"  time: ~{num(r['time']['by_hand'])} min by hand, ~{r['time']['with_ai']} min to prompt and check")
    if r.get("time_note"):
        lines.append(f"  note: {r['time_note']}")
    return "\n".join(lines)


def normalise(row, where):
    a = {}
    a["kind"] = (row.get("kind") or "other").strip()
    if a["kind"] not in KINDS:
        raise ValueError(f"{where}: kind {a['kind']!r} isn't one of: {', '.join(KINDS)}")
    defaults = {"own": "none", "data": "ok", "repeat": "once"}
    for k in ("check", "stakes", "judge", "own", "data", "repeat"):
        v = (row.get(k) or defaults.get(k, "")).strip()
        if not v:
            raise ValueError(f"{where}: {k} is missing ({' | '.join(CHOICES[k])})")
        if v not in CHOICES[k]:
            raise ValueError(f"{where}: {k} {v!r} isn't one of: {', '.join(CHOICES[k])}")
        a[k] = v
    m = (str(row.get("minutes") or "")).strip()
    if m:
        try:
            a["minutes"] = float(m)
        except ValueError:
            raise ValueError(f"{where}: minutes {m!r} isn't a number")
        if a["minutes"] <= 0:
            raise ValueError(f"{where}: minutes must be more than 0")
    return a


def cmd_questions(_):
    for key, q in QUESTIONS:
        print(f"{key}: {q}")
        if key in CHOICES:
            for c, d in CHOICES[key].items():
                print(f"    {c:13} {d}")
    return 0


def cmd_kinds(_):
    for zone in ("inside", "edge", "outside"):
        print(f"{zone} the frontier:" if zone != "edge" else "on the edge:")
        for k, (z, d) in KINDS.items():
            if z == zone and k != "other":
                print(f"    {k:16} {d}")
    print("    other            anything else: treated as on the edge until you've tested it")
    return 0


def cmd_check(a):
    try:
        args = normalise({k: getattr(a, k) for k in ("kind", "check", "stakes", "judge", "own", "data", "repeat")}
                         | {"minutes": a.minutes or ""}, "check")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = decide(args)
    print(json.dumps(r, indent=2) if a.json else text(r))
    return 0


def cmd_triage(a):
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not rows:
        print("error: no rows (need a header: task,kind,check,stakes,judge[,own,data,repeat,minutes])", file=sys.stderr)
        return 2
    results, errors = [], []
    for i, row in enumerate(rows, start=2):
        name = (row.get("task") or "").strip() or f"row {i}"
        try:
            results.append((name, decide(normalise(row, f"line {i} ({name})"))))
        except ValueError as e:
            errors.append(str(e))
    if errors:
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        return 2
    results.sort(key=lambda t: ORDER.index(t[1]["verdict"]))
    if a.json:
        print(json.dumps([{"task": n, **r} for n, r in results], indent=2))
        return 0
    print("| Task | Verdict | Main reason | Check |")
    print("|---|---|---|---|")
    for n, r in results:
        print(f"| {n} | {r['label']} | {r['main_reason']} | {r.get('check_step', '')} |")
    counts = {}
    for _, r in results:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    print("\n" + "; ".join(f"{k}: {v}" for k, v in counts.items()))
    auto = [n for n, r in results if r["verdict"] == "automate"]
    if auto:
        print("Double down first (repeated and safe to hand over): " + "; ".join(auto))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("questions").set_defaults(fn=cmd_questions)
    sub.add_parser("kinds").set_defaults(fn=cmd_kinds)
    c = sub.add_parser("check")
    c.add_argument("--kind", required=True, choices=sorted(KINDS))
    c.add_argument("--check", required=True, choices=list(CHOICES["check"]))
    c.add_argument("--stakes", required=True, choices=list(CHOICES["stakes"]))
    c.add_argument("--judge", required=True, choices=list(CHOICES["judge"]))
    c.add_argument("--own", default="none", choices=list(CHOICES["own"]))
    c.add_argument("--data", default="ok", choices=list(CHOICES["data"]))
    c.add_argument("--repeat", default="once", choices=list(CHOICES["repeat"]))
    c.add_argument("--minutes", type=float)
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_check)
    t = sub.add_parser("triage")
    t.add_argument("csv")
    t.add_argument("--json", action="store_true")
    t.set_defaults(fn=cmd_triage)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
