"""Checks the AI engineering in 9 concepts page: all nine concepts and three layers with the
post's wording, reduced-motion support, the credit, no external scripts or images, and that the
page parses and its script is wrapped.

python3 tests/ai_9_concepts/test_page.py   (no dependencies, no network)
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/ai-engineering-9-concepts"

CONCEPTS = {
    "Context engineering": "Decide what goes into the prompt and in what order.",
    "Embeddings": "Turn text into numbers, so similar meaning ends up close together.",
    "RAG": "Find the right pieces of your data and add them before the model answers.",
    "Tool calling": "The model asks for a function, your code checks it and runs it.",
    "MCP": "One standard way to plug in tools.",
    "Agents": "The hard part is knowing when to stop.",
    "Guardrails": "Check what goes in and what comes out.",
    "Evals": "A test set you run on every change, so you see what broke.",
    "Observability": "Log every step, so you see why it failed and what it cost.",
}


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts, self.imgs, self.h3 = [], [], []
        self._in_h3 = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script":
            self.scripts.append(a.get("src"))
        if tag == "img":
            self.imgs.append(a.get("src"))
        self._in_h3 = tag == "h3"

    def handle_data(self, data):
        if self._in_h3 and data.strip():
            self.h3.append(data.strip())
            self._in_h3 = False


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    html = (G / "index.html").read_text()
    p = P()
    p.feed(html)
    check(html.startswith("<!DOCTYPE html>") and "<title>AI Engineering in 9 Concepts</title>" in html, "doctype and title")
    check(p.h3 == list(CONCEPTS), f"nine concepts in order {p.h3}")
    for name, line in CONCEPTS.items():
        check(line in html, f"{name}: the post's wording")
    for layer in ("Knowledge", "Action", "Reliability"):
        check(f">{layer} <span>" in html, f"layer {layer}")
    check("Production lives in <em>the third</em>" in html, "closing line")
    check("@undefinedKi" in html and "examples" in html, "credit and sample-numbers note")
    check("prefers-reduced-motion" in html and "matchMedia('(prefers-reduced-motion: reduce)')" in html,
          "reduced motion handled in CSS and script")
    check(p.scripts == [None], "one inline script, nothing loaded from elsewhere")
    check(not p.imgs and not re.search(r"https?://(?!fonts\.(googleapis|gstatic)\.com|www\.w3\.org)", html),
          "no external images or hosts except Google Fonts")
    script = html.split("<script>")[1].split("</script>")[0].strip()
    check(script.startswith("{") and script.endswith("}"), "script wrapped in a block")
    check(html.count('role="img"') == 9, "every panel has a text description")
    readme = (G / "README.md").read_text()
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"README link {target} resolves")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
