#!/usr/bin/env python3
"""Checks the AI words guide and its data-team page: the glossary between the markers matches what
jargon.py renders from terms.json, every corrections row has a verdict and a source or
"(how it works)", local links and anchors resolve, four self-checks, no card images or text copied,
and the data-team page cites its platform facts.

python3 tests/ai_words_guide/test_guide.py   (no dependencies, no network)
"""
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/ai-words"
J = ROOT / "plugins/top30-aieng/skills/jargon-check/scripts/jargon.py"


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    team = (G / "data-team.md").read_text()
    rendered = subprocess.run([sys.executable, str(J), "glossary", "--base", "../../"], capture_output=True,
                              text=True, check=True).stdout
    block = readme.split("<!-- glossary:start -->\n", 1)[1].split("<!-- glossary:end -->", 1)[0]
    check(block == rendered, "glossary block matches terms.json (regenerate with jargon.py glossary --base ../../)")
    check(block.count("- **") == 58, "58 terms in the guide")

    table = readme.split("## What the cards get wrong or leave thin", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in table.splitlines() if r.startswith("|") and not r.startswith("|---") and "The cards say" not in r]
    check(len(rows) >= 8, f"corrections table has {len(rows)} rows")
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        check(len(cells) == 3 and cells[2], f"row has a verdict: {cells[0][:50]}")
        check("https://" in cells[1] or "(how it works)" in cells[1], f"row cites a source or says how it works: {cells[0][:50]}")
    for word in ("Temperature", "Mixture of experts", "Knowledge cutoff", "Weights"):
        check(any(r.startswith(f"| {word}") for r in rows), f"correction for {word}")

    for name, text in (("README.md", readme), ("data-team.md", team)):
        for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", text):
            check((G / target).exists(), f"{name}: link {target} resolves")
        anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", text):
            check(anchor in anchors, f"{name}: anchor #{anchor} resolves")
    check(readme.count("<details>") == 4, "four self-check scenarios")

    media = [p.name for p in G.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}]
    check(not media, f"no card images committed {media}")
    for phrase in ("You'll hear", "Same app, new model", "Think USB-C, but for tools", "Training costs once"):
        check(phrase.lower() not in (readme + team).lower(), f"card text not copied: {phrase!r}")

    for needle in ("VECTOR", "AI_EMBED", "VECTOR_COSINE_SIMILARITY", "VECTOR_SEARCH", "AI.GENERATE_EMBEDDING",
                   "docs.snowflake.com", "docs.cloud.google.com", "batch-processing", "2310.06816",
                   "model and version", "classification", "golden"):
        check(needle in team, f"data-team page covers {needle}")
    r = subprocess.run([sys.executable, str(J), "check", "--fail-on", "check", str(G / "README.md"), str(G / "data-team.md")],
                       capture_output=True, text=True)
    check(r.returncode == 0, "the guide passes its own jargon check")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
