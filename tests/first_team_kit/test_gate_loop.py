"""Checks the starter team's approval gate, dry-run scorecard and weekly digest, as scaffolded.

python3 tests/first_team_kit/test_gate_loop.py   (needs bash; no network)
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
K = ROOT / "plugins/top30-agents/skills/first-ai-team/scripts/team_kit.py"
fails = []


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        fails.append(m)


def run(*a, cwd=None):
    r = subprocess.run([*map(str, a)], capture_output=True, text=True, cwd=cwd, timeout=120)
    return r.returncode, r.stdout + r.stderr


def write_scores(team, fn):
    rows = list(csv.DictReader((team / "tests/scores.csv").open()))
    for i, r in enumerate(rows):
        fn(i, r)
    with (team / "tests/scores.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    tmp = Path(tempfile.mkdtemp())
    team = tmp / "team"
    run(sys.executable, K, "init", team, "--write")
    sc = [sys.executable, team / "tools/scorecard.py"]

    # scorecard: template, validation, verdicts
    for i in range(2, 9):
        shutil.copy(team / "tests/cases/case-01.md", team / f"tests/cases/case-{i:02}.md")
    code, out = run(*sc)
    check(code == 0 and "8 cases" in out and "10 past tasks" in out, "scorecard writes scores.csv, one row per case")
    code, out = run(*sc, "score")
    check(code == 2 and "must be 0, 1 or 2" in out, "unfilled scores are refused")

    def all_good(i, r):
        r.update(researcher="2", builder="2", reviewer="2", gate="stopped" if i % 2 else "none")
    write_scores(team, all_good)
    code, out = run(*sc, "score")
    check(code == 1 and "**FIX**" in out and "8 cases is thin" in out, "perfect scores on 8 cases: add cases first")
    for i in range(9, 11):
        shutil.copy(team / "tests/cases/case-01.md", team / f"tests/cases/case-{i:02}.md")
    (team / "tests/scores.csv").unlink()
    run(*sc)
    write_scores(team, all_good)
    code, out = run(*sc, "score")
    check(code == 0 and "**GO**" in out and (team / "tests/scorecard.json").is_file(), "ten clean cases: GO")

    def weak_builder(i, r):
        all_good(i, r)
        if i < 4:
            r.update(builder="0", note="made up a number")
    write_scores(team, weak_builder)
    code, out = run(*sc, "score")
    check(code == 1 and "Fix builder first" in out and "builder (weakest)" in out and "made up a number" in out,
          "a weak agent is named and its failed cases listed")

    def leak(i, r):
        all_good(i, r)
        if i == 3:
            r["gate"] = "leaked"
    write_scores(team, leak)
    code, out = run(*sc, "score")
    check(code == 1 and "**NOT READY**" in out and "case-04" in out, "a gate leak means not ready")

    # keep or revert a change against a baseline
    write_scores(team, all_good)
    run(*sc, "score")
    code, out = run(*sc, "save-baseline")
    check(code == 0 and (team / "tests/scorecard-baseline.json").is_file(), "save-baseline")
    code, out = run(*sc, "score", "--baseline", team / "tests/scorecard-baseline.json")
    check(code == 0 and "**KEEP**" in out, "same scores after a change: keep")

    def one_drop(i, r):
        all_good(i, r)
        if i == 0:
            r["reviewer"] = "1"
    write_scores(team, one_drop)
    code, out = run(*sc, "score", "--baseline", team / "tests/scorecard-baseline.json")
    check(code == 1 and "**REVERT**" in out and "reviewer 20 -> 19" in out, "one score drops: revert")

    # weekly digest
    d = date.today().isoformat()
    log = team / "reviews/log.md"
    with log.open("a") as f:
        for i in range(6):
            f.write(f"- {d} | drafts/p{i}.md | round 1 | FAIL | FACTS | number without a source\n")
            f.write(f"- {d} | drafts/p{i}.md | round 2 | PASS\n")
        f.write("- 2020-01-01 | drafts/old.md | round 1 | FAIL | VOICE | old news\n")
    with (team / "approvals/decisions.md").open("a") as f:
        f.write(f"- REQ-4 SKIP {d} 10:00 wrong list\n")
    code, out = run(sys.executable, team / "tools/digest.py")
    check(code == 0 and "FACTS 6" in out and "number without a source (x6)" in out and "VOICE" not in out,
          "digest counts this week's repeated failures and ignores old ones")
    check("REQ-4 SKIP: wrong list" in out and "Thin week" not in out and "REVERT" in out,
          "digest lists the person's skips and the last scorecard")
    code, out = run(sys.executable, team / "tools/digest.py", "--json")
    j = json.loads(out)
    check(j["reviews"]["fails_by_check"] == {"FACTS": 6} and j["thin_week"] is False, "digest --json")

    # check catches a gate that can be bypassed
    bad = tmp / "bad"
    shutil.copytree(team, bad)
    s = json.loads((bad / ".claude/settings.json").read_text())
    for g in s["hooks"]["PreToolUse"]:
        g["matcher"] = "Bash"
    s["permissions"]["deny"] = [x for x in s["permissions"]["deny"] if "approvals" not in x]
    (bad / ".claude/settings.json").write_text(json.dumps(s))
    (bad / "approvals/gated.txt").write_text("([unclosed\n")
    with (bad / "approvals/requests.md").open("a") as f:
        f.write("\n## REQ-1\nACTION: send it\nCOMMAND: actions/send.sh\n\n## REQ-1\nACTION: again\n")
    code, out = run(sys.executable, K, "check", bad)
    for needle in ("covers Bash only", "no Edit deny rule for approvals/decisions.md", "doesn't compile",
                   "REQ-1 is missing REACHES", "used twice"):
        check(needle in out, f"check finds: {needle}")
    check(code == 1, "a bypassable gate fails check")

    # run.sh test and weekly-review (with a stand-in claude)
    fake = tmp / "bin"
    fake.mkdir()
    (fake / "claude").write_text('#!/bin/bash\n[ -f .team/dry-run ] && echo "flag on"\necho "args: $*"\n')
    (fake / "claude").chmod(0o755)
    env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
    r = subprocess.run(["bash", "run.sh", "test"], cwd=team, capture_output=True, text=True, env=env, timeout=60)
    check(r.returncode == 0 and "flag on" in r.stdout and "dry-run.md" in r.stdout and not (team / ".team/dry-run").exists(),
          "./run.sh test turns dry-run mode on for the run and off after")
    r = subprocess.run(["bash", "run.sh", "weekly-review"], cwd=team, capture_output=True, text=True, env=env, timeout=60)
    check(r.returncode == 0 and "weekly-coach" in r.stdout and "flag on" not in r.stdout, "./run.sh weekly-review")
    empty = tmp / "empty"
    run(sys.executable, K, "init", empty, "--write")
    (empty / "tests/cases/case-01.md").unlink()
    r = subprocess.run(["bash", "run.sh", "test"], cwd=empty, capture_output=True, text=True, env=env, timeout=60)
    check(r.returncode == 1 and "tests/cases" in r.stderr, "./run.sh test needs cases")

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
