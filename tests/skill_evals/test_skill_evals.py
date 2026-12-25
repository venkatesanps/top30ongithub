"""Tests for skill-evals (plugins/top30-agents/skills/skill-evals/scripts/evals.py) with a stand-in
runner, so no model is called: lint, the lock that pre-registers cases and the prune rule, the
--approved guard for model runners, fresh copies per replicate, stream-json parsing, score,
compare in prune and before-after modes, blind/unblind, opened and inventory; hard-case lint, the
hidden holdout set, judge agreement, and the locked improve loop (loop-start / loop-step).

python3 tests/skill_evals/test_skill_evals.py   (no dependencies, no network)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
E = ROOT / "plugins/top30-agents/skills/skill-evals/scripts/evals.py"

FAKE = r'''
import json, os, sys
prompt = sys.stdin.read()
rules = open("AGENTS.md").read() if os.path.exists("AGENTS.md") else ""
rep = int(os.environ["EVAL_REP"])
open("left-behind.txt", "a").write("x")           # must not leak into the next replicate
leaked = os.path.getsize("left-behind.txt") > 1
text = "Shipped the loader."
if "Next week" in rules:
    text += " Next week: tests."
if rep == 2 and "Next week" not in rules:
    text += " Revenue about $5k."
if leaked:
    text += " LEAKED"
if "verbose" in rules:
    text += " word" * 30
reads = [{"type": "tool_use", "name": "Read", "input": {"file_path": os.getcwd() + "/AGENTS.md"}}] if rules else []
reads.append({"type": "tool_use", "name": "Skill", "input": {"skill": "weekly-status"}})
events = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"content": reads}},
          {"type": "result", "result": text, "num_turns": 2 + ("verbose" in rules),
           "usage": {"input_tokens": 100 + 10 * len(rules), "output_tokens": 50}}]
print("\n".join(json.dumps(e) for e in events))
'''

CASES = {
    "skill": "weekly-status",
    "prune_rule": {"keep_larger_if_median_beats_by": 2},
    "cases": [
        {"id": "next-steps", "source": "corrected 2026-12-01", "prompt": "Write the status email.",
         "checks": [{"type": "contains", "text": "next week", "why": "ends with next steps"},
                    {"type": "not_regex", "pattern": "\\babout \\$?\\d", "why": "never estimate"},
                    {"type": "not_contains", "text": "LEAKED", "why": "replicates are isolated"}]},
        {"id": "short", "source": "corrected 2026-12-02", "prompt": "Short version.",
         "checks": [{"type": "max_words", "n": 20, "why": "phone readers"},
                    {"type": "command", "run": "grep -q loader", "why": "names the work"}]},
    ],
}


def run(*args, cwd=None, ok=True):
    r = subprocess.run([sys.executable, str(E), *map(str, args)], capture_output=True, text=True, cwd=cwd,
                       stdin=subprocess.DEVNULL, timeout=120)
    if ok and r.returncode != 0:
        raise AssertionError(f"evals.py {' '.join(map(str, args))} failed:\n{r.stdout}\n{r.stderr}")
    return r


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "fake.py").write_text(FAKE)
        runner = f"{sys.executable} {t / 'fake.py'}"
        for name, rules in (("full", "Always end with a Next week line.\n"), ("min", "")):
            (t / name).mkdir()
            if rules:
                (t / name / "AGENTS.md").write_text(rules)
            else:
                (t / name / "README.md").write_text("x\n")
        cases = t / "cases.json"

        r = run("init", t / "starter.json")
        check((t / "starter.json").exists() and run("lint", t / "starter.json").returncode == 0, "init writes a starter that lints")
        check(run("init", t / "starter.json", ok=False).returncode == 2, "init never overwrites")

        bad = json.loads(json.dumps(CASES))
        del bad["prune_rule"]
        bad["cases"][0]["checks"].append({"type": "regex", "pattern": "("})
        bad["cases"][1]["id"] = "next-steps"
        (t / "bad.json").write_text(json.dumps(bad))
        r = run("lint", t / "bad.json", ok=False)
        check(r.returncode == 1 and "prune_rule missing" in r.stdout and "bad pattern" in r.stdout
              and "duplicate id" in r.stdout, "lint catches a missing prune rule, a bad regex and a duplicate id")

        cases.write_text(json.dumps(CASES))
        r = run("run", cases, "--condition", "A", "--runner", runner, "--workdir", t / "full", ok=False)
        check(r.returncode == 2 and "lock" in r.stderr, "run refuses before the cases are locked")
        run("lock", cases)
        check(run("lock", cases, ok=False).returncode == 2, "lock refuses to re-lock silently")
        r = run("run", cases, "--condition", "A", "--runner", "claude -p", "--workdir", t / "full", ok=False)
        check(r.returncode == 3 and "--approved" in r.stderr and "6 runs" in r.stderr,
              "a model runner is refused without --approved, with the run count")

        run("run", cases, "--condition", "full", "--runner", runner, "--workdir", t / "full",
            "--text", t / "full" / "AGENTS.md", "--out", t / "runs")
        run("run", cases, "--condition", "min", "--runner", runner, "--workdir", t / "min", "--out", t / "runs")
        check(not (t / "full" / "left-behind.txt").exists(), "replicates run in copies, never in --workdir")
        out1 = (t / "runs/full/next-steps/rep1/output.txt").read_text()
        check(out1.startswith("Shipped") and "LEAKED" not in out1, "stream-json result text is extracted")
        check((t / "runs/full/next-steps/rep1/transcript.jsonl").exists(), "the transcript is kept for `opened`")
        meta = json.loads((t / "runs/full/meta.json").read_text())
        check(meta["text_bytes"] == len("Always end with a Next week line.\n") and meta["reps"] == 3,
              "meta records the text under test and the replicates")
        r = run("run", cases, "--condition", "full", "--runner", runner, "--workdir", t / "full", "--out", t / "runs", ok=False)
        check(r.returncode == 2 and "already has results" in r.stderr, "run won't overwrite earlier results")

        r = run("score", t / "runs/min", "--why")
        check("varies between runs" in r.stdout and "ends with next steps" in r.stdout, "score flags varying cases and shows why")
        check("points per replicate: [4, 3, 4] of 5; median 4" in r.stdout, "min scores 4, 3, 4")
        r = run("score", t / "runs/full")
        check("points per replicate: [5, 5, 5] of 5; median 5" in r.stdout, "full scores 5 every replicate")

        r = run("compare", t / "runs/full", t / "runs/min", "--cases", cases)
        check("+1 < 2, drop the extra text" in r.stdout and "verdict: keep min" in r.stdout,
              "prune mode drops the larger text when it beats by less than the locked margin")
        check("full vs min: helped next-steps; hurt none" in r.stdout, "compare says which cases the extra text helped")
        loose = json.loads(json.dumps(CASES))
        loose["prune_rule"]["keep_larger_if_median_beats_by"] = 1
        (t / "loose.json").write_text(json.dumps(loose))
        r = run("compare", t / "runs/full", t / "runs/min", "--cases", t / "loose.json", ok=False)
        check(r.returncode == 2 and "changed since these runs" in r.stderr, "compare refuses a rule edited after the runs")
        r = run("compare", t / "runs/full", t / "runs/min", "--beats-by", "1")
        check("beats min by 1: keep full" in r.stdout and "verdict: keep full" in r.stdout, "at the margin the larger set is kept")
        r = run("compare", t / "runs/full", t / "runs/min", "--mode", "before-after", "--json", t / "v.json")
        check("verdict: revert to full" in r.stdout and json.loads((t / "v.json").read_text())["verdict"]["keep"] == "full",
              "before-after reverts when the after run is worse")

        key = t / "key.json"
        r = run("blind", t / "runs/full", t / "runs/min", "--out", t / "blind", "--key", key, "--seed", "7")
        outs = sorted((t / "blind").rglob("x*.txt"))
        check(len(outs) == 12 and key.exists(), "blind writes 12 shuffled outputs and a key outside the folder")
        check(not any("full" in p.read_text() or "min" == p.read_text() for p in outs), "condition names are scrubbed")
        check(run("blind", t / "runs/full", "--out", t / "b2", "--key", t / "b2" / "k.json", ok=False).returncode == 2,
              "blind refuses a key inside the judged folder")
        k = json.loads(key.read_text())
        grades = {label: (2 if v["condition"] == "full" else 1) for label, v in k.items()}
        (t / "g.json").write_text(json.dumps(grades))
        r = run("unblind", t / "g.json", "--key", key)
        check("full" in r.stdout and "median 4.0" in r.stdout and "median 2.0" in r.stdout, "unblind totals judge points per condition")
        grades[next(iter(grades))] = None
        (t / "g2.json").write_text(json.dumps(grades))
        check(run("unblind", t / "g2.json", "--key", key, ok=False).returncode == 2, "unblind refuses missing grades")

        r = run("opened", t / "runs/full", "--text", "AGENTS.md", cwd=t / "full")
        check("6/6  AGENTS.md" in r.stdout and "weekly-status (6/6)" in r.stdout, "opened counts reads and skill calls")
        (t / "min" / "docs").mkdir()
        (t / "min" / "docs" / "arch.md").write_text("never read\n")
        r = run("opened", t / "runs/min", "--text", "docs/arch.md", cwd=t / "min", ok=False)
        check("no transcript" in r.stderr or "never opened" in r.stdout, "opened reports a file no replicate read")

        many = json.loads(json.dumps(CASES))
        many["cases"] = [dict(CASES["cases"][0], id=f"c{i}") for i in range(6)]
        (t / "many.json").write_text(json.dumps(many))
        check('0 of 6 cases marked "hard"' in run("lint", t / "many.json").stdout, "lint wants about a third of cases marked hard")
        for c in many["cases"][:2]:
            c["hard"] = True
        (t / "many.json").write_text(json.dumps(many))
        check("marked" not in run("lint", t / "many.json").stdout, "two hard cases of six is enough")

        hold = json.loads(json.dumps(CASES))
        hold["holdout"] = True
        (t / "full" / "hidden.json").write_text(json.dumps(hold))
        run("lock", t / "full" / "hidden.json")
        r = run("run", t / "full" / "hidden.json", "--condition", "h0", "--runner", runner, "--workdir", t / "full",
                "--out", t / "hruns", ok=False)
        check(r.returncode == 2 and "inside --workdir" in r.stderr, "a holdout file inside the workdir is refused")
        hidden = t / "hidden.json"
        hidden.write_text(json.dumps(hold))
        (t / "full" / "hidden.json").unlink()
        (t / "full" / "hidden.lock").unlink()
        run("lock", hidden)
        r = run("run", hidden, "--condition", "start", "--runner", runner, "--workdir", t / "full", "--reps", "1",
                "--out", t / "full" / "hruns", ok=False)
        check(r.returncode == 2 and "--out" in r.stderr and "inside --workdir" in r.stderr,
              "holdout results inside the workdir are refused (their grade files hold the hidden checks)")
        for cond in ("start", "final"):
            r = run("run", hidden, "--condition", cond, "--runner", runner, "--workdir", t / "full", "--reps", "1",
                    "--out", t / "hruns")
        check("0 left for these hidden cases" in r.stdout, "each holdout run is counted")
        r = run("run", hidden, "--condition", "peek", "--runner", runner, "--workdir", t / "full", "--reps", "1",
                "--out", t / "hruns", ok=False)
        check(r.returncode == 4 and "already run 2 times" in r.stderr, "a third holdout run under one lock is refused")
        r = run("compare", t / "hruns/final", t / "runs/full", ok=False)
        check(r.returncode == 2 and "holdout" in r.stderr, "compare won't mix holdout and tuning runs")

        r = run("blind", t / "runs/full", t / "runs/min", "--out", t / "blind3", "--key", t / "key3.json", "--seed", "3",
                "--human", "10")
        check(not (t / "blind3/HUMAN.template.json").exists(), "your grading sheet is kept out of the judged folder")
        human_t = json.loads((t / "HUMAN.template.json").read_text())
        check(len(human_t) == 10 and set(human_t) <= set(json.loads((t / "key3.json").read_text())),
              "blind --human picks 10 labels for you to grade")
        labels = sorted(json.loads((t / "key3.json").read_text()))
        judge = {k: (i % 3 != 0) for i, k in enumerate(labels)}
        (t / "judge.json").write_text(json.dumps(judge))
        mine = {k: judge[k] for k in labels[:10]}
        (t / "mine.json").write_text(json.dumps(mine))
        r = run("agree", t / "judge.json", t / "mine.json")
        check(r.returncode == 0 and "agree on 10 (100%)" in r.stdout and "use it for this rubric" in r.stdout,
              "agree trusts a judge that matches you on 10 mixed grades")
        mine[labels[1]] = False
        mine[labels[2]] = False
        mine[labels[4]] = False
        (t / "mine.json").write_text(json.dumps(mine))
        r = run("agree", t / "judge.json", t / "mine.json", ok=False)
        check(r.returncode == 1 and "judge passed, you failed (3)" in r.stdout and "70% is under --min 80%" in r.stdout,
              "agree lists where the judge was too lenient and refuses under the threshold")
        (t / "judge2.json").write_text(json.dumps({k: True for k in labels}))
        (t / "mine2.json").write_text(json.dumps({k: True for k in labels[:10]}))
        r = run("agree", t / "judge2.json", t / "mine2.json", ok=False)
        check(r.returncode == 1 and "passed every output" in r.stdout, "a judge that never fails anything isn't trusted")
        (t / "mine3.json").write_text(json.dumps({k: 4 for k in labels[:3]}))
        r = run("agree", t / "judge.json", t / "mine3.json", ok=False)
        check(r.returncode == 2 or "--pass-at" in r.stderr, "score grades need --pass-at")
        (t / "judge4.json").write_text(json.dumps({k: (5 if judge[k] else 2) for k in labels}))
        (t / "mine4.json").write_text(json.dumps({k: (4 if judge[k] else 1) for k in labels[:6]}))
        r = run("agree", t / "judge4.json", t / "mine4.json", "--pass-at", "3", ok=False)
        check("agree on 6 (100%)" in r.stdout and "only 6 graded by you" in r.stdout and r.returncode == 1,
              "--pass-at turns scores into pass/fail, and fewer than 10 is flagged")

        lw = t / "lwork"
        (lw / "evals").mkdir(parents=True)
        (lw / "AGENTS.md").write_text("Be brief.\n")
        (lw / "evals/grader.sh").write_text("exit 0\n")
        lruns = lw / "evals" / "runs"
        agents = lw / "AGENTS.md"

        def lrun(cond):
            return run("run", cases, "--condition", cond, "--runner", runner, "--workdir", lw, "--text", agents,
                       "--out", lruns)

        lrun("r0")
        r = run("loop-start", cases, "--workdir", lw, "--edit", "AGENTS.md", "--baseline", lruns / "r0",
                "--holdout", lw / "nope.json", "--state", t / "loop", ok=False)
        check(r.returncode == 2 and "doesn't exist" in r.stderr, "loop-start checks the holdout file")
        r = run("loop-start", cases, "--workdir", lw, "--edit", "AGENTS.md", "--baseline", lruns / "r0",
                "--holdout", hidden, "--state", t / "loop", "--max-rounds", "5")
        check("baseline 4/5" in r.stdout and "5 rounds x 2 cases x 3 reps = 30 agent runs" in r.stdout,
              "loop-start records the baseline and states the worst-case run count")
        agents.write_text("Be brief. Be verbose.\n")
        lrun("r1")
        r = run("loop-step", t / "loop", lruns / "r1")
        check("-> reverted" in r.stdout and agents.read_text() == "Be brief.\n", "a worse round is reverted to the best version")
        lrun("r2")
        (lw / "evals/grader.sh").write_text("exit 1\n")
        r = run("loop-step", t / "loop", lruns / "r2", ok=False)
        check(r.returncode == 1 and "evals/grader.sh" in r.stdout,
              "loop-step fails when another file changed, even one beside the runs folder")
        (lw / "evals/grader.sh").write_text("exit 0\n")
        agents.write_text("Be brief. End with Next week.\n")
        r = run("loop-step", t / "loop", lruns / "r2", ok=False)
        check(r.returncode == 2 and "changed after" in r.stderr, "a run of an older version can't be scored for the new one")
        lrun("r3")
        r = run("loop-step", t / "loop", lruns / "r3")
        check("-> kept" in r.stdout and "stopped: target reached" in r.stdout and "Next week" in agents.read_text()
              and str(hidden) in r.stdout, "a better round is kept, the loop stops at the target and points to the holdout")
        check(len(list((t / "loop").glob("round-*-AGENTS.md"))) == 3, "every version tried is saved for review")
        r = run("loop-step", t / "loop", lruns / "r3", ok=False)
        check(r.returncode == 2 and "finished" in r.stderr, "a finished loop takes no more rounds")

        r = run("score", t / "runs/full")
        check("tokens per replicate (all cases): [980, 980, 980]; median 980" in r.stdout
              and "turns per replicate (all cases): [4, 4, 4]" in r.stdout, "score totals tokens and turns from stream-json")
        r = run("run", cases, "--condition", "x", "--runner", runner, "--workdir", t / "full", "--reps", "1", "--out", t / "xruns")
        check("490 tokens, 2 turns" in r.stdout, "run prints tokens and turns per replicate")
        for name, pad in (("bloat", "Context: " + "x" * 300 + "\n"), ("tidy", "OK\n")):
            (t / name).mkdir()
            (t / name / "AGENTS.md").write_text("Always end with a Next week line.\n" + pad)
            run("run", cases, "--condition", name, "--runner", runner, "--workdir", t / name, "--out", t / "runs")
        r = run("compare", t / "runs/full", t / "runs/bloat", "--mode", "before-after", "--cases", cases,
                "--json", t / "vb.json")
        check("median tokens (all cases)" in r.stdout and "median turns (all cases)" in r.stdout,
              "the scorecard shows tokens and turns")
        check("same score but" in r.stdout and "more tokens" in r.stdout and "verdict: revert to full" in r.stdout
              and json.loads((t / "vb.json").read_text())["verdict"]["costlier_on_tie"],
              "a tie that costs far more tokens is reverted")
        r = run("compare", t / "runs/full", t / "runs/tidy", "--mode", "before-after", "--cases", cases)
        check("verdict: keep tidy" in r.stdout and "(+6%)" in r.stdout, "a tie with a small token rise is kept, with the change shown")
        r = run("compare", t / "runs/full", t / "runs/bloat", "--mode", "before-after", "--max-token-increase", "9")
        check("verdict: keep bloat" in r.stdout, "--max-token-increase sets the limit when the cases file doesn't")

        repo = t / "repo"
        (repo / ".claude/skills/demo").mkdir(parents=True)
        (repo / "docs").mkdir()
        (repo / "CLAUDE.md").write_text("@AGENTS.md\nYou must run tests.\n")
        (repo / "AGENTS.md").write_text("Always use uv.\nNever push to main.\n")
        (repo / ".claude/skills/demo/SKILL.md").write_text("---\nname: demo\ndescription: Demo skill for tests.\n---\nbody\n")
        (repo / "docs/spec.md").write_text("spec\n")
        r = run("inventory", repo, "--json")
        rows = {x["path"]: x for x in json.loads(r.stdout)}
        check(rows["CLAUDE.md"]["loads"] == "always" and rows["AGENTS.md"]["loads"].startswith("always"),
              "inventory follows CLAUDE.md @imports as always loaded")
        check(rows["AGENTS.md"]["imperatives"] == 2, "inventory counts rule-like lines")
        check(rows[".claude/skills/demo/SKILL.md"]["always_bytes"] == len("Demo skill for tests."),
              "only a skill's description counts as always loaded")
        check("docs/spec.md" not in rows and "docs/spec.md" in {x["path"] for x in json.loads(
            run("inventory", repo, "--json", "--include", "docs/*.md").stdout)}, "docs are listed only with --include")

    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
