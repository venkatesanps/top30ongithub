"""Checks the branch rulesets in .github/rulesets/: valid JSON in GitHub's import shape, the
protect-main rules with no bypass, and a required status check that names a real job in ci.yml
and is pinned to GitHub Actions. If the CI job is renamed without updating the ruleset, nothing
can merge; this test fails first.

python3 tests/rulesets/test_rulesets.py   (no dependencies, no network)
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
R = ROOT / ".github/rulesets"
GITHUB_ACTIONS = 15368


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    rulesets = {}
    for f in ("protect-main.json", "pr-and-ci.json"):
        try:
            rulesets[f] = json.loads((R / f).read_text())
        except (OSError, json.JSONDecodeError) as e:
            check(False, f"{f} loads: {e}")
    for f, r in rulesets.items():
        check(r.get("target") == "branch" and r.get("enforcement") == "active", f"{f}: active branch ruleset")
        check(r.get("conditions", {}).get("ref_name", {}).get("include") == ["~DEFAULT_BRANCH"],
              f"{f}: targets the default branch")
    pm = rulesets.get("protect-main.json", {})
    types = {x["type"] for x in pm.get("rules", [])}
    check({"deletion", "non_fast_forward"} <= types, "protect-main blocks deletion and force push")
    check(pm.get("bypass_actors") == [], "protect-main has no bypass, owner included")
    pc = rulesets.get("pr-and-ci.json", {})
    rules = {x["type"]: x.get("parameters", {}) for x in pc.get("rules", [])}
    check("pull_request" in rules and rules["pull_request"].get("required_approving_review_count") == 0,
          "pr-and-ci requires a pull request and no approval (one owner can't approve their own)")
    checks = rules.get("required_status_checks", {}).get("required_status_checks", [])
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    jobs = set(re.findall(r"^  ([\w-]+):\s*$", ci.split("\njobs:", 1)[1], re.M))
    named = set(re.findall(r"^    name:\s*(.+)$", ci.split("\njobs:", 1)[1], re.M))
    for c in checks:
        check(c.get("context") in jobs | named, f"required check '{c.get('context')}' is a job in ci.yml {sorted(jobs)}")
        check(c.get("integration_id") == GITHUB_ACTIONS, f"required check '{c.get('context')}' is pinned to GitHub Actions")
    check(bool(checks), "pr-and-ci requires at least one check")
    check(pc.get("bypass_actors") == [{"actor_id": GITHUB_ACTIONS, "actor_type": "Integration", "bypass_mode": "always"}],
          "pr-and-ci: only GitHub Actions bypasses (the nightly refresh pushes to main)")
    check("contents: read" in ci, "ci.yml can't push, so its bypass can't be used by CI")
    readme = (R / "README.md").read_text()
    check("Import a ruleset" in readme and "Bypass list" in readme, "README says how to import and check the bypass")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
