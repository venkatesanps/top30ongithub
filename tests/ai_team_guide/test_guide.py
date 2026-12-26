"""Checks the AI team with Opus 5.6 guide: eight parts, a corrections table where each row has a verdict
and either a source link or "(design)", the key corrections are there, local links and anchors resolve,
four self-check scenarios, no images from the source series, and the kit it points to has what the guide
says it gained.

python3 tests/ai_team_guide/test_guide.py   (no dependencies, no network)
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/ai-team-opus"
KIT = ROOT / "plugins/top30-agents/skills/first-ai-team"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    parts = re.findall(r"^\d\. \*\*(.+?)\.\*\*", readme, re.M)
    check(len(parts) == 8, f"eight parts ({len(parts)})")
    table = readme.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in table.splitlines() if l.startswith("|") and not l.startswith("|---") and "The guide says" not in l]
    check(len(rows) >= 10, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "(design)" in cells[1], f"row cites a source or says design: {cells[0][:50]}")
    low = readme.lower()
    for needle in ("git -c . push", "agent_type", "branch protection", "not verified", "protected", "best effort",
                   "deny, then ask, then allow", "stop-drill", "read-only"):
        check(needle in low, f"covers {needle}")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")
    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no images from the series committed {media}")
    t = KIT / "templates/agent-team"
    for f in ("playbook-task.md", "numbers.md", "read-only-commands.txt"):
        check((t / f).is_file(), f"kit has {f}")
    check("def cmd_stop_drill" in (KIT / "scripts/team_kit.py").read_text(), "kit has stop-drill")
    check(all("effort:" in (t / f"{a}.md").read_text() for a in ("planner", "researcher", "builder", "reviewer")),
          "kit agents set effort")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
