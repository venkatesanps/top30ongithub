#!/usr/bin/env python3
"""skill-evals: test agent instructions and skills on real cases, scored pass or fail.

  evals.py init CASES.json                      write a starter cases file
  evals.py lint CASES.json                      check the cases file
  evals.py lock CASES.json                      pre-register the cases and prune rule (writes CASES.lock)
  evals.py run CASES.json --condition A --runner CMD --workdir DIR [--text FILE ...] [--reps 3] [--approved]
  evals.py score RUNS/A                         pass counts per case and replicate, median points
  evals.py compare RUNS/A RUNS/B ... [--mode prune|before-after]
                                                scorecard (points, tokens, turns) and the pre-registered
                                                verdict
  evals.py blind RUNS/A RUNS/B ... --out DIR --key KEY.json [--human 10]
                                                shuffle outputs for a separate judge
  evals.py unblind GRADES.json --key KEY.json   judge scores per condition
  evals.py agree JUDGE.json HUMAN.json          does the judge grade like you? agreement and disagreements
  evals.py loop-start CASES.json --workdir DIR --edit SKILL.md --baseline RUNS/r0 [--holdout H.json]
  evals.py loop-step STATE RUNS/rN              keep the edit if the score rose, else put the best back;
                                                fails if anything but the edit file changed
  evals.py opened RUNS/A --text FILE ...        which instruction files the agent actually opened
  evals.py inventory REPO [--json]              every agent-facing text file, its size, how it loads

Standard library only. Nothing is sent anywhere unless the runner you pass does it: a runner that
calls a model (claude, codex, gemini ...) is refused without --approved, because every case runs
--reps times and that is billed to your plan or API key.

A cases file with "holdout": true is the hidden set: kept outside the folder the agent sees, run
at most twice per lock (the starting version and the final one), never compared with tuning runs.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import random
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CHECK_TYPES = {"contains": "text", "not_contains": "text", "regex": "pattern", "not_regex": "pattern",
               "max_words": "n", "min_words": "n", "command": "run"}
HOLDOUT_MAX_RUNS = 2
LOOP_IGNORE = {".git", "node_modules", ".venv", "venv", "__pycache__"}
MODEL_CLIS = {"claude", "codex", "gemini", "cursor-agent", "aider", "opencode", "goose", "llm", "ollama"}
IMPERATIVE = re.compile(r"\b(must|never|always|don't|do not|should|avoid|prefer|only|required?)\b", re.I)

STARTER = {
    "skill": "weekly-status-email",
    "about": "Real cases from runs you had to correct. One check per thing you corrected.",
    "prune_rule": {"keep_larger_if_median_beats_by": 2},
    "cases": [
        {"id": "no-made-up-numbers",
         "source": "corrected run, it guessed a revenue figure",
         "prompt": "Write this week's status email from notes/week.md.",
         "checks": [
             {"type": "not_regex", "pattern": "\\babout \\$?\\d|\\b~\\d|\\bestimated\\b", "why": "never estimate a number"},
             {"type": "contains", "text": "Next week", "why": "always ends with next steps"},
             {"type": "max_words", "n": 250, "why": "people read it on a phone"}]},
    ],
}


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_cases(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        die(f"can't read {path}: {e}")


# ---------- lint / lock ----------

def lint_cases(d):
    errors, warns = [], []
    rule = d.get("prune_rule")
    if not isinstance(rule, dict) or not isinstance(rule.get("keep_larger_if_median_beats_by"), (int, float)):
        errors.append('prune_rule missing: e.g. {"keep_larger_if_median_beats_by": 2}; set it before any run')
    cases = d.get("cases")
    if not isinstance(cases, list) or not cases:
        errors.append("no cases")
        return errors, warns
    ids = set()
    for i, c in enumerate(cases):
        cid = c.get("id") or f"#{i + 1}"
        if not c.get("id"):
            errors.append(f"case {cid}: no id")
        elif not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", c["id"]):
            errors.append(f"case {cid}: id must be lowercase letters, digits, - or _")
        if c.get("id") in ids:
            errors.append(f"case {cid}: duplicate id")
        ids.add(c.get("id"))
        if not str(c.get("prompt", "")).strip():
            errors.append(f"case {cid}: no prompt")
        if not c.get("source"):
            warns.append(f"case {cid}: no source; say which real run it came from")
        checks = c.get("checks") or []
        if not checks:
            errors.append(f"case {cid}: no checks, so it can't pass or fail")
        for j, ch in enumerate(checks):
            t = ch.get("type")
            if t not in CHECK_TYPES:
                errors.append(f"case {cid} check {j + 1}: unknown type {t!r} (use {', '.join(CHECK_TYPES)})")
                continue
            if ch.get(CHECK_TYPES[t]) in (None, ""):
                errors.append(f"case {cid} check {j + 1}: {t} needs {CHECK_TYPES[t]!r}")
            if t in ("regex", "not_regex"):
                try:
                    re.compile(ch["pattern"])
                except (re.error, KeyError, TypeError) as e:
                    errors.append(f"case {cid} check {j + 1}: bad pattern ({e})")
            if not ch.get("why"):
                warns.append(f"case {cid} check {j + 1}: no 'why'; say which correction it encodes")
        if len(checks) == 1 and checks[0].get("type") == "contains":
            warns.append(f"case {cid}: a single 'contains' check is easy to pass by accident")
        if "hard" in c and not isinstance(c["hard"], bool):
            errors.append(f"case {cid}: 'hard' must be true or false")
    if "holdout" in d and not isinstance(d["holdout"], bool):
        errors.append("'holdout' must be true or false")
    if len(cases) < 3:
        warns.append(f"only {len(cases)} case(s); 5 to 20 real ones make the score worth trusting")
    hard = sum(1 for c in cases if c.get("hard") is True)
    if len(cases) >= 6 and hard * 3 < len(cases):
        warns.append(f'{hard} of {len(cases)} cases marked "hard": make about a third of them the edge cases it got '
                     "wrong, or a high score means little")
    return errors, warns


def holdout_runs_path(cases_path):
    return Path(str(cases_path).removesuffix(".json") + ".holdout-runs.json")


def lock_path(cases_path):
    return Path(str(cases_path).removesuffix(".json") + ".lock")


# ---------- grading ----------

def grade(output, checks, workdir=None, timeout=120):
    words = len(re.findall(r"\S+", output))
    results = []
    for ch in checks:
        t = ch["type"]
        if t == "contains":
            ok = ch["text"].lower() in output.lower()
        elif t == "not_contains":
            ok = ch["text"].lower() not in output.lower()
        elif t == "regex":
            ok = re.search(ch["pattern"], output, re.I | re.M) is not None
        elif t == "not_regex":
            ok = re.search(ch["pattern"], output, re.I | re.M) is None
        elif t == "max_words":
            ok = words <= int(ch["n"])
        elif t == "min_words":
            ok = words >= int(ch["n"])
        else:  # command: the output on stdin, pass if it exits 0
            env = dict(os.environ, EVAL_WORKDIR=str(workdir or ""))
            try:
                r = subprocess.run(ch["run"], shell=True, input=output, text=True, capture_output=True,
                                   cwd=workdir or None, timeout=timeout, env=env)
                ok = r.returncode == 0
            except subprocess.TimeoutExpired:
                ok = False
        results.append({"type": t, "pass": bool(ok), "why": ch.get("why", "")})
    return results


def final_text(stdout):
    """Plain stdout, or the final result of `claude -p --output-format stream-json|json`."""
    s = stdout.strip()
    if s.startswith("{"):
        try:
            d = json.loads(s)
            if isinstance(d, dict) and isinstance(d.get("result"), str):
                return d["result"], None
        except json.JSONDecodeError:
            pass
        lines, events = [l for l in s.splitlines() if l.strip()], []
        try:
            events = [json.loads(l) for l in lines]
        except json.JSONDecodeError:
            return stdout, None
        res = [e for e in events if isinstance(e, dict) and e.get("type") == "result" and isinstance(e.get("result"), str)]
        if res:
            return res[-1]["result"], lines
    return stdout, None


USAGE_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def usage_from(stdout):
    """Tokens and turns from the result event of `claude -p --output-format stream-json|json`, or None."""
    s = stdout.strip()
    if not s.startswith("{"):
        return None
    events = []
    try:
        events = [json.loads(s)]
    except json.JSONDecodeError:
        for line in s.splitlines():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    res = [e for e in events if isinstance(e, dict) and (e.get("type") == "result" or "num_turns" in e)]
    if not res:
        return None
    e = res[-1]
    u = e.get("usage") if isinstance(e.get("usage"), dict) else {}
    if not any(isinstance(u.get(k), (int, float)) for k in USAGE_KEYS) and "num_turns" not in e:
        return None
    out = {k: int(u.get(k) or 0) for k in USAGE_KEYS}
    out["tokens"] = sum(out[k] for k in USAGE_KEYS)
    out["turns"] = e.get("num_turns")
    out["cost_usd"] = e.get("total_cost_usd")
    return out


# ---------- run ----------

def runner_calls_model(runner):
    try:
        first = shlex.split(runner)[0]
    except (ValueError, IndexError):
        return False
    return Path(first).name in MODEL_CLIS or "anthropic" in runner.lower() or "openai" in runner.lower()


def text_set(paths):
    files = []
    for p in paths or []:
        p = Path(p)
        if p.is_dir():
            files += [f for f in sorted(p.rglob("*")) if f.is_file()]
        elif p.is_file():
            files.append(p)
        else:
            die(f"--text {p} doesn't exist")
    return [{"path": str(f), "bytes": f.stat().st_size, "sha256": sha256_file(f)} for f in files]


def cmd_run(a):
    d = load_cases(a.cases)
    errors, _ = lint_cases(d)
    if errors:
        die("fix the cases file first:\n  " + "\n  ".join(errors))
    lock = lock_path(a.cases)
    if not lock.exists():
        die(f"not pre-registered: run `evals.py lock {a.cases}` before the first run, so the cases and the "
            "prune rule can't drift after you've seen results")
    locked = json.loads(lock.read_text())
    if locked["sha256"] != sha256_file(a.cases):
        die(f"{a.cases} changed after it was locked. Either undo the change, or start a new round: "
            f"delete {lock}, lock again and rerun every condition")
    if runner_calls_model(a.runner) and not a.approved:
        die(f"'{a.runner}' calls a model: {len(d['cases'])} cases x {a.reps} reps = {len(d['cases']) * a.reps} "
            "runs billed to your plan or key. Rerun with --approved once the user has agreed.", 3)
    workdir = Path(a.workdir).resolve()
    if not workdir.is_dir():
        die(f"--workdir {workdir} isn't a folder")
    holdout = d.get("holdout") is True
    hruns_f, hruns = holdout_runs_path(a.cases), []
    if holdout:
        if Path(a.cases).resolve().is_relative_to(workdir):
            die(f"{a.cases} is a holdout file inside --workdir, so the agent could read it: move it (and its .lock) "
                "outside the folder the agent sees")
        if Path(a.out).resolve().is_relative_to(workdir):
            die(f"--out {a.out} is inside --workdir, so the hidden checks in its grade files would be visible to the "
                "agent: write holdout results outside, e.g. --out ../hidden-runs")
        hruns = json.loads(hruns_f.read_text()) if hruns_f.exists() else []
        used = [x for x in hruns if x.get("cases_sha256", x.get("locked_at")) in (locked["sha256"], locked["locked_at"])]
        if len(used) >= HOLDOUT_MAX_RUNS:
            die(f"the holdout set has already run {len(used)} times with these cases ({', '.join(x['condition'] for x in used)}). "
                "It's for the starting version and the final one only; running it more turns it into a tuning set. "
                "Write fresh hidden cases and lock them to test again", 4)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", a.condition):
        die("--condition must be a short name like A, B, before, after")
    out = Path(a.out) / a.condition
    if out.exists() and any(out.iterdir()):
        die(f"{out} already has results; use a new --out or remove it")
    out.mkdir(parents=True, exist_ok=True)
    texts = text_set(a.text)
    meta = {"condition": a.condition, "cases_sha256": locked["sha256"], "locked_at": locked["locked_at"],
            "runner": a.runner, "reps": a.reps, "workdir": str(workdir), "copy": not a.no_copy,
            "text": texts, "text_bytes": sum(t["bytes"] for t in texts), "holdout": holdout,
            "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    for c in d["cases"]:
        for rep in range(1, a.reps + 1):
            rd = out / c["id"] / f"rep{rep}"
            rd.mkdir(parents=True)
            tmp = None
            cwd = workdir
            if not a.no_copy:  # a fresh copy for every replicate, so one run can't leave state for the next
                tmp = Path(tempfile.mkdtemp(prefix="skill-evals-"))
                cwd = tmp / "work"
                shutil.copytree(workdir, cwd, symlinks=True, ignore=shutil.ignore_patterns("node_modules", ".venv"))
            t0 = time.time()
            try:
                r = subprocess.run(a.runner, shell=True, input=c["prompt"], text=True, capture_output=True, cwd=cwd,
                                   timeout=a.timeout, env=dict(os.environ, EVAL_CASE=c["id"], EVAL_REP=str(rep)))
                stdout, stderr, code = r.stdout, r.stderr, r.returncode
            except subprocess.TimeoutExpired as e:
                partial = e.stdout or ""
                stdout = partial.decode(errors="ignore") if isinstance(partial, bytes) else partial
                stderr, code = "timeout", 124
            secs = round(time.time() - t0, 1)
            text, transcript = final_text(stdout)
            (rd / "output.txt").write_text(text)
            if transcript:
                (rd / "transcript.jsonl").write_text("\n".join(transcript) + "\n")
            if stderr.strip():
                (rd / "stderr.txt").write_text(stderr)
            res = grade(text, c["checks"], workdir=cwd)
            if code != 0:
                res.append({"type": "exit_code", "pass": False, "why": f"runner exited {code}"})
            g = {"case": c["id"], "rep": rep, "exit": code, "seconds": secs, "checks": res}
            usage = usage_from(stdout)
            if usage:
                g["usage"] = usage
            (rd / "grade.json").write_text(json.dumps(g, indent=1))
            if tmp and not a.keep:
                shutil.rmtree(tmp, ignore_errors=True)
            passed = sum(x["pass"] for x in res)
            cost = f", {usage['tokens']:,} tokens, {usage['turns']} turns" if usage and usage.get("turns") is not None else ""
            print(f"{a.condition} {c['id']} rep{rep}: {passed}/{len(res)} checks ({secs}s{cost})")
    meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    if holdout:
        hruns.append({"condition": a.condition, "cases_sha256": locked["sha256"], "at": meta["finished"]})
        hruns_f.write_text(json.dumps(hruns, indent=1) + "\n")
        left = HOLDOUT_MAX_RUNS - sum(1 for x in hruns if x.get("cases_sha256") == locked["sha256"])
        print(f"holdout run recorded; {left} left for these hidden cases")
    print(f"\nresults in {out}. Next: evals.py score {out}")


# ---------- score / compare ----------

def load_run(path):
    p = Path(path)
    meta_f = p / "meta.json"
    if not meta_f.exists():
        die(f"{p} has no meta.json: point at RUNS/<condition> from a finished `run`")
    meta = json.loads(meta_f.read_text())
    cases = {}
    for g in sorted(p.glob("*/rep*/grade.json")):
        d = json.loads(g.read_text())
        cases.setdefault(d["case"], {})[d["rep"]] = d
    if not cases:
        die(f"{p} has no graded replicates")
    reps = sorted({r for c in cases.values() for r in c})
    points = [sum(sum(x["pass"] for x in cases[c][r]["checks"]) for c in cases if r in cases[c]) for r in reps]
    total = sum(len(next(iter(cases[c].values()))["checks"]) for c in cases)

    def per_rep(field):
        vals = []
        for r in reps:
            got = [cases[c][r].get("usage", {}).get(field) for c in cases if r in cases[c]]
            if not got or any(v is None for v in got):
                return None
            vals.append(sum(got))
        return vals
    tokens, turns = per_rep("tokens"), per_rep("turns")
    return {"name": meta["condition"], "meta": meta, "cases": cases, "reps": reps, "points": points,
            "total": total, "median": statistics.median(points), "tokens": tokens, "turns": turns,
            "median_tokens": statistics.median(tokens) if tokens else None,
            "median_turns": statistics.median(turns) if turns else None}


def case_line(run, cid):
    reps = run["cases"].get(cid, {})
    counts = [sum(x["pass"] for x in reps[r]["checks"]) for r in sorted(reps)]
    n = len(next(iter(reps.values()))["checks"]) if reps else 0
    return counts, n


def cmd_score(a):
    run = load_run(a.run)
    print(f"condition {run['name']}: text {run['meta']['text_bytes']:,} bytes, {len(run['reps'])} replicates")
    print(f"{'case':32} {'checks passed per replicate':28} note")
    for cid in run["cases"]:
        counts, n = case_line(run, cid)
        note = "varies between runs" if len(set(counts)) > 1 else ("all pass" if counts and counts[0] == n else "fails every run")
        print(f"{cid:32} {', '.join(f'{c}/{n}' for c in counts):28} {note}")
        if a.why:
            first = run["cases"][cid][min(run["cases"][cid])]
            for x in first["checks"]:
                if not x["pass"]:
                    print(f"{'':34}- failed {x['type']}: {x['why']}")
    print(f"\npoints per replicate: {run['points']} of {run['total']}; median {run['median']}")
    if run["tokens"]:
        print(f"tokens per replicate (all cases): {run['tokens']}; median {run['median_tokens']:,}")
    if run["turns"]:
        print(f"turns per replicate (all cases): {run['turns']}; median {run['median_turns']}")
    if not run["tokens"] and not run["turns"]:
        print("tokens and turns: not recorded (a runner that prints stream-json or json reports them)")


def pct(new, old):
    return f"{(new - old) / old:+.0%}" if old else "n/a"


def cmd_compare(a):
    runs = [load_run(p) for p in a.runs]
    if len(runs) < 2:
        die("compare needs two or more runs")
    if len({bool(r["meta"].get("holdout")) for r in runs}) > 1:
        die("some of these runs used the holdout set and some the tuning cases: compare holdout runs only with each other")
    hashes = {r["meta"]["cases_sha256"] for r in runs}
    if len(hashes) > 1:
        die("these runs used different cases files: they can't be compared")
    if a.cases and sha256_file(a.cases) not in hashes:
        die(f"{a.cases} has changed since these runs: the pre-registered rule no longer matches")
    names = [r["name"] for r in runs]
    if len(set(names)) < len(names):
        die("two runs have the same condition name")
    cids = sorted({c for r in runs for c in r["cases"]})
    rows = []
    for cid in cids:
        cells = []
        for r in runs:
            counts, n = case_line(r, cid)
            cells.append(f"{'/'.join(map(str, counts))} of {n}" if counts else "missing")
        rows.append((cid, cells))
    width = max(10, *(len(n) for n in names), *(len(c) for _, cells in rows for c in cells))
    print("scorecard (checks passed per replicate)\n")
    print(f"{'case':32} " + " ".join(f"{n:>{width}}" for n in names))
    for cid, cells in rows:
        print(f"{cid:32} " + " ".join(f"{c:>{width}}" for c in cells))
    print(f"{'median points':32} " + " ".join(f"{str(r['median']):>{width}}" for r in runs))
    print(f"{'text under test (bytes)':32} " + " ".join(f"{r['meta']['text_bytes']:>{width},}" for r in runs))
    if any(r["median_tokens"] is not None for r in runs):
        print(f"{'median tokens (all cases)':32} " + " ".join(
            f"{format(r['median_tokens'], ',') if r['median_tokens'] is not None else '-':>{width}}" for r in runs))
    if any(r["median_turns"] is not None for r in runs):
        print(f"{'median turns (all cases)':32} " + " ".join(
            f"{str(r['median_turns']) if r['median_turns'] is not None else '-':>{width}}" for r in runs))
    rule, tie_limit = None, None
    if a.cases:
        cd = load_cases(a.cases)
        rule = cd.get("prune_rule", {}).get("keep_larger_if_median_beats_by")
        tie_limit = cd.get("prune_rule", {}).get("max_token_increase_on_tie")
    if tie_limit is None:
        tie_limit = a.max_token_increase
    if rule is None:
        rule = a.beats_by
    verdict = {}
    if a.mode == "before-after":
        before, after = runs[0], runs[-1]
        drops = [cid for cid in cids if min(case_line(after, cid)[0] or [0]) < min(case_line(before, cid)[0] or [0])]
        keep = after["median"] >= before["median"] and not drops
        print(f"\nbefore-after: {before['name']} median {before['median']}, {after['name']} median {after['median']}")
        if drops:
            print("worse after the change: " + ", ".join(drops))
        costlier = False
        if before["median_tokens"] and after["median_tokens"] is not None:
            change = (after["median_tokens"] - before["median_tokens"]) / before["median_tokens"]
            turns = (f", turns {before['median_turns']} -> {after['median_turns']}"
                     if before["median_turns"] is not None and after["median_turns"] is not None else "")
            print(f"tokens {before['median_tokens']:,} -> {after['median_tokens']:,} "
                  f"({pct(after['median_tokens'], before['median_tokens'])}){turns}")
            if keep and after["median"] == before["median"] and change > tie_limit:
                costlier = True
                keep = False
                print(f"same score but {change:.0%} more tokens (limit on a tie: {tie_limit:.0%}): the change costs more "
                      "and buys nothing")
        print(f"verdict: {'keep ' + after['name'] if keep else 'revert to ' + before['name']}")
        verdict = {"mode": "before-after", "keep": after["name"] if keep else before["name"], "worse": drops,
                   "costlier_on_tie": costlier}
    else:
        order = sorted(range(len(runs)), key=lambda i: (runs[i]["meta"]["text_bytes"], i))
        winner = runs[order[0]]
        print(f"\npre-registered rule: keep a larger text set only if its median beats the smaller one by >= {rule}")
        for i in order[1:]:
            r = runs[i]
            gain = r["median"] - winner["median"]
            if gain >= rule:
                print(f"  {r['name']} ({r['meta']['text_bytes']:,} B) beats {winner['name']} by {gain}: keep {r['name']}")
                winner = r
            else:
                print(f"  {r['name']} ({r['meta']['text_bytes']:,} B) vs {winner['name']}: {gain:+} < {rule}, drop the extra text")
        print(f"verdict: keep {winner['name']}")
        verdict = {"mode": "prune", "rule": rule, "keep": winner["name"]}
        base = runs[order[0]]
        for r in runs:
            if r is base:
                continue
            hurt = [cid for cid in cids if sum(case_line(r, cid)[0]) < sum(case_line(base, cid)[0])]
            helped = [cid for cid in cids if sum(case_line(r, cid)[0]) > sum(case_line(base, cid)[0])]
            if hurt or helped:
                print(f"  {r['name']} vs {base['name']}: helped {', '.join(helped) or 'none'}; hurt {', '.join(hurt) or 'none'}")
    if a.json:
        Path(a.json).write_text(json.dumps({"verdict": verdict, "runs": {r["name"]: {"median": r["median"],
                                "points": r["points"], "text_bytes": r["meta"]["text_bytes"],
                                "median_tokens": r["median_tokens"], "median_turns": r["median_turns"]}
                                for r in runs}}, indent=1))


# ---------- blind / unblind ----------

def scrub(text, words):
    text = re.sub(r"\b[0-9a-f]{40}\b", "<sha>", text)
    text = re.sub(r"\b[0-9a-f]{7,12}\b(?=[^0-9a-f]|$)", "<sha>", text)
    for w in sorted(words, key=len, reverse=True):
        text = re.sub(re.escape(w), "<redacted>", text, flags=re.I)
    return text


def cmd_blind(a):
    runs = [load_run(p) for p in a.runs]
    out = Path(a.out)
    key_path = Path(a.key).resolve()
    if key_path.is_relative_to(out.resolve()):
        die("keep --key outside --out, or the judge can read it")
    if out.exists() and any(out.iterdir()):
        die(f"{out} isn't empty")
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed)
    words = set(a.strip or []) | {r["name"] for r in runs if len(r["name"]) > 2}
    key, n = {}, 0
    for cid in sorted({c for r in runs for c in r["cases"]}):
        items = [(r["name"], rep) for r in runs for rep in sorted(r["cases"].get(cid, {}))]
        rng.shuffle(items)
        (out / cid).mkdir()
        for i, (cond, rep) in enumerate(items, 1):
            label = f"x{i:02d}"
            src = Path(next(p for p in a.runs if load_run(p)["name"] == cond)) / cid / f"rep{rep}" / "output.txt"
            (out / cid / f"{label}.txt").write_text(scrub(src.read_text(), words))
            key[f"{cid}/{label}"] = {"condition": cond, "rep": rep}
            n += 1
    key_path.write_text(json.dumps(key, indent=1))
    (out / "GRADES.template.json").write_text(json.dumps({k: None for k in sorted(key)}, indent=1))
    if a.human:
        sample = sorted(rng.sample(sorted(key), min(a.human, len(key))))
        human_f = key_path.parent / "HUMAN.template.json"
        human_f.write_text(json.dumps({k: None for k in sample}, indent=1))
        print(f"{len(sample)} labels in {human_f} (beside the key, outside the judged folder, so the judge can't read "
              "your grades). Grade them yourself without looking at the judge's grades, then "
              "`evals.py agree GRADES.json HUMAN.json`.")
    print(f"{n} outputs shuffled into {out} (labels only, condition names and SHAs removed); key in {key_path}.")
    print("Give the judge only that folder and the rubric; it fills GRADES.template.json with a number per label.")


def cmd_unblind(a):
    grades = json.loads(Path(a.grades).read_text())
    key = json.loads(Path(a.key).read_text())
    missing = [k for k in key if grades.get(k) is None]
    if missing:
        die(f"{len(missing)} label(s) ungraded, e.g. {missing[0]}")
    by = {}
    for label, g in grades.items():
        if label not in key:
            die(f"unknown label {label}")
        k = key[label]
        by.setdefault(k["condition"], {}).setdefault(k["rep"], 0)
        by[k["condition"]][k["rep"]] += float(g)
    for cond in sorted(by):
        pts = [by[cond][r] for r in sorted(by[cond])]
        print(f"{cond:12} judge points per replicate {pts}  median {statistics.median(pts)}")


# ---------- agree ----------

def as_pass(v, pass_at):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v >= pass_at
    if isinstance(v, str) and v.strip().lower() in ("pass", "yes", "true", "y", "p"):
        return True
    if isinstance(v, str) and v.strip().lower() in ("fail", "no", "false", "n", "f"):
        return False
    die(f"can't read grade {v!r}: use true/false, pass/fail, or a number with --pass-at")


def cmd_agree(a):
    judge = json.loads(Path(a.judge).read_text())
    human = json.loads(Path(a.human).read_text())
    graded = [k for k, v in human.items() if v is not None]
    if not graded:
        die(f"{a.human} has no grades yet")
    missing = [k for k in graded if judge.get(k) is None]
    if missing:
        die(f"the judge didn't grade {len(missing)} of your labels, e.g. {missing[0]}")
    values = [judge[k] for k in graded] + [human[k] for k in graded]
    pass_at = a.pass_at
    numeric = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if numeric and pass_at is None:
        if set(numeric) <= {0, 1}:
            pass_at = 1
        else:
            die("the grades are scores, not pass/fail: give --pass-at N (the lowest score that counts as a pass)")
    pairs = [(k, as_pass(judge[k], pass_at), as_pass(human[k], pass_at)) for k in graded]
    n = len(pairs)
    same = sum(j == h for _, j, h in pairs)
    lenient = [k for k, j, h in pairs if j and not h]
    strict = [k for k, j, h in pairs if h and not j]
    pj, ph = sum(j for _, j, _ in pairs) / n, sum(h for _, _, h in pairs) / n
    pe = pj * ph + (1 - pj) * (1 - ph)
    kappa = (same / n - pe) / (1 - pe) if pe < 1 else None
    print(f"{n} outputs graded by both: agree on {same} ({same / n:.0%})"
          + (f", Cohen's kappa {kappa:.2f}" if kappa is not None else ""))
    print(f"judge passed {pj:.0%}, you passed {ph:.0%}")
    if lenient:
        print(f"judge passed, you failed ({len(lenient)}): " + ", ".join(lenient))
    if strict:
        print(f"judge failed, you passed ({len(strict)}): " + ", ".join(strict))
    problems = []
    if n < 10:
        problems.append(f"only {n} graded by you: grade at least 10 before trusting the judge")
    if pj in (0, 1):
        problems.append(f"the judge {'passed' if pj == 1 else 'failed'} every output, so agreeing with it says little: "
                        "add a clear example of the other kind to the rubric")
    if ph in (0, 1):
        problems.append(f"you {'passed' if ph == 1 else 'failed'} every output in your sample: include some of the other kind, "
                        "or this can't show whether the judge catches them")
    if same / n < a.min:
        problems.append(f"agreement {same / n:.0%} is under --min {a.min:.0%}")
    if kappa is not None and kappa <= 0:
        problems.append("kappa is at or below zero: the judge agrees with you no more than chance would")
    for x in problems:
        print("warn ", x)
    if problems:
        print("verdict: don't rely on the judge yet. Read the disagreements, sharpen the rubric, regrade, check again")
        sys.exit(1)
    print("verdict: the judge grades like you on this sample; use it for this rubric, and recheck when the rubric changes")


# ---------- improve loop ----------

def tree_hash(root, skip, ignore):
    out = {}
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root)
        if any(part in LOOP_IGNORE for part in rel.parts) or any(rel.as_posix().startswith(i + "/") for i in ignore):
            continue
        if f.is_file() and rel.as_posix() != skip:
            out[rel.as_posix()] = sha256_file(f)
    return out


def text_sha(run, path):
    for t in run["meta"].get("text", []):
        if Path(t["path"]).resolve() == path:
            return t["sha256"]
    return None


def rel_inside(path, root):
    path = Path(path).resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else None


def cmd_loop_start(a):
    d = load_cases(a.cases)
    errors, _ = lint_cases(d)
    if errors:
        die("fix the cases file first:\n  " + "\n  ".join(errors))
    if d.get("holdout"):
        die("loop-start takes the tuning cases; the holdout file goes in --holdout and runs once at the end")
    lock = lock_path(a.cases)
    if not lock.exists() or json.loads(lock.read_text())["sha256"] != sha256_file(a.cases):
        die(f"{a.cases} isn't locked, or changed since: `evals.py lock {a.cases}` first, so the tests can't move")
    workdir = Path(a.workdir).resolve()
    edit = (workdir / a.edit).resolve()
    if not edit.is_file() or not edit.is_relative_to(workdir):
        die(f"--edit {a.edit} must be a file inside --workdir")
    if a.holdout:
        h = Path(a.holdout).resolve()
        if not h.is_file():
            die(f"--holdout {a.holdout} doesn't exist")
        if h.is_relative_to(workdir):
            die(f"--holdout {a.holdout} is inside --workdir, so the editing agent could read it: move it outside")
        if load_cases(h).get("holdout") is not True:
            die(f'--holdout {a.holdout} needs "holdout": true at the top')
        if not lock_path(h).exists():
            die(f"lock the holdout set too: `evals.py lock {a.holdout}`")
    base = load_run(a.baseline)
    if base["meta"]["cases_sha256"] != sha256_file(a.cases):
        die(f"{a.baseline} ran different cases")
    if Path(base["meta"]["workdir"]).resolve() != workdir:
        die(f"{a.baseline} ran in {base['meta']['workdir']}, not --workdir")
    if text_sha(base, edit) != sha256_file(edit):
        die(f"{a.baseline} didn't test the current {a.edit}: run it with `--text {edit}` on the file as it is now")
    state = Path(a.state)
    if state.exists() and any(state.iterdir()):
        die(f"{state} already holds a loop; pick another --state")
    (state / "best").mkdir(parents=True)
    ignore = [r for r in (rel_inside(state, workdir), rel_inside(Path(a.baseline).parent, workdir)) if r]
    shutil.copy2(edit, state / "best" / edit.name)
    shutil.copy2(edit, state / f"round-00-{edit.name}")
    st = {"cases": str(Path(a.cases).resolve()), "cases_sha256": sha256_file(a.cases), "workdir": str(workdir),
          "edit": str(edit), "holdout": str(Path(a.holdout).resolve()) if a.holdout else None,
          "max_rounds": a.max_rounds, "target": a.target, "max_minutes": a.max_minutes, "ignore": ignore,
          "started": time.time(), "round": 0, "done": False, "tree": tree_hash(workdir, rel_inside(edit, workdir), ignore),
          "best": {"run": str(Path(a.baseline).resolve()), "median": base["median"], "total": base["total"], "round": 0}}
    (state / "state.json").write_text(json.dumps(st, indent=1))
    with open(state / "log.jsonl", "a") as f:
        f.write(json.dumps({"round": 0, "run": a.baseline, "median": base["median"], "total": base["total"],
                            "verdict": "baseline"}) + "\n")
    n, reps = len(d["cases"]), base["meta"]["reps"]
    print(f"loop started: baseline {base['median']}/{base['total']} ({base['median'] / base['total']:.0%}).")
    print(f"Only {rel_inside(edit, workdir)} may change; every other file in {workdir} is hashed and checked each round.")
    print(f"Stops at {a.max_rounds} rounds, {a.target:.0%} of checks passing, or {a.max_minutes} minutes.")
    print(f"Worst case: {a.max_rounds} rounds x {n} cases x {reps} reps = {a.max_rounds * n * reps} agent runs, plus one "
          "edit per round. Ask before starting if any of it calls a model.")
    print(f"Each round: edit only that file, `evals.py run ... --condition rN --text {edit}`, then "
          f"`evals.py loop-step {state} RUNS/rN`.")


def cmd_loop_step(a):
    state = Path(a.state)
    st = json.loads((state / "state.json").read_text())
    if st["done"]:
        die(f"this loop finished ({st['done']}). Run the hidden cases once on the result, then start a new loop to go on")
    if sha256_file(st["cases"]) != st["cases_sha256"]:
        die("the cases file changed during the loop: undo that change; the tests stay locked until the loop ends")
    run = load_run(a.run)
    if run["meta"].get("holdout"):
        die("that's a holdout run: the loop scores tuning runs only")
    if run["meta"]["cases_sha256"] != st["cases_sha256"] or Path(run["meta"]["workdir"]).resolve() != Path(st["workdir"]):
        die(f"{a.run} didn't run the loop's cases in the loop's workdir")
    edit, workdir = Path(st["edit"]), Path(st["workdir"])
    seen = text_sha(run, edit)
    if seen is None:
        die(f"{a.run} doesn't record {edit.name}: run it with `--text {edit}`")
    if seen != sha256_file(edit):
        die(f"{edit.name} changed after {a.run} ran, so that score isn't for this version: run it again")
    ignore = st["ignore"] + [r for r in [rel_inside(Path(a.run).parent, workdir)] if r]
    now = tree_hash(workdir, rel_inside(edit, workdir), ignore)
    then = {k: v for k, v in st["tree"].items() if not any(k.startswith(i + "/") for i in ignore)}
    moved = sorted(k for k in set(now) | set(then) if now.get(k) != then.get(k))
    if moved:
        print(f"error: files other than {edit.name} changed: " + ", ".join(moved[:10]) + (" ..." if len(moved) > 10 else ""))
        print("The tests, grader and data stay locked during the loop. Undo those changes (git checkout/stash), then "
              "rerun this round.")
        sys.exit(1)
    st["round"] += 1
    r, best = st["round"], st["best"]
    prev = best["median"]
    shutil.copy2(edit, state / f"round-{r:02d}-{edit.name}")
    if run["median"] > best["median"]:
        shutil.copy2(edit, state / "best" / edit.name)
        st["best"] = {"run": str(Path(a.run).resolve()), "median": run["median"], "total": run["total"], "round": r}
        verdict = "kept"
    else:
        shutil.copy2(state / "best" / edit.name, edit)
        verdict = "reverted"
    best = st["best"]
    rate = best["median"] / best["total"]
    with open(state / "log.jsonl", "a") as f:
        f.write(json.dumps({"round": r, "run": a.run, "median": run["median"], "total": run["total"],
                            "verdict": verdict, "best": best["median"]}) + "\n")
    print(f"round {r}/{st['max_rounds']}: median {run['median']}/{run['total']} vs best {prev} -> {verdict}"
          + (f" (round {best['round']}'s version is back in place)" if verdict == "reverted" else ""))
    minutes = (time.time() - st["started"]) / 60
    stop = ("target reached" if rate >= st["target"] else "round limit" if r >= st["max_rounds"]
            else "time limit" if minutes >= st["max_minutes"] else None)
    if stop:
        st["done"] = stop
        print(f"\nstopped: {stop}. Best is round {best['round']}, {best['median']}/{best['total']} ({rate:.0%}), now in {edit}.")
        print(f"Diff it against round-00-{edit.name} in {state} and read three outputs yourself: a high score can hide work "
              "a person wouldn't accept.")
        if st["holdout"]:
            print(f"Then run the hidden cases once on this version: evals.py run {st['holdout']} --condition final "
                  f"--out ../hidden-runs ... (results outside the workdir)")
        else:
            print("No holdout set was given, so the score is on the cases the loop tuned against; expect it to be optimistic.")
    else:
        print(f"best so far {best['median']}/{best['total']} ({rate:.0%}). Next: edit only {edit.name}, run as r{r + 1}, loop-step again.")
    (state / "state.json").write_text(json.dumps(st, indent=1))


# ---------- opened ----------

def tool_paths(event):
    found = []
    msg = event.get("message") if isinstance(event, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            inp = block.get("input") or {}
            name = block.get("name", "")
            for k in ("file_path", "path", "notebook_path"):
                if isinstance(inp.get(k), str):
                    found.append((name, inp[k]))
            if name == "Skill" and isinstance(inp.get("skill") or inp.get("name"), str):
                found.append(("Skill", "skill:" + (inp.get("skill") or inp.get("name"))))
            if name == "Bash" and isinstance(inp.get("command"), str):
                found.append(("Bash", "bash:" + inp["command"]))
    return found


def cmd_opened(a):
    run_dir = Path(a.run)
    transcripts = sorted(run_dir.glob("*/rep*/transcript.jsonl"))
    if not transcripts:
        die("no transcript.jsonl files: run with a runner that prints stream-json, e.g. "
            "\"claude -p --output-format stream-json --verbose\"")
    workdir = Path(json.loads((run_dir / "meta.json").read_text())["workdir"]) if (run_dir / "meta.json").exists() else None
    rels = []
    for t in text_set(a.text):
        f = Path(t["path"]).resolve()
        rels.append(f.relative_to(workdir).as_posix() if workdir and f.is_relative_to(workdir) else Path(t["path"]).as_posix())
    hits = {r: 0 for r in rels}
    skills_used = {}
    for t in transcripts:
        seen = set()
        for line in t.read_text().splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            for _name, p in tool_paths(ev):
                if p.startswith("skill:"):
                    seen.add(p)
                    continue
                for rel in rels:  # paths in a replicate live in a temp copy, so match on the repo-relative tail
                    if p.startswith("bash:"):
                        if rel in p:
                            seen.add(rel)
                    elif p == rel or p.endswith("/" + rel):
                        seen.add(rel)
        for s in seen:
            if s.startswith("skill:"):
                skills_used[s[6:]] = skills_used.get(s[6:], 0) + 1
            else:
                hits[s] += 1
    n = len(transcripts)
    print(f"{n} transcripts read\n")
    for f, c in sorted(hits.items(), key=lambda x: (-x[1], x[0])):
        print(f"{c:3}/{n}  {f}" + ("   never opened" if c == 0 else ""))
    if skills_used:
        print("\nskills invoked: " + ", ".join(f"{k} ({v}/{n})" for k, v in sorted(skills_used.items())))
    print("\nAlways-loaded files (CLAUDE.md and its @imports, skill descriptions) are in context whether or not "
          "they're opened; this shows which on-demand files earned a read.")


# ---------- inventory ----------

AGENT_FILES = ["CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".cursorrules", ".windsurfrules",
               ".github/copilot-instructions.md"]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}


def frontmatter_description(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return ""
    d = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", m.group(1), re.M)
    return re.sub(r"\s+", " ", d.group(1)).strip(" >|\"'") if d else ""


def imports(path, root, seen=None):
    seen = seen if seen is not None else set()
    out = []
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return out
    for m in re.finditer(r"(?:^|\s)@([~\w./-]+\.\w+)", text):
        p = Path(os.path.expanduser(m.group(1)))
        p = p if p.is_absolute() else (path.parent / p)
        p = p.resolve()
        if p in seen or not p.is_file():
            continue
        seen.add(p)
        out.append(p)
        out += imports(p, root, seen)
    return out


def inventory(root, extra=(), exclude=()):
    root = Path(root).resolve()
    rows = []

    def skipped(p):
        rel = p.relative_to(root).as_posix()
        return any(part in SKIP_DIRS for part in p.relative_to(root).parts) or any(fnmatch.fnmatch(rel, g) for g in exclude)

    def add(p, kind, loads, always_bytes=None):
        if skipped(p):
            return
        text = p.read_text(errors="ignore")
        rows.append({"path": p.relative_to(root).as_posix(), "kind": kind, "loads": loads, "bytes": p.stat().st_size,
                     "always_bytes": always_bytes if always_bytes is not None else
                     (p.stat().st_size if loads.startswith("always") else 0),
                     "imperatives": sum(1 for l in text.splitlines() if IMPERATIVE.search(l))})

    seen = set()
    for name in AGENT_FILES:
        for p in sorted(root.rglob(Path(name).name)):
            if p.is_file() and p.relative_to(root).as_posix().endswith(name) and p not in seen and not skipped(p):
                seen.add(p)
                at_root = p.parent == root or name.startswith(".github")
                add(p, "instructions", "always" if at_root else "when working in that folder")
                if p.name.startswith("CLAUDE"):
                    for imp in imports(p, root):
                        if imp.is_relative_to(root) and imp not in seen:
                            seen.add(imp)
                            add(imp, "imported", "always (via @import)")
    for pattern, kind in ((".cursor/rules/**/*", "cursor rule"), ("**/.claude/commands/*.md", "command"),
                          ("**/commands/*.md", "command")):
        for p in sorted(root.glob(pattern)):
            if p.is_file() and p not in seen and not skipped(p):
                seen.add(p)
                add(p, kind, "on demand")
    for p in sorted(root.rglob("SKILL.md")):
        if p in seen or skipped(p):
            continue
        seen.add(p)
        desc = frontmatter_description(p.read_text(errors="ignore"))
        add(p, "skill", "description always (if installed)", len(desc.encode()))
        for ref in sorted(p.parent.rglob("*.md")):
            if ref != p and ref not in seen and not skipped(ref):
                seen.add(ref)
                add(ref, "skill reference", "on demand")
    for p in sorted(root.rglob("*.md")):
        if p in seen or skipped(p) or p.parent.name not in ("agents",):
            continue
        desc = frontmatter_description(p.read_text(errors="ignore"))
        if desc:
            seen.add(p)
            add(p, "subagent", "description always (if installed)", len(desc.encode()))
    for g in extra:
        for p in sorted(root.glob(g)):
            if p.is_file() and p not in seen and not skipped(p):
                seen.add(p)
                add(p, "doc", "only if opened")
    return rows


def cmd_inventory(a):
    rows = inventory(a.repo, a.include, a.exclude)
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    if not rows:
        print("no agent-facing text found")
        return
    always = sum(r["always_bytes"] for r in rows if r["loads"].startswith(("always", "description")))
    total = sum(r["bytes"] for r in rows)
    print(f"{len(rows)} agent-facing files, {total:,} bytes (~{total // 4:,} tokens) in all; "
          f"~{always // 4:,} tokens load in every session before you type\n")
    print(f"{'bytes':>8} {'always':>7} {'rules':>5}  {'kind':16} {'loads':34} path")
    for r in sorted(rows, key=lambda r: (-r["always_bytes"], -r["bytes"]))[: a.top]:
        print(f"{r['bytes']:>8,} {r['always_bytes'] // 4:>6,}t {r['imperatives']:>5}  {r['kind']:16} {r['loads']:34} {r['path']}")
    if len(rows) > a.top:
        print(f"... {len(rows) - a.top} more (--top N or --json)")
    print("\n'always' is tokens loaded every session; 'rules' counts lines with must/never/always/should/avoid,"
          " the claims to sort into: restates code (delete), enforceable (make it a lint or test, then delete),"
          " or judgment (keep, short).")


# ---------- init ----------

def cmd_init(a):
    p = Path(a.cases)
    if p.exists():
        die(f"{p} exists; not overwriting")
    p.write_text(json.dumps(STARTER, indent=2) + "\n")
    print(f"wrote {p}: replace the example with real cases from runs you corrected, then `evals.py lint {p}`")


def cmd_lint(a):
    errors, warns = lint_cases(load_cases(a.cases))
    for e in errors:
        print("error", e)
    for w in warns:
        print("warn ", w)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


def cmd_lock(a):
    errors, _ = lint_cases(load_cases(a.cases))
    if errors:
        die("fix the cases file first:\n  " + "\n  ".join(errors))
    lp = lock_path(a.cases)
    if lp.exists():
        die(f"{lp} exists. A new lock starts a new round: delete it and rerun every condition")
    lp.write_text(json.dumps({"sha256": sha256_file(a.cases), "locked_at": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1) + "\n")
    print(f"locked {a.cases} -> {lp}. Commit both before the first run, so the rule is on record.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("cases"); s.set_defaults(fn=cmd_init)
    s = sub.add_parser("lint"); s.add_argument("cases"); s.set_defaults(fn=cmd_lint)
    s = sub.add_parser("lock"); s.add_argument("cases"); s.set_defaults(fn=cmd_lock)
    s = sub.add_parser("run")
    s.add_argument("cases"); s.add_argument("--condition", required=True); s.add_argument("--runner", required=True)
    s.add_argument("--workdir", required=True); s.add_argument("--text", nargs="*", default=[])
    s.add_argument("--reps", type=int, default=3); s.add_argument("--out", default="runs")
    s.add_argument("--timeout", type=int, default=900); s.add_argument("--approved", action="store_true")
    s.add_argument("--no-copy", action="store_true", help="run in --workdir itself instead of a fresh copy per replicate")
    s.add_argument("--keep", action="store_true", help="keep each replicate's copy of the workdir")
    s.set_defaults(fn=cmd_run)
    s = sub.add_parser("score"); s.add_argument("run"); s.add_argument("--why", action="store_true"); s.set_defaults(fn=cmd_score)
    s = sub.add_parser("compare"); s.add_argument("runs", nargs="+"); s.add_argument("--cases")
    s.add_argument("--mode", choices=["prune", "before-after"], default="prune")
    s.add_argument("--beats-by", type=float, default=2); s.add_argument("--json")
    s.add_argument("--max-token-increase", type=float, default=0.25,
                   help="before-after: on a tied score, revert if tokens rose more than this share (default 0.25); "
                        "a prune_rule.max_token_increase_on_tie in the cases file wins")
    s.set_defaults(fn=cmd_compare)
    s = sub.add_parser("blind"); s.add_argument("runs", nargs="+"); s.add_argument("--out", required=True)
    s.add_argument("--key", required=True); s.add_argument("--strip", nargs="*"); s.add_argument("--seed", type=int)
    s.add_argument("--human", type=int, default=0, help="also pick N labels for you to grade, to check the judge with `agree`")
    s.set_defaults(fn=cmd_blind)
    s = sub.add_parser("unblind"); s.add_argument("grades"); s.add_argument("--key", required=True); s.set_defaults(fn=cmd_unblind)
    s = sub.add_parser("agree"); s.add_argument("judge"); s.add_argument("human")
    s.add_argument("--pass-at", type=float, help="lowest score that counts as a pass, when grades are scores")
    s.add_argument("--min", type=float, default=0.8, help="agreement needed to trust the judge (this script's default, 0.8)")
    s.set_defaults(fn=cmd_agree)
    s = sub.add_parser("loop-start"); s.add_argument("cases"); s.add_argument("--workdir", required=True)
    s.add_argument("--edit", required=True, help="the one file the loop may change, relative to --workdir")
    s.add_argument("--baseline", required=True, help="a finished run of the starting version, with --text EDIT")
    s.add_argument("--holdout", help="the hidden cases file, kept outside --workdir")
    s.add_argument("--state", default="loop"); s.add_argument("--max-rounds", type=int, default=20)
    s.add_argument("--target", type=float, default=0.95); s.add_argument("--max-minutes", type=float, default=480)
    s.set_defaults(fn=cmd_loop_start)
    s = sub.add_parser("loop-step"); s.add_argument("state"); s.add_argument("run"); s.set_defaults(fn=cmd_loop_step)
    s = sub.add_parser("opened"); s.add_argument("run"); s.add_argument("--text", nargs="+", required=True); s.set_defaults(fn=cmd_opened)
    s = sub.add_parser("inventory"); s.add_argument("repo"); s.add_argument("--json", action="store_true")
    s.add_argument("--include", nargs="*", default=[], help="extra globs, e.g. 'docs/**/*.md'")
    s.add_argument("--exclude", nargs="*", default=[], help="globs to skip, e.g. 'sources/*'")
    s.add_argument("--top", type=int, default=25); s.set_defaults(fn=cmd_inventory)
    a = ap.parse_args(argv)
    if getattr(a, "reps", 1) < 1:
        die("--reps must be at least 1")
    a.fn(a)


if __name__ == "__main__":
    main()
