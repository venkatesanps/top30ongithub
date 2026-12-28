"""Checks the twenty-agents guide: twenty agents each with a "make it real" line and a top30
mapping, a corrections table where each row has a verdict and a source or "(design)", the key
corrections, local links and anchors resolve, four self-checks, no images, and the skills it points
to exist.

python3 tests/agents20_guide/test_guide.py   (no dependencies, no network)
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/20-agents"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    items = re.findall(r"^(\d+)\. \*\*(.+?)\.\*\* (.+)$", readme, re.M)
    check([int(n) for n, _, _ in items] == list(range(1, 21)), f"twenty agents numbered 1-20 ({len(items)})")
    for n, name, body in items:
        check("*Make it real:*" in body and "*top30:*" in body, f"agent {n} {name} has make-it-real and top30")
    table = readme.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in table.splitlines() if l.startswith("|") and not l.startswith("|---") and "The cards say" not in l]
    check(len(rows) >= 8, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "(design)" in cells[1], f"row cites a source or says design: {cells[0][:50]}")
    low = readme.lower()
    for needle in ("scheduled task", "run log", "start in auto", "draft-only", "prompt injection", "own session",
                   "postal address", "every link opens", "ten decisions", "not financial, legal or career advice"):
        check(needle in low, f"covers {needle}")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")
    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no images from the series committed {media}")
    skills = {p.name for p in (ROOT / "plugins").glob("*/skills/*") if (p / "SKILL.md").is_file()}
    for s in set(re.findall(r"`([a-z0-9-]+)`", readme)):
        if s in ("card.py", "build", "lint") or "." in s:
            continue
        check(s in skills, f"skill `{s}` exists in the kit")
    check("<job>" not in readme and "<steps>" not in readme, "no card prompts copied in")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
