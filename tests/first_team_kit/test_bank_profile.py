"""Checks first-ai-team's bank-data profile end to end: scaffold, check, hook-test, the evidence pack
with maker-checker approvals, the CI gate (including stale evidence) and audit tamper detection.

python3 tests/first_team_kit/test_bank_profile.py   (needs bash and git; no network)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
K = ROOT / "plugins/top30-agents/skills/first-ai-team/scripts/team_kit.py"
CID = "CHG0012345"


def run(*a, cwd=None, env=None):
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, cwd=cwd, env=env)
    return r.returncode, r.stdout + r.stderr


def main():
    fails = []

    def check(c, m):
        if not c:
            fails.append(m)

    tmp = Path(tempfile.mkdtemp())
    team = tmp / "data-team"
    code, out = run(K, "init", team, "--profile", "bank-data")
    check(code == 0 and not team.exists() and "create  controls/policy.json" in out, "bank init dry run writes nothing")
    code, out = run(K, "init", team, "--profile", "bank-data", "--write", "--initiative", "Card risk mart",
                    "--target-stack", "Snowflake + dbt", "--stack", "gcp-spark", "--domain", "card-acquiring")
    want = [".claude/CLAUDE.md", ".claude/settings.json", ".claude/hooks/guard.sh", ".claude/hooks/guard.py",
            ".claude/hooks/scan.py", ".claude/agents/data-engineer.md", ".claude/agents/insights-analyst.md",
            ".claude/agents/risk-reviewer.md", ".claude/skills/report-parity/SKILL.md",
            ".claude/skills/ssis-to-spark/SKILL.md", ".claude/skills/streaming-parity/SKILL.md",
            ".claude/skills/warehouse-performance-cost/SKILL.md", ".claude/skills/card-acquiring-domain/SKILL.md",
            "playbooks/migrate-ssis.md", "playbooks/build-streaming.md", "docs/field-notes.md", "controls/policy.json",
            "controls/checks.sh", "controls/verify.py", "playbooks/migrate-report.md", "changes/TEMPLATE/plan.md",
            ".github/CODEOWNERS", ".github/workflows/ai-controls.yml", ".gitignore", "team.json", "run.sh"]
    check(all((team / w).is_file() for w in want), f"bank init creates the layout: {[w for w in want if not (team / w).is_file()]}")
    tj = json.loads((team / "team.json").read_text())
    check(tj["initiative"] == "Card risk mart" and tj["target"]["stack"] == "Snowflake + dbt", "init fills team.json")
    check(tj["insights"]["bi_tool"] == "Power BI" and tj["checks_examples"] and "terminal_id" in tj["critical_data_elements"]
          and "SSIS" in tj["legacy"]["stack"], "--stack and --domain presets fill team.json (explicit stacks win)")
    check(os.access(team / ".claude/hooks/guard.sh", os.X_OK), "hook scripts are executable")

    code, out = run(K, "check", team, "--json")
    d = json.loads(out)
    check(code == 0 and d["errors"] == 0, f"fresh bank team has no errors: {d['findings']}")

    code, out = run(K, "hook-test", team)
    check(code == 0 and "hook checks passed" in out and "FAIL" not in out, f"bank hook-test: {out[-1500:]}")

    # broken: builder can write tests, reviewer can edit, PreToolUse only on Bash, guard not fail-closed
    bad = tmp / "bad"
    shutil.copytree(team, bad)
    pol = json.loads((bad / "controls/policy.json").read_text())
    pol["write_ownership"]["data-engineer"].append("tests/**")
    pol["restricted_write"].remove("controls/**")
    (bad / "controls/policy.json").write_text(json.dumps(pol))
    rv = bad / ".claude/agents/reviewer.md"
    rv.write_text(rv.read_text().replace("tools: Read, Grep, Glob, Bash", "tools: Read, Edit, Bash"))
    st = json.loads((bad / ".claude/settings.json").read_text())
    st["hooks"]["PreToolUse"][0]["matcher"] = "Bash"
    del st["hooks"]["UserPromptSubmit"]
    (bad / ".claude/settings.json").write_text(json.dumps(st))
    gs = bad / ".claude/hooks/guard.sh"
    gs.write_text(gs.read_text().replace("failing closed", "giving up"))
    code, out = run(K, "check", bad, "--json")
    msgs = " | ".join(f["message"] for f in json.loads(out)["findings"])
    for needle in ("grades its own work", "restricted_write lacks controls/**", "read-only in the policy",
                   "checks only some tools", "no UserPromptSubmit hook", "doesn't fail closed"):
        check(needle in msgs, f"check catches: {needle} (got {msgs[:600]})")
    check(code == 1, "broken bank team exits 1")

    # evidence flow in a git repo, on a change branch
    env = {k: v for k, v in os.environ.items()
           if k not in ("TEAM_CHANGE_ID", "PR_TITLE") and not k.startswith("GITHUB_")}
    env.update(HOME=str(tmp), GIT_CONFIG_NOSYSTEM="1", CLAUDE_PROJECT_DIR=str(team), TMPDIR=str(tmp))
    git = lambda *x: subprocess.run(["git", *x], cwd=team, capture_output=True, text=True, env=env)
    git("init", "-q", "-b", "main")
    git("config", "user.email", "maker@example.com")
    git("config", "user.name", "Maker")
    tj["checks"] = [{"name": "parity", "run": "true"}]
    (team / "team.json").write_text(json.dumps(tj, indent=2))
    git("add", "-A")
    git("commit", "-qm", "scaffold")
    git("switch", "-qc", f"ai/{CID}")
    env_c = dict(env, TEAM_CHANGE_ID=CID)
    guard = team / ".claude/hooks/guard.sh"

    def hook(ev, payload, agent=None):
        body = {"session_id": "s1", "cwd": str(team), **payload, **({"agent_type": agent} if agent else {})}
        return subprocess.run(["bash", str(guard), ev], input=json.dumps(body), capture_output=True, text=True,
                              env=env_c, cwd=team).returncode

    hook("session-start", {"hook_event_name": "SessionStart", "source": "startup", "model": "test-model"})
    cdir = team / "changes" / CID
    cdir.mkdir(parents=True)
    files = {
        "discovery.md": "# Discovery\n\n## Lineage\n\nsrc.txn.amt -> stg_txn.amount (pkg_txn.sql:40)\n",
        "plan.md": "# Plan\n\nType: pipeline\n\n## Rollback\n\nRepoint consumers to the legacy mart.\n",
        "parity-report.md": "# Parity\n\n12 cases, 12 passed.\n\nResult: PASS\n",
        "reconciliation.md": "# Reconciliation\n\ncounts equal; totals equal.\n\nResult: PASS\n",
        "review.md": "# Review\n\nNo findings.\n\nVerdict: pass\n",
        "risk-review.md": "# Risk review\n\nNo findings.\n\nVerdict: pass\n",
        "change-record.md": "# Change record\n\nLoads card transactions to stg_txn.\n",
    }
    for name, text in files.items():
        p = cdir / name
        check(hook("pre-tool-use", {"hook_event_name": "PreToolUse", "tool_name": "Write",
                                    "tool_input": {"file_path": str(p), "content": text}}) == 0, f"main may write {name}")
        p.write_text(text)
        hook("post-tool-use", {"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": str(p)}})
    (team / "models").mkdir()
    sql = team / "models/stg_txn.sql"
    check(hook("pre-tool-use", {"hook_event_name": "PreToolUse", "tool_name": "Write",
                                "tool_input": {"file_path": str(sql), "content": "x"}}, "data-engineer") == 0,
          "data-engineer may write models")
    sql.write_text("select txn_id, amount from {{ source('legacy', 'txn') }}\n")

    verify = team / "controls/verify.py"
    code, out = run(verify, "evidence", CID, cwd=team, env=env_c)
    check(code == 1 and "INCOMPLETE" in out and "Human approvals: missing" in out, f"no approvals -> INCOMPLETE: {out[-800:]}")

    (cdir / "approvals.md").write_text("# Approvals\n\nApproved-by: Maker <maker@example.com> | role: tech-lead | date: 2026-12-19\n"
                                       "Approved-by: Owner <owner@example.com> | role: data-owner | date: 2026-12-19\n")
    code, out = run(verify, "evidence", CID, cwd=team, env=env_c)
    check(code == 1 and "can't also approve" in out, f"maker can't approve: {out[-800:]}")

    (cdir / "approvals.md").write_text("# Approvals\n\nApproved-by: Lead <lead@example.com> | role: tech-lead | date: 2026-12-19\n"
                                       "Approved-by: Owner <owner@example.com> | role: data-owner | date: 2026-12-19\n")
    code, out = run(verify, "evidence", CID, cwd=team, env=env_c)
    check(code == 0 and "Status: **COMPLETE**" in out, f"evidence COMPLETE: {out[-1200:]}")
    m = json.loads((cdir / "evidence/manifest.json").read_text())
    check("maker@example.com" in m["audit"]["makers"] and "data-engineer" in m["audit"]["agents"]
          and "test-model" in m["audit"]["models"], f"manifest records makers, agents, models: {m['audit']}")
    check((cdir / "evidence/audit/s1.jsonl").is_file(), "evidence keeps a copy of the audit chain")

    git("add", "-A")
    git("commit", "-qm", f"{CID} stg_txn")
    code, out = run(verify, "ci", "--base", "main", cwd=team, env=env)
    check(code == 0 and "CI gate passed" in out, f"CI passes with fresh evidence: {out}")

    sql.write_text("select txn_id, amount * 100 as amount from {{ source('legacy', 'txn') }}\n")
    git("commit", "-qam", "late change")
    code, out = run(verify, "ci", "--base", "main", cwd=team, env=env)
    check(code == 1 and "changed after the evidence was built" in out, f"CI catches stale evidence: {out}")

    leak = team / "models/leak.sql"
    leak.write_text("-- 4539148803436467\nselect 1\n")
    git("add", "-A")
    git("commit", "-qm", "leak")
    code, out = run(verify, "ci", "--base", "main", cwd=team, env=env)
    check(code == 1 and "card-number" in out, f"CI catches a card number: {out}")

    git("switch", "-qc", "feature/no-id", "main")
    (team / "models").mkdir(exist_ok=True)
    (team / "models/x.sql").write_text("select 1\n")
    git("add", "-A")
    git("commit", "-qm", "no id")
    code, out = run(verify, "ci", "--base", "main", cwd=team, env=env)
    check(code == 1 and "no change ID" in out, f"CI needs a change ID for code: {out}")

    # audit tamper
    code, out = run(K, "audit-verify", team)
    check(code == 0 and "chains verify" in out, f"audit verifies: {out}")
    af = team / "audit/s1.jsonl"
    lines = af.read_text().splitlines()
    af.write_text("\n".join(lines[:2] + lines[3:]) + "\n")
    code, out = run(K, "audit-verify", team)
    check(code == 1 and "BROKEN" in out, f"audit-verify catches a deleted record: {out}")

    # run.sh refuses without a change, on a protected branch, and with the kill switch
    git("switch", "-q", "main")
    r = subprocess.run(["bash", "run.sh", "--dry-run"], cwd=team, capture_output=True, text=True, env=env)
    check(r.returncode == 1 and "change ID is required" in r.stderr, f"run.sh needs a change: {r.stderr}")
    r = subprocess.run(["bash", "run.sh", "--dry-run", "--change", CID], cwd=team, capture_output=True, text=True, env=env)
    check(r.returncode == 1 and "protected branch" in r.stderr, f"run.sh refuses main: {r.stderr}")
    r = subprocess.run(["bash", "run.sh", "--dry-run", "--change", CID, "--new-branch", "migrate-pipeline", "card load"],
                       cwd=team, capture_output=True, text=True, env=env)
    check(r.returncode == 0 and "--permission-mode acceptEdits" in r.stdout and "--max-budget-usd" in r.stdout,
          f"run.sh headless command: {r.stdout} {r.stderr}")
    subprocess.run(["bash", "run.sh", "--kill", "test"], cwd=team, capture_output=True, env=env)
    r = subprocess.run(["bash", "run.sh", "--dry-run", "--change", CID], cwd=team, capture_output=True, text=True, env=env)
    check(r.returncode == 1 and "Kill switch" in r.stderr, "run.sh refuses while the kill switch is on")

    shutil.rmtree(tmp, ignore_errors=True)
    for f in fails:
        print("FAIL", f)
    print(f"{'ok' if not fails else 'FAILED'}: bank-data profile ({len(fails)} failures)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
