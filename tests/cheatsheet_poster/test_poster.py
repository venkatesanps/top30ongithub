"""Checks the cheatsheet-poster skill: lint rules, series checks, rendering, examples.

python3 tests/cheatsheet_poster/test_poster.py   (standard library, no network, no browser)
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-learn/skills/cheatsheet-poster"
sys.path.insert(0, str(SK / "scripts"))
import poster  # noqa: E402

EX = SK / "examples/ai-eng-notes"


def rules(findings, sev=None):
    return {f["rule"] for f in findings if sev is None or f["severity"] == sev}


def main():
    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    specs = [(p.name, json.loads(p.read_text())) for p in sorted(EX.glob("0*.json"))]
    check(len(specs) == 3, f"three example sheets, got {len(specs)}")
    for name, s in specs:
        f = poster.lint_poster(s, name)
        check(not rules(f, "error") and not rules(f, "warning"), f"{name} lints clean: {f}")
        svg1, h = poster.render_poster(s)
        svg2, _ = poster.render_poster(copy.deepcopy(s))
        check(svg1 == svg2, f"{name} renders deterministically")
        check(svg1.startswith("<svg") and "<title>" in svg1 and 'role="img"' in svg1, f"{name} svg header")
        check(1.0 <= h / poster.W <= 2.0, f"{name} aspect {h / poster.W:.2f}")
        check((EX / "out" / (Path(name).stem + ".svg")).read_text() == svg1, f"{name}: out/ SVG is stale, re-run series")
    check(not rules(poster.lint_series(specs), "error"), "example series has no series errors")
    series = json.loads((EX / "series.json").read_text())
    cover = poster.render_cover(series, specs)
    check("Contents" in cover and "Tokens + Cost" in cover, "cover lists contents")

    base = json.loads(json.dumps(poster.TEMPLATE))
    check(not rules(poster.lint_poster(base), "error"), f"template has no errors: {poster.lint_poster(base)}")

    def mutate(fn):
        s = copy.deepcopy(base)
        fn(s)
        return poster.lint_poster(s)

    check("P01" in rules(mutate(lambda s: s.pop("title")), "error"), "missing title")
    check("P08" in rules(mutate(lambda s: s["rows"][0][0].update(kind="nope")), "error"), "unknown kind")
    check("P06" in rules(mutate(lambda s: s["rows"][1][0].update(steps=s["rows"][1][0]["steps"][:1])), "error"), "one-step flow")
    check("P05" in rules(mutate(lambda s: s["rows"][2][0]["rows"].append(["only one"])), "error"), "ragged table")
    check("P09" in rules(mutate(lambda s: s["rows"][0][1].update(title="An extraordinarily long panel title that cannot fit")), "error"), "wide title")
    check("P04" in rules(mutate(lambda s: s["rows"][0][1].update(items=["word " * 30])), "warning"), "long item")
    check("P07" in rules(mutate(lambda s: s["rows"][1][0]["steps"][0].update(icon="unicorn")), "warning"), "unknown icon")
    check("P10" in rules(mutate(lambda s: (s.pop("sources"), s["rows"][0][1]["items"].append("Cuts cost by 40%"))), "warning"), "number without source")
    check("P11" in rules(mutate(lambda s: s["rows"][0][1]["items"].append("Works with GPT-4o and Claude 3")), "warning"), "dated models")
    check("P11" not in rules(mutate(lambda s: (s["rows"][0][1]["items"].append("Works with GPT-4o"), s.update(as_of="2026-12")))), "as_of silences P11")
    check("P17" in rules(mutate(lambda s: s["rows"][0][1]["items"].append("Use the the cache")), "warning"), "doubled word")
    check("P17" not in rules(mutate(lambda s: s["rows"][0][1]["items"].extend(["ends with cache", "cache first"]))), "no doubled word across items")
    check("P14" in rules(mutate(lambda s: s["rows"][0][1].update(title="What is it?")), "warning"), "duplicate panel title")
    check("P18" in rules(mutate(lambda s: s.update(theme={"title1": "#f5f5a0"})), "warning"), "low-contrast title colour")
    check("P16" in rules(mutate(lambda s: s["rows"].extend([[{"title": f"Extra {i}", "kind": "checks", "items": ["a"] * 8}] for i in range(9)])), "warning"), "too tall")
    check("P13" in rules(mutate(lambda s: (s["rows"][0][0].pop("key"), s["rows"][2].pop()))), "no takeaway")

    a = copy.deepcopy(base)
    b = copy.deepcopy(base)
    sr = rules(poster.lint_series([("a.json", a), ("b.json", b)]))
    check({"S01", "S03"} <= sr, f"duplicate number and copied panels: {sr}")
    b["number"] = 3
    check("S02" in rules(poster.lint_series([("a.json", a), ("b.json", b)])), "gap in numbering")
    for r in b["rows"]:
        for p in r:
            p["reuse"] = True
    check("S03" not in rules(poster.lint_series([("a.json", a), ("b.json", b)])), "reuse silences S03")

    # widths: a single long word in the first column never overflows its column
    cw = poster.table_widths(["Metric", "Meaning"], [["Precision@k", "x"]], 400, [10, 10])
    check(cw[0] >= poster.tw("Precision@k", 15, True, 0.6) + 18, f"column min width {cw}")

    skill = (SK / "SKILL.md").read_text()
    check(skill.startswith("---\nname: cheatsheet-poster\n"), "frontmatter")
    for ref in ("references/method.md", "references/panels.md", "examples/ai-eng-notes/"):
        check(ref in skill, f"SKILL.md links {ref}")
    panels_doc = (SK / "references/panels.md").read_text()
    for k in poster.KINDS:
        check(f"`{k}`" in panels_doc, f"panels.md documents {k}")
    check(", ".join(sorted(poster.ICONS)) + "." in panels_doc.replace("\n", " "), "panels.md icon list matches ICONS")
    agent = (ROOT / "plugins/top30-learn/agents/cheatsheet-reviewer.md").read_text()
    check("tools: Read, Glob, Grep, Bash" in agent and "poster.py series" in agent, "reviewer agent")
    check((ROOT / "plugins/top30-learn/claude-ai/cheatsheet-poster.zip").exists(), "claude-ai zip")

    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("cheatsheet-poster: all checks passed")


if __name__ == "__main__":
    main()
