"""Checks the vendored socratic-tutor skill: SKILL.md is byte-identical to Jane Street's upstream file
(janestreet/agent_skills at 45a7e47, which doesn't accept changes to the text), the MIT license and
source note are present, the Claude app zip matches the folder, and the study guides link to it.

python3 tests/socratic_tutor/test_vendored.py   (no dependencies, no network)
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-learn/skills/socratic-tutor"
ZIP = ROOT / "plugins/top30-learn/claude-ai/socratic-tutor.zip"
UPSTREAM_SHA256 = "9190b68440ad99be4d865c63b87939f23a362efac0776c5a67c93d1498bb5e37"
COMMIT = "45a7e47ad18b692e0df94df5619bc38b482f3d51"
GUIDES = ("databases-in-7-levels", "kafka-system-design", "snowflake-de-architecture", "observability-platform",
          "claude-code-features", "agents-dangerously-good")


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    skill = (SK / "SKILL.md").read_bytes()
    check(hashlib.sha256(skill).hexdigest() == UPSTREAM_SHA256, "SKILL.md is byte-identical to upstream")
    lic = (SK / "LICENSE.md").read_text()
    check("MIT License" in lic and "Jane Street Group, LLC" in lic, "Jane Street MIT license present")
    src = (SK / "SOURCE.md").read_text()
    check(COMMIT in src and "janestreet/agent_skills" in src, "SOURCE.md names the upstream repo and commit")

    with zipfile.ZipFile(ZIP) as z:
        names = sorted(z.namelist())
        want = sorted(f"socratic-tutor/{f.name}" for f in SK.iterdir() if f.is_file())
        check(names == want, f"zip holds exactly the skill folder {names}")
        check(all(z.read(f"socratic-tutor/{f.name}") == f.read_bytes() for f in SK.iterdir() if f.is_file()),
              "zip contents match the folder")

    plugin = json.loads((ROOT / "plugins/top30-learn/.claude-plugin/plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == "top30-learn")
    check("socratic-tutor" in plugin["description"] and "socratic-tutor" in entry["description"],
          "plugin and marketplace descriptions mention socratic-tutor")
    check(plugin["version"] == entry["version"], "plugin and marketplace versions agree")

    for g in GUIDES:
        t = (ROOT / "guide" / g / "README.md").read_text()
        check("../../plugins/top30-learn/skills/socratic-tutor/" in t, f"guide/{g} links the tutor")
    readme = (ROOT / "README.md").read_text()
    check("`socratic-tutor`" in readme and "janestreet/agent_skills" in readme, "top-level README lists the skill")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
