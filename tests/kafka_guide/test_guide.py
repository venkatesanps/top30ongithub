"""Checks the Apache Kafka system design study guide: the deck lints clean and its rendered files
are current, the README's local links resolve, the card count is right, the worked capacity
numbers match kafka_kit.py size, and no source sheet images are committed.

python3 tests/kafka_guide/test_guide.py   (no dependencies, no network)
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/kafka-system-design"
FC = ROOT / "plugins/top30-learn/skills/flashcards/scripts/flashcards.py"
KK = ROOT / "plugins/top30-data/skills/kafka-design-check/scripts/kafka_kit.py"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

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
    check(readme.count("<details>") == 8, "eight self-check scenarios")
    check("## What's changed since the sheets" in readme and "KIP-932" in readme and "KIP-405" in readme,
          "changes section covers share groups and tiered storage")
    check("1 KB = 1,000 bytes" in readme, "README states the unit the numbers use")

    s = json.loads(subprocess.run([sys.executable, str(KK), "size", "--msgs-per-min", "10000000", "--bytes", "1000",
                                   "--groups", "3", "--partitions", "20", "--per-consumer-msgs", "5000",
                                   "--compression", "3", "--json"], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL).stdout)
    for text, value in (("166,667", f"{round(s['avg_msgs_per_s']):,}"), ("833,333", f"{round(s['peak_msgs_per_s']):,}"),
                        ("302.4 TB", f"{s['retained_replicated_TB']:.1f} TB"), ("14.4 TB", f"{s['daily_logical_TB']:.1f} TB"),
                        ("≈ 475 TB", f"≈ {round(s['provisioned_TB'])} TB"), ("167 consumers", f"{s['consumers_per_group_needed']} consumers")):
        check(text == value and text in readme, f"README {text} matches kafka_kit size ({value})")

    imgs = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".heic"}]
    check(not imgs, f"no source sheet images committed {imgs}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
