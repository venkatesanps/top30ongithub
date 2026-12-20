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
            "tools/scorecard.py", "tools/digest.py", "reviews/log.md", "memory/voice.md", "memory/changes.md", ".gitignore"]
    check(all((team / w).is_file() for w in want), "init --write creates the full layout")
    (team / "README.md").write_text("mine\n")
    code, out = run("init", team, "--write")
    check((team / "README.md").read_text() == "mine\n" and "keep    README.md" in out, "init never overwrites")

    code, out = run("check", team, "--json")
    d = json.loads(out)
    check(code == 0 and d["errors"] == 0 and all(f["severity"] == "info" for f in d["findings"]),
          f"fresh team should have no errors or warnings: {d['findings']}")

    code, out = run("hook-test", team)
    check(code == 0 and "27/27 hook checks passed" in out, f"hook-test on fresh team: {out}")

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
    check(r.returncode == 1 and "content dry-run growth product weekly-review" in r.stderr, "run.sh unknown playbook lists the real ones")

    shutil.rmtree(tmp, ignore_errors=True)
    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("ok: first-ai-team scaffold init, check, hook-test and run.sh")


if __name__ == "__main__":
    main()
