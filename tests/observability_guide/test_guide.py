"""Checks the logging and monitoring platform study guide: the flashcard deck lints clean and its
rendered files are current, both figures rebuild byte for byte from their scripts, the README's
local links resolve and its worked numbers add up, and no source sheet images are committed.

python3 tests/observability_guide/test_guide.py   (no dependencies, no network)
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/observability-platform"
FC = ROOT / "plugins/top30-learn/skills/flashcards/scripts/flashcards.py"
FK = ROOT / "plugins/top30-learn/skills/explainer-figures/scripts/figkit.py"
FIGS = ["incident-walkthrough", "burn-rate-alerts"]


def main():
    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    r = subprocess.run([sys.executable, str(FC), "lint", str(G / "deck.json")], capture_output=True, text=True)
    check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, f"deck lints clean: {r.stdout}{r.stderr}")
    n = re.search(r"(\d+) cards", r.stdout)
    readme = (G / "README.md").read_text()
    check(n and f"{n.group(1)} cards" in readme, "README states the real card count")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        subprocess.run([sys.executable, str(FC), "render", str(G / "deck.json"), "-o", str(td / "fc"),
                        "--formats", "anki,print,study,md"], capture_output=True, text=True, check=True)
        for f in sorted((td / "fc").iterdir()):
            have = G / "flashcards" / f.name
            check(have.exists() and have.read_bytes() == f.read_bytes(), f"flashcards/{f.name} is stale")
        for name in FIGS:
            out = td / f"{name}.svg"
            r = subprocess.run([sys.executable, str(FK), "build", str(G / "figures" / f"{name}.py"), "-o", str(out)],
                               capture_output=True, text=True)
            check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, f"{name} lints clean: {r.stdout}{r.stderr}")
            committed = G / "figures" / f"{name}.svg"
            check(committed.exists() and out.exists() and out.read_bytes() == committed.read_bytes(),
                  f"figures/{name}.svg is stale: rebuild it with figkit.py build")
            check(f"figures/{name}.svg" in readme, f"README embeds figures/{name}.svg")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"README link {target} resolves")
    check(readme.count("<details>") == 8, "eight self-check scenarios")
    check("## What's changed since the sheets" in readme and "Span Event API" in readme and "Profiles" in readme,
          "the corrections section covers span events and profiles")

    # worked numbers in the README add up
    check(10_000 * 100 == 1_000_000 and 1_000_000 * 500 == 500_000_000, "log events and bandwidth")
    check(round(500 * 86_400 / 1e6, 1) == 43.2 and "43.2 TB/day" in readme, "43.2 TB/day")
    check(round(100_000 / 15) == 6_667 and round(100_000 / 15 * 86_400 / 1e6) == 576 and "576M/day" in readme, "metric samples")
    check(10_000 * 10 * 86_400 == 8_640_000_000 and "8.64B spans/day" in readme, "spans a day")
    check(round(30 * 24 * 60 * 0.001, 1) == 43.2 and "43.2 minutes" in readme, "error budget as time")
    check(50 * 3 * 5 * 200 == 150_000 and 150_000 * 1_000_000 == 150_000_000_000, "cardinality example")
    check(round(0.0144 / 0.001, 1) == 14.4 and "14.4" in readme, "burn rate example")
    for burn, hours, share in ((14.4, 1, 0.02), (6, 6, 0.05), (1, 72, 0.10)):
        check(abs(burn * hours / 720 - share) < 1e-9, f"{burn}x over {hours} h spends {share:.0%} of a 30-day budget")

    images = [p for p in G.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    check(not images, f"no images committed (the source sheets aren't ours): {images}")

    if fails:
        print(f"FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("ok - observability guide: deck, figures, links, worked numbers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
