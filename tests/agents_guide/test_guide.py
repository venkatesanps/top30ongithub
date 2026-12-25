"""Checks the "Getting dangerously good with AI agents" study guide: the deck lints clean and its
rendered files are current, the README states the real card count, has all eight parts, the
corrections table cites a source link for every row, local links and anchors resolve, the
self-check has eight scenarios, every top30 skill it names exists, and no video frames or sponsor
copy are committed.

python3 tests/agents_guide/test_guide.py   (no dependencies, no network)
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/agents-dangerously-good"
FC = ROOT / "plugins/top30-learn/skills/flashcards/scripts/flashcards.py"
PARTS = ("agents", "briefs", "memory", "skills", "evals", "taste", "more agents", "safety")


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    r = subprocess.run([sys.executable, str(FC), "lint", str(G / "deck.json")], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, f"deck lints clean {r.stdout[-200:]}")
    n = re.search(r"(\d+) cards", r.stdout)
    check(bool(n) and f"{n.group(1)} cards" in readme, "README states the real card count")

    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable, str(FC), "render", str(G / "deck.json"), "-o", td, "--formats", "anki,print,study,md"],
                       capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        for f in sorted(Path(td).iterdir()):
            have = G / "flashcards" / f.name
            check(have.exists() and have.read_bytes() == f.read_bytes(), f"flashcards/{f.name} is current")

    heads = re.findall(r"^## Part (\d): (.+)$", readme, re.M)
    check([int(h[0]) for h in heads] == list(range(1, 9)), "eight numbered parts")
    for (num, title), want in zip(heads, PARTS):
        check(title.lower().startswith(want), f"part {num} is about {want}")
    for body in re.split(r"^## Part \d", readme, flags=re.M)[1:]:
        body = body.split("\n## ")[0]
        check("**In top30:**" in body, f"part '{body.splitlines()[0].strip(': ')}' says which top30 skill does it")

    table = readme.split("## Checks and corrections", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in table.splitlines() if l.startswith("|") and not l.startswith("|---") and "The video says" not in l]
    check(len(rows) >= 12, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "Secondary" in cells[1], f"row cites a source: {cells[0][:50]}")
    for needle in ("2602.11988", "2512.08296", "snyk.io", "vercel.com/blog", "autoresearch", "lethal-trifecta",
                   "multi-agent-research-system", "tool-search"):
        check(needle in readme, f"cites {needle}")
    check("5 questions" in readme and "81%" in readme and "estimate" in readme and "defers MCP" in readme,
          "names the four context fixes: tiny benchmark, the multi-agent upside, an estimate, MCP deferral")

    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"README link {target} resolves")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
        check(anchor in anchors, f"README anchor #{anchor} resolves")
    check(readme.count("<details>") == 8, "eight self-check scenarios")

    for skill in re.findall(r"`([a-z][a-z0-9-]+)`", readme):
        if (ROOT / "plugins").glob(f"*/skills/{skill}") and any((ROOT / "plugins").glob(f"*/skills/{skill}/SKILL.md")):
            continue
        if skill in {"init", "interview", "check", "brief", "new-brief", "lint", "lock", "run", "compare", "inventory",
                     "agree", "loop-start", "loop-step", "flashcards", "taste.md"}:
            continue
        check(any((ROOT / "plugins").glob(f"*/agents/{skill}.md")), f"`{skill}` is a top30 skill or agent")
    check("Isenberg" in readme, "credits the video's author")

    banned = ("Neon", "sponsor")
    found = [b for b in banned if b.lower() in readme.lower() or b.lower() in (G / "deck.json").read_text().lower()]
    check(not found, f"no sponsor copy {found}")
    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".gif"}]
    check(not media, f"no video frames or video committed {media}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
