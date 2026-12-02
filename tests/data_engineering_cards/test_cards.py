"""Tests for guide/data-engineering-explained: every card rebuilds byte for byte from its script,
passes figkit lint, credits the video, and is embedded in the README; the PDF is present and no
video frames are committed.

python3 tests/data_engineering_cards/test_cards.py   (no network)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/data-engineering-explained"
FK = ROOT / "plugins/top30-learn/skills/explainer-figures/scripts/figkit.py"
CARDS = ["0-map", "1-born", "2-moved", "3-stored", "4-cleaned", "5-used"]


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    readme = (G / "README.md").read_text()
    with tempfile.TemporaryDirectory() as td:
        for name in CARDS:
            out = Path(td) / f"{name}.svg"
            r = subprocess.run([sys.executable, str(FK), "build", str(G / "figures" / f"{name}.py"), "-o", str(out)],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL)
            committed = G / "figures" / f"{name}.svg"
            check(r.returncode == 0 and out.exists() and out.read_bytes() == committed.read_bytes(),
                  f"figures/{name}.svg rebuilds byte for byte {r.stderr[-200:]}")
            lint = subprocess.run([sys.executable, str(FK), "lint", str(committed)], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL)
            check(lint.returncode == 0 and "0 errors" in lint.stdout, f"{name} passes figkit lint")
            check("@sdw_online" in committed.read_text(), f"{name} credits the video")
            check(f"](figures/{name}.svg)" in readme, f"README embeds {name}")
    pdf = G / "data-engineering-explained.pdf"
    check(pdf.exists() and pdf.read_bytes()[:5] == b"%PDF-", "PDF of all six cards is present")
    check("data-engineering-explained.pdf" in readme and "x.com/sdw_online" in readme, "README links the PDF and the video")
    stray = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".mp4", ".mov", ".png", ".raw"}]
    check(not stray, f"no video frames or audio committed {stray}")
    for link in ("../snowflake-de-architecture/", "../../examples/nl-sql-assistant/",
                 "../../plugins/top30-learn/skills/explainer-figures/"):
        check((G / link).resolve().exists(), f"README link {link} resolves")

    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
