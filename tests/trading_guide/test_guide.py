"""Checks the AI trading desk guide: eight parts, a corrections table where each row has a verdict and
either a source link or a stated design reason, local links and anchors resolve, the not-financial-
advice line, four self-check scenarios, and no images from the source series.

python3 tests/trading_guide/test_guide.py   (no dependencies, no network)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/ai-trading-desk"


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
    check(len(rows) >= 8, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or cells[1] == "(design)", f"row cites a source or says it's a design point: {cells[0][:50]}")
    for needle in ("funding", "next candle", "liquidation", "sandbox", "live keys", "lookahead", "by luck"):
        check(needle in readme.lower(), f"covers {needle}")
    check("not financial advice" in readme.lower(), "says it isn't financial advice")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")
    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no images from the series committed {media}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
