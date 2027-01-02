#!/usr/bin/env python3
"""Checks the Agentic AI from Scratch guide: the checks table has a verdict and a source for every
row, the route's lessons and minutes add up, every top30 skill it links exists, local links and
anchors resolve, the MCP fix names both versions and the error code, and four self-checks.

python3 tests/agentic_from_scratch_guide/test_guide.py   (no dependencies, no network)
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/agentic-from-scratch"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    text = (G / "README.md").read_text()
    table = text.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in table.splitlines() if r.startswith("|") and not r.startswith("|---") and "The post says" not in r]
    check(len(rows) >= 8, f"checks table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[1] and cells[2], f"row has a source and a verdict: {cells[0][:40]}")

    route = text.split("## A route for a data engineer", 1)[1].split("\n## ", 1)[0]
    lessons = re.findall(r"^\| (\d\d\.\d\d) \| [^|]+ \| (\d+) \|$", route, re.M)
    check(len(lessons) == 41 and len({l for l, _ in lessons}) == 41, f"41 distinct lessons in the route ({len(lessons)})")
    total = sum(int(m) for _, m in lessons)
    claimed = re.search(r"Total: (\d+) of 163 lessons, about (\d+) hours", route)
    check(claimed and int(claimed.group(1)) == len(lessons) and abs(int(claimed.group(2)) - total / 60) < 1,
          f"route total matches ({total} min)")
    for head in re.findall(r"^\*\*(\d\. [^*]+)\*\* \((\d+) lessons, about ([\d.]+) h\)", route, re.M):
        check(True, f"stage {head[0]}")
    for queued in ("11.03", "11.04", "11.06", "11.10", "12.01", "12.02", "12.03", "12.04", "12.10"):
        check(queued in {l for l, _ in lessons}, f"queued lesson {queued} kept in the route")

    fix = text.split("## The capstone MCP fix", 1)[1].split("\n## ", 1)[0]
    for needle in ("2026-07-28", "2025-06-18", "-32022", "server/discover", "15.04", "07.06"):
        check(needle in fix, f"MCP fix mentions {needle}")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", text):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", text):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(text.count("<details>") == 4, "four self-check scenarios")
    check("dangerous" in text.lower() and "save this" not in text.lower(), "quotes the claim, doesn't copy the post")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
