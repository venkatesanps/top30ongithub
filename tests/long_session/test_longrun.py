"""Checks long-session-setup: audit on a weak and a set-up repo, hard-rules, init, hook-test.

python3 tests/long_session/test_longrun.py   (needs git and bash; no network)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-agents/skills/long-session-setup"
S = SK / "scripts/longrun.py"
T = SK / "templates"


def sh(*cmd, cwd=None, env=None):
    return subprocess.run(list(map(str, cmd)), cwd=cwd, capture_output=True, text=True, env=env)


def run(*args):
    r = sh(sys.executable, S, *args)
    return r.returncode, r.stdout, r.stderr


def make_repo(d):
    d.mkdir(parents=True)
    sh("git", "init", "-q", cwd=d)
    sh("git", "config", "user.email", "t@example.com", cwd=d)
    sh("git", "config", "user.name", "t", cwd=d)
    (d / "CLAUDE.md").write_text("IMPORTANT: ALWAYS use the auth helper.\nThink hard first.\nNEVER push to main.\n"
                                 "Always run ruff before committing.\n├── src/\n├── api/\n└── db/\n")
    (d / ".claude").mkdir()
    (d / ".claude/settings.local.json").write_text(json.dumps(
        {"permissions": {"allow": ["Bash(git push *)", "Bash(*)"]}, "autoMode": {"allow": ["x"]}}))
    (d / ".env").write_text("TOKEN=fake\n")
    (d / ".gitignore").write_text(".env\n")
    (d / "package.json").write_text(json.dumps({"scripts": {"test": "echo ok", "deploy": "echo d"}}))
    sh("git", "add", "-A", cwd=d)
    sh("git", "commit", "-qm", "init", cwd=d)


def main():
    fails = []

    def check(c, m):
        if not c:
            fails.append(m)

    tmp = Path(tempfile.mkdtemp())
    user_bad = tmp / "user.json"
    user_bad.write_text(json.dumps({"autoMode": {"environment": ["acme"]},
                                    "sandbox": {"enabled": True, "excludedCommands": ["npm *"]}}))
    bare = tmp / "bare"
    make_repo(bare)

    # audit, weak repo
    code, out, _ = run("audit", bare, "--user-settings", user_bad, "--json")
    d = json.loads(out)
    msgs = " | ".join(f["message"] for f in d["findings"])
    check(code == 1, "audit: weak repo should exit 1")
    for needle in ['has no "$defaults"', "no permissions.deny", "no Read deny rule: .env", "excludedCommands has 'npm *'",
                   "no Stop hook", "all-caps emphasis", "effort words", "folder tree", "is ignored",
                   "Bash(git push *) runs matching", "dropped in auto mode", "npm run deploy", "no scripts/check.sh",
                   "no CODEOWNERS", "no REVIEW.md"]:
        check(needle in msgs, f"audit weak: missing finding '{needle}'")
    check(d["points"]["5 cloud env"] == "not checked" and d["points"]["7 stop hook"] == "gap", "audit: point status")

    # hard rules
    code, out, _ = run("hard-rules", bare, "--json")
    hr = {r["line"]: r["suggest"] for r in json.loads(out)}
    check(hr.get(3) == "deny rule" and hr.get(4) == "hook or CI check" and hr.get(1, "").startswith("judgment"),
          f"hard-rules classification {hr}")

    # init + settings -> clean audit
    good = tmp / "good"
    shutil.copytree(bare, good)
    code, out, _ = run("init", good)
    check("missing .claude/hooks/on-stop.sh" in out and not (good / "scripts/check.sh").exists(), "init dry run")
    run("init", good, "--write")
    check((good / ".claude/hooks/on-stop.sh").exists() and os.access(good / "scripts/check.sh", os.X_OK),
          "init --write files")
    code, out, _ = run("init", good, "--write")
    check(out.count("keep") >= 7, "init must never overwrite")
    settings = json.loads((T / "settings.repo.json").read_text())
    settings["permissions"]["deny"].append("Bash(npm run deploy*)")
    (good / ".claude/settings.json").write_text(json.dumps(settings, indent=2))
    (good / ".claude/settings.local.json").unlink()
    (good / "CLAUDE.md").write_text("Use the auth helper in API routes, because it refreshes tokens.\n"
                                    "Run the checks with `bash scripts/check.sh`.\n")
    (good / "scripts/check.sh").write_text("#!/bin/bash\ncd \"$(dirname \"$0\")/..\" || exit 1\n"
                                           "grep -q test package.json || exit 1\necho ok\n")
    co = (good / ".github/CODEOWNERS").read_text().replace("[your-org]/[your-team]", "acme/data")
    (good / ".github/CODEOWNERS").write_text(co)
    sh("git", "add", "-A", cwd=good)
    sh("git", "commit", "-qm", "setup", cwd=good)
    code, out, _ = run("audit", good, "--user-settings", T / "settings.user.json", "--json", "--fail-on", "warn")
    d = json.loads(out)
    gaps = [f for f in d["findings"] if f["severity"] != "info"]
    check(code == 0 and not gaps, f"audit good: expected no warnings, got {gaps}")

    # hook-test on the set-up repo: 0, 0, then 2,2,2,0
    shared = Path("/tmp/check.tries")
    had = shared.exists()
    code, out, err = run("hook-test", good, "--timeout", "60")
    check(code == 0, f"hook-test good should pass: {out}{err}")
    check("exits [2, 2, 2, 0]" in out and "with a systemMessage" in out, f"hook-test sequence: {out}")
    check(shared.exists() == had, "hook-test left /tmp/check.tries behind")

    # hook-test on a hook that exits 1 on failure
    bad = tmp / "badhook"
    shutil.copytree(good, bad)
    (bad / ".claude/hooks/on-stop.sh").write_text("#!/bin/bash\ncd \"$CLAUDE_PROJECT_DIR\"\nbash scripts/check.sh\n")
    sh("git", "add", "-A", cwd=bad)
    sh("git", "commit", "-qm", "bad hook", cwd=bad)
    code, out, _ = run("hook-test", bad, "--timeout", "60", "--runs", "2")
    check(code == 1 and "NO: exit 1 counts as a broken hook" in out, f"hook-test should catch exit 1: {out}")
    code, out, _ = run("audit", bad, "--json")
    check(any("never exits 2" in f["message"] for f in json.loads(out)["findings"]), "audit: hook without exit 2")

    # templates are valid
    for f in ("on-stop.sh", "check.sh"):
        check(sh("bash", "-n", T / f).returncode == 0, f"template {f} syntax")
    for f in ("settings.repo.json", "settings.user.json"):
        json.loads((T / f).read_text())
    user = json.loads((T / "settings.user.json").read_text())
    check(all("$defaults" in v for k, v in user["autoMode"].items() if isinstance(v, list)), "user template keeps $defaults")

    shutil.rmtree(tmp, ignore_errors=True)
    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("ok: long-session-setup audit, hard-rules, init and hook-test")


if __name__ == "__main__":
    main()
