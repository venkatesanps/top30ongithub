"""Checks the Databases in 7 levels study guide: the SQLite lab runs and every step passes, the deck
lints clean and its rendered files are current, the README's local links resolve, the card count is
right, every level has an engine table, and no source card images are committed.

python3 tests/databases_guide/test_guide.py   (no dependencies, no network)
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/databases-in-7-levels"
FC = ROOT / "plugins/top30-learn/skills/flashcards/scripts/flashcards.py"
ENGINES = ("Postgres", "MySQL", "Oracle", "SQL Server", "Snowflake", "BigQuery")


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    r = subprocess.run([sys.executable, str(G / "lab.py"), "--quick"], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120)
    check(r.returncode == 0 and "All steps passed" in r.stdout, f"lab.py --quick passes {r.stderr[-300:]}")
    for needle in ("refused by CHECK", "foreign keys ON: refused", "SEARCH users USING COVERING INDEX users_email",
                   "same index for created_at alone (leftmost rule):           SCAN", "users_email_lower",
                   "after the crash: {'A': 1000, 'B': 0}", "2 orders for 1 item", "rows affected [1, 0]",
                   "journal_mode=wal", "after a checkpoint"):
        check(needle in r.stdout, f"lab output shows {needle!r}")
    r4 = subprocess.run([sys.executable, str(G / "lab.py"), "--step", "4"], capture_output=True, text=True,
                        stdin=subprocess.DEVNULL, timeout=60)
    check(r4.returncode == 0 and "Level 4" in r4.stdout and "Level 2" not in r4.stdout, "--step 4 runs one level")

    r = subprocess.run([sys.executable, str(FC), "lint", str(G / "deck.json")], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, f"deck lints clean {r.stdout[-200:]}")
    n = re.search(r"(\d+) cards", r.stdout)
    readme = (G / "README.md").read_text()
    check(bool(n) and f"{n.group(1)} cards" in readme, "README states the real card count")

    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable, str(FC), "render", str(G / "deck.json"), "-o", td, "--formats", "anki,print,study,md"],
                       capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        for f in sorted(Path(td).iterdir()):
            have = G / "flashcards" / f.name
            check(have.exists() and have.read_bytes() == f.read_bytes(), f"flashcards/{f.name} is current")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"README link {target} resolves")
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        heads = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
        check(anchor in heads, f"README anchor #{anchor} resolves")

    levels = re.split(r"^## Level \d", readme, flags=re.M)[1:]
    check(len(levels) == 7, "seven levels")
    for i, body in enumerate(levels, 1):
        body = body.split("\n## ")[0]
        if i < 7:
            rows = "\n".join(l for l in body.splitlines() if l.startswith("|"))
            missing = [e for e in ENGINES if e not in rows]
            check(not missing, f"level {i} engine table covers all six engines {missing}")
    check(readme.count("<details>") == 8, "eight self-check scenarios")
    check("## Corrections to the cards" in readme and "synchronous_commit" in readme and "VACUUM" in readme,
          "corrections section covers scans, durability and in-place updates")
    check("@0xgoel" in readme, "credits the card author")

    imgs = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".heic", ".webp"}]
    check(not imgs, f"no source card images committed {imgs}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
