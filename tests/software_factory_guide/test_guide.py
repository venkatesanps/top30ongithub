#!/usr/bin/env python3
"""Checks the software-factory guide: four stations each with a "make it real" line and a top30
mapping, a broken-scripts table, a corrections table where every row has a verdict and a source or
"(design)", the unverified claims marked as such, local links and anchors resolve, four
self-checks, no images or workbook code copied in, and every skill or agent it names exists.

python3 tests/software_factory_guide/test_guide.py   (no dependencies, no network)
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/software-factory"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    stations = re.findall(r"^(\d+)\. \*\*(Isolate|Build|Prove|Ship)\.\*\* (.+?)(?=^\d+\. \*\*|^Around)", readme, re.M | re.S)
    check([s[1] for s in stations] == ["Isolate", "Build", "Prove", "Ship"], f"four stations in order ({len(stations)})")
    for _, name, body in stations:
        check("*Make it real:*" in body and "*top30:*" in body, f"station {name} has make-it-real and top30")

    broken = readme.split("## What broke when the scripts ran", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in broken.splitlines() if r.startswith("|") and not r.startswith(("|---", "| Script"))]
    check(len(rows) >= 8, f"broken-scripts table has {len(rows)} rows")

    table = readme.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in table.splitlines() if r.startswith("|") and not r.startswith("|---") and "The workbook says" not in r]
    check(len(rows) >= 12, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "(design)" in cells[1] or "not found" in cells[1],
              f"row cites a source, says design or says not found: {cells[0][:50]}")
        if "not found" in cells[1]:
            check(cells[2].startswith("unverified"), f"not-found claim is marked unverified: {cells[0][:50]}")

    low = readme.lower()
    for needle in ("empty change", "assertTrue(True)", "same problem twice", "base branch", "pull_request_target",
                   "test keys", "74%", "30%", "classifier", "borderline", "23.33", "51.00", "origin/main",
                   "unverified: don't quote"):
        check(needle.lower() in low, f"covers {needle}")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")

    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no images from the workbook committed {media}")
    check("HIGH = (" not in readme and "def risk(rows)" not in readme, "no workbook code copied in")

    known = {p.name for p in (ROOT / "plugins").glob("*/skills/*") if (p / "SKILL.md").is_file()}
    known |= {p.stem for p in (ROOT / "plugins").glob("*/agents/*.md")}
    for name in set(re.findall(r"\*top30:\*[^\n]*?`([a-z0-9-]+)`", readme)) | {"harness-starter", "agent-loop", "skill-evals"}:
        check(name in known, f"`{name}` exists in the kit")
    for name in re.findall(r"`([a-z][a-z0-9]+(?:-[a-z0-9]+)+)`", readme):
        if name in ("pull-request",):
            continue
        check(name in known, f"`{name}` named in the guide exists in the kit")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
