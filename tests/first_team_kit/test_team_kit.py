"""Checks first-ai-team's scaffold: init, check (clean and broken teams) and hook-test.

python3 tests/first_ai_team/test_team_kit.py   (needs bash; no network)
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
K = ROOT / "plugins/top30-agents/skills/first-ai-team/scripts/team_kit.py"


def run(*a):
    r = subprocess.run([sys.executable, str(K), *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    fails = []

    def check(c, m):
        if not c:
            fails.append(m)

    tmp = Path(tempfile.mkdtemp())
    team = tmp / "agent-team"
    code, out = run("init", team)
    check(code == 0 and not team.exists() and "create  .claude/hooks/stop.sh" in out, "init dry run writes nothing")
    code, out = run("init", team, "--write")
    want = [".claude/CLAUDE.md", ".claude/settings.json", ".claude/hooks/session-start.sh", ".claude/hooks/pre-tool-use.sh",
            ".claude/hooks/post-tool-use.sh", ".claude/hooks/stop.sh", ".claude/agents/planner.md",
            ".claude/agents/researcher.md", ".claude/agents/builder.md", ".claude/agents/reviewer.md",
            ".claude/agents/router.md", ".claude/skills/research/SKILL.md", ".claude/skills/writing/SKILL.md",
            ".claude/skills/design/SKILL.md", "playbooks/content.md", "playbooks/product.md", "playbooks/growth.md",
            "playbooks/checks.sh", "memory/MEMORY.md", "README.md", "run.sh", ".claude/hooks/gate.py",
            ".claude/agents/weekly-coach.md", "approvals/requests.md", "approvals/decisions.md", "approvals/gated.txt",
            "approve.sh", "playbooks/dry-run.md", "playbooks/weekly-review.md", "tests/cases/case-01.md",
            "tools/scorecard.py", "tools/digest.py", "reviews/log.md", "memory/voice.md", "memory/changes.md", ".gitignore",
            "playbooks/task.md", "reviews/numbers.md", ".claude/hooks/read-only-commands.txt"]
    check(all((team / w).is_file() for w in want), "init --write creates the full layout")
    (team / "README.md").write_text("mine\n")
    code, out = run("init", team, "--write")
    check((team / "README.md").read_text() == "mine\n" and "keep    README.md" in out, "init never overwrites")

    code, out = run("check", team, "--json")
    d = json.loads(out)
    check(code == 0 and d["errors"] == 0 and all(f["severity"] == "info" for f in d["findings"]),
          f"fresh team should have no errors or warnings: {d['findings']}")

    code, out = run("hook-test", team)
    check(code == 0 and "57/57 hook checks passed" in out, f"hook-test on fresh team: {out}")

    # every agent sets a valid effort; the stop drill passes on a fresh team
    efforts = {}
    for a in (team / ".claude/agents").glob("*.md"):
        fm = a.read_text().split("---")[1]
        efforts[a.stem] = next((l.split(":", 1)[1].strip() for l in fm.splitlines() if l.startswith("effort:")), None)
    check(all(e in {"low", "medium"} for e in efforts.values()) and efforts.get("researcher") == "low"
          and efforts.get("builder") == "medium", f"each starter agent sets low or medium effort: {efforts}")
    code, out = run("stop-drill", team)
    check(code == 0 and "30/30 drill checks passed" in out and "gets through" in out and "branch protection" in out,
          f"stop-drill on fresh team: {out}")

    # a team made with the older kit: weak gate list, reviewer with Bash and no read-only guard, bad effort, typo
    old = tmp / "old"
    shutil.copytree(team, old)
    gp = old / "approvals/gated.txt"
    gp.write_text(gp.read_text().replace(r"\bgit\b(\s+(-[cC]\s+\S+|--?[\w-]+(=\S+)?))*\s+push\b", r"\bgit\s+push\b"))
    gate = old / ".claude/hooks/gate.py"
    gate.write_text(gate.read_text().replace("    if agent and is_read_only(agent):\n        check_read_only(agent, tool, inp)\n",
                                             "").replace("check_read_only", "unused_guard"))
    pl = old / ".claude/agents/planner.md"
    pl.write_text(pl.read_text().replace("effort: medium", "effort: extreme"))
    rs = old / ".claude/agents/router.md"
    rs.write_text(rs.read_text().replace("effort: low", "effortLevel: low"))
    code, out = run("check", old, "--json")
    msgs = " | ".join(f["message"] for f in json.loads(out)["findings"])
    check(code == 1, "an invalid effort is an error")
    for needle in ["effort 'extreme' isn't one of", "unknown frontmatter field(s) effortLevel",
                   "reviewer has Bash, which can write files", "ways around the stop button aren't gated",
                   "no effort line"]:
        check(needle in msgs, f"older team check missing '{needle}': {msgs[:600]}")
    code, out = run("stop-drill", old)
    lines = out.splitlines()
    check(code == 1 and any("FAIL" in l and "push with -C" in l and "LETS IT RUN" in l for l in lines),
          f"stop-drill catches the weak gate list: {out}")
    check(any("FAIL" in l and "reviewer may not run" in l and "echo note > notes.md" in l for l in lines)
          and not any("FAIL" in l and "reviewer may run" in l for l in lines),
          f"stop-drill catches a reviewer that can write, and nothing else breaks: {out}")

    # the five numbers: not recorded when empty, compared with the week before when logged
    dg = subprocess.run([sys.executable, "-B", str(team / "tools/digest.py")], capture_output=True, text=True)
    check("Five numbers" in dg.stdout and dg.stdout.count("not recorded") == 5, f"digest on an empty week: {dg.stdout}")
    from datetime import date, timedelta
    d, p_ = date.today().isoformat(), (date.today() - timedelta(days=9)).isoformat()
    with (team / "reviews/log.md").open("a") as f:
        f.write(f"- {p_} | drafts/a.md | round 1 | PASS\n- {d} | drafts/b.md | round 1 | FAIL | FACTS | no source\n"
                f"- {d} | drafts/b.md | round 2 | PASS\n")
    with (team / "reviews/numbers.md").open("a") as f:
        f.write(f"- {p_} | drafts/a.md | bugs after PASS: 0 | usage: 3% | minutes saved: 40\n"
                f"- {d} | drafts/b.md | bugs after PASS: 1 | usage: | minutes saved: 50\n")
    dg = subprocess.run([sys.executable, "-B", str(team / "tools/digest.py"), "--json"], capture_output=True, text=True)
    nums = json.loads(dg.stdout)
    check(nums["numbers"]["fix rounds per draft"] == 1.0 and nums["numbers_previous"]["fix rounds per draft"] == 0.0,
          f"fix rounds from the review log: {nums['numbers']}")
    check(nums["numbers"]["bugs after PASS"] == 1 and nums["numbers"]["usage per task"] is None
          and nums["numbers"]["minutes saved per task"] == 50.0, f"numbers.md fields, blank stays None: {nums['numbers']}")
    dg = subprocess.run([sys.executable, "-B", str(team / "tools/digest.py")], capture_output=True, text=True)
    check("bugs after PASS: 1.0 (was 0.0; worse: give the reviewer the exact test" in dg.stdout
          and "minutes saved per task: 50.0 (was 40.0; better)" in dg.stdout and "one line that can be deleted" in dg.stdout,
          f"digest compares with the week before: {dg.stdout}")

    # broken team: reviewer can edit, stop hook exits 1, agent without description, bad JSON settings later
    bad = tmp / "bad"
    shutil.copytree(team, bad)
    rv = bad / ".claude/agents/reviewer.md"
    rv.write_text(rv.read_text().replace("tools: Read, Grep, Glob, Bash", "tools: Read, Edit, Write"))
    (bad / ".claude/hooks/stop.sh").write_text("#!/bin/bash\nbash playbooks/checks.sh || exit 1\n")
    (bad / ".claude/agents/helper.md").write_text("---\nname: helper\n---\nHelps.\n")
    code, out = run("check", bad, "--json")
    msgs = " | ".join(f["message"] for f in json.loads(out)["findings"])
    check(code == 1, "broken team should fail check")
    for needle in ["reviewer can edit", "never exits 2", "needs name and description"]:
        check(needle in msgs, f"check missing finding '{needle}'")
    code, out = run("hook-test", bad)
    check(code == 1 and "FAIL stop with failing checks" in out, f"hook-test should catch an exit-1 stop hook: {out}")
    (bad / ".claude/settings.json").write_text("{ not json")
    code, out = run("check", bad, "--json")
    check(code == 1 and "not valid JSON" in out, "bad settings JSON")

    # run.sh
    r = subprocess.run(["bash", str(team / "run.sh"), "--dry-run", "content", "a topic"], capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin:" + str(tmp / "fakebin")})
    (tmp / "fakebin").mkdir()
    (tmp / "fakebin/claude").write_text("#!/bin/bash\nexit 0\n")
    (tmp / "fakebin/claude").chmod(0o755)
    r = subprocess.run(["bash", str(team / "run.sh"), "--dry-run", "content", "a topic"], capture_output=True, text=True,
                       env={"PATH": str(tmp / "fakebin") + ":/usr/bin:/bin"})
    check(r.returncode == 0 and "--permission-mode auto" in r.stdout and "playbooks/content.md" in r.stdout,
          f"run.sh dry run: {r.stdout}{r.stderr}")
    r = subprocess.run(["bash", str(team / "run.sh"), "--dry-run", "nope"], capture_output=True, text=True,
                       env={"PATH": str(tmp / "fakebin") + ":/usr/bin:/bin"})
    check(r.returncode == 1 and "content dry-run growth product task weekly-review" in r.stderr, "run.sh unknown playbook lists the real ones")

    shutil.rmtree(tmp, ignore_errors=True)
    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("ok: first-ai-team scaffold init, check, hook-test and run.sh")


if __name__ == "__main__":
    main()
