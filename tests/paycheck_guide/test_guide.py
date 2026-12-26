"""Checks the 2027 paycheck tax guide: nine playbook topics, a corrections table where each row has a
verdict and either an https source or "(design)", the seven corrections are covered, the guide's
numbers agree with the calculator's limits file, local links and anchors resolve, four self-check
scenarios, the not-tax-advice line, and no images from the source carousel.

python3 tests/paycheck_guide/test_guide.py   (no dependencies, no network)
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/2027-paycheck-tax"
LIMITS = ROOT / "plugins/top30-finance/skills/paycheck-planner/data/us-2027.json"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    topics = re.findall(r"^\d\. \*\*(.+?)\.\*\*", readme, re.M)
    check(len(topics) == 9, f"nine playbook topics ({len(topics)})")
    table = readme.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in table.splitlines() if l.startswith("|") and not l.startswith("|---") and "The playbook says" not in l]
    check(len(rows) >= 8, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "(design)" in cells[1], f"row cites a source or says design: {cells[0][:50]}")
    low = readme.lower()
    for needle in ("$155,000", "wage base", "marginal", "taxed as ordinary income", "$102,100", "exact", "true-up",
                   "per person across every employer"):
        check(needle.lower() in low, f"covers {needle}")
    L = json.loads(LIMITS.read_text())
    figures = [L["standard_deduction"]["single"], L["standard_deduction"]["mfj"], L["standard_deduction"]["hoh"],
               L["k401"]["deferral"], L["k401"]["catch_up_50"], L["k401"]["catch_up_60_63"], L["ira"]["limit"],
               L["hsa"]["self"], L["hsa"]["family"], L["payroll"]["ss_wage_base"],
               L["capital_gains"]["zero_max"]["mfj"], L["brackets"]["single"][1], L["brackets"]["mfj"][1]]
    for n in figures:
        check(f"${n:,}" in readme, f"guide shows ${n:,} from the limits file")
    check("not tax advice" in low, "says it isn't tax advice")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")
    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no images from the carousel committed {media}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
