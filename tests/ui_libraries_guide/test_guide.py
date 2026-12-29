#!/usr/bin/env python3
"""Checks the UI libraries guide: thirteen table rows whose package names and versions match the
skill's libraries.json, a "what changed" table where every row cites a link or a named check,
local links and anchors resolve, four self-checks, and none of the source post's wording.

python3 tests/ui_libraries_guide/test_guide.py   (no dependencies, no network)
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/ui-libraries"
DATA = json.loads((ROOT / "plugins/top30-ui/skills/ui-stack-check/references/libraries.json").read_text())


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    text = (G / "README.md").read_text()
    section = text.split("## The thirteen", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in section.splitlines() if r.startswith("| ") and not r.startswith("| Library")]
    check(len(rows) == 13, f"thirteen libraries in the table ({len(rows)})")
    by_name = {l["name"]: l for l in DATA["libraries"]}
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        lib = by_name.get(cells[0])
        check(lib is not None, f"row {cells[0]} is a known library")
        if lib:
            check(cells[2] == f"`{lib['package']}`" and cells[3] == lib["checked_version"],
                  f"{cells[0]}: package and version match libraries.json")
    check("December 29, 2026" in text and DATA["checked"] == "2026-12-29", "guide and cards carry the same date")

    changed = text.split("## What changed since most models were trained", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in changed.splitlines() if r.startswith("| ") and not r.startswith("| Library")]
    check(len(rows) >= 6, f"what-changed table has {len(rows)} rows")
    for row in rows:
        src = row.strip("|").split("|")[-1]
        check("https://" in src or "npm" in src or "package" in src, f"row cites a source: {row[:40]}")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", text):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", text):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(text.count("<details>") == 4, "four self-check scenarios")
    check("will thank you" not in text.lower() and "save for later" not in text.lower(), "the post's wording isn't copied")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
