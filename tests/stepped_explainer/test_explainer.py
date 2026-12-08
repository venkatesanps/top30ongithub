"""Tests for the stepped-explainer skill and the explainer-builder agent (plugins/top30-ui): the
starter and the example lint clean, step states resolve to the expected counters, the built page
bakes exactly those states, lint catches broken specs, the page carries its accessibility and
navigation features with no external loads, the committed example is current, and the teardown
keeps to the pattern without the reference's own lesson text.

python3 tests/stepped_explainer/test_explainer.py   (no dependencies, no network)
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-ui/skills/stepped-explainer"
X = SK / "scripts/explainer.py"
EX = SK / "examples/replay-duplicates.json"
sys.path.insert(0, str(SK / "scripts"))
import explainer  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, str(X), *map(str, args)], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=60)


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    spec = json.loads(EX.read_text())
    e, w = explainer.lint(json.loads(json.dumps(explainer.STARTER)))
    check(not e and not w, f"the starter lints clean {e} {w}")
    e, w = explainer.lint(spec)
    check(not e and not w, f"the example lints clean {e} {w}")

    states, problems = explainer.resolve(spec)
    seq = lambda cid: [s["counts"][cid] for s in states]
    check(not problems and len(states) == 9, "the example resolves to nine states")
    check(seq("landed") == [0, 0, 0, 2, 2, 2, 4, 2, 3], f"rows in the warehouse per step {seq('landed')}")
    check(seq("dups") == [0, 0, 0, 0, 0, 0, 2, 0, 0], f"duplicates per step {seq('dups')}")
    check(seq("down") == [0, 0, 0, 0, 1, 0, 0, 0, 0], f"services down per step {seq('down')}")

    page = explainer.build(spec)
    m = re.search(r"const STATES=(\[.*?\]), STR=", page)
    baked = json.loads(m.group(1)) if m else []
    check(baked == explainer.bake(spec), "the page bakes exactly the resolved states")
    check([b["counts"]["landed"] for b in baked] == seq("landed"), "baked counters match the lint's view")
    check((SK / "examples/replay-duplicates.html").read_text() == page, "the committed example page is current")

    for feature, why in (('aria-live="polite"', "step text and counters are announced"),
                         ("prefers-reduced-motion", "motion respects reduced-motion"),
                         ('"#step-"', "steps deep-link with #step-N"),
                         ('"ArrowRight"', "arrow keys move between steps"), ('"Home"', "Home and End jump"),
                         ('id="transcript"', "a transcript of every step"), ('id="langsel"', "a language switch"),
                         ("orientation:portrait", "a phone-portrait hint"),
                         ("orientation:landscape) and (max-height:520px)", "a compact sideways layout"),
                         ("min-height:44px", "buttons are at least 44px tall"), (":focus-visible", "visible focus")):
        check(feature in page, why)
    outside = re.sub(r"const SOURCES=\[.*?\];?", "", page)
    outside = re.sub(r'const STATES=.*?\n', "", outside)
    check("<script src" not in page and "@import" not in page and "https://" not in outside.replace("http://www.w3.org/2000/svg", ""),
          "the page loads nothing from the network")
    ta = re.search(r"STR=(\{.*?\}), KINDS=", page)
    strs = json.loads(ta.group(1)) if ta else {}
    check(set(strs) == {"en", "ta"} and strs["ta"]["chrome"]["next"] == "அடுத்து", "the Tamil translation and its buttons are baked in")

    def broken(mutate):
        s = json.loads(json.dumps(spec))
        mutate(s)
        return explainer.lint(s)

    e, _ = broken(lambda s: s["places"].append({"id": "x", "label": "X", "at": [1, 1], "size": [1, 1, 1]}))
    check(any("overlap" in x for x in e), "overlapping places are an error")
    e, _ = broken(lambda s: s["steps"][2]["move"].update({"ghost": "wh"}))
    check(any("ghost" in x and "isn't on the scene" in x for x in e), "moving a missing token is an error")
    e, _ = broken(lambda s: s["translations"]["ta"]["steps"].pop())
    check(any("translation ta: missing steps[9]" in x for x in e), "a partial translation is an error")
    e, _ = broken(lambda s: s["kinds"]["row"].update({"color": "teal"}))
    check(any("#rrggbb" in x for x in e), "a non-hex colour is an error")
    e, _ = broken(lambda s: s["steps"][0].update({"caption": "Orders."}))
    check(any("under 6 words" in x for x in e), "a caption too short to read alone is an error")
    e, _ = broken(lambda s: s["steps"][0].update({"animate": "fast"}))
    check(any("unknown field" in x for x in e), "an unknown step field is an error")
    _, w = broken(lambda s: s["counters"].append({"id": "fixed", "label": "warnings", "count": {"status": "warn"}}) or
                  s["translations"]["ta"]["counters"].update({"fixed": "இடங்கள்"}))
    check(any("fixed never changes" in x for x in w), "a counter that never changes is flagged")
    _, w = broken(lambda s: s["steps"][3].update({"caption": "The loader inserts both rows in about 200 ms on average."}))
    check(any("measured number" in x for x in w), "a measured number without a source is flagged")
    _, w = broken(lambda s: s["steps"][3].update({"caption": "This is where the loader inserts both rows."}))
    check(any("starts with 'This'" in x for x in w), "a caption that leans on the picture is flagged")
    _, w = broken(lambda s: s["kinds"]["row"].update({"color": "#dfe6e8"}))
    check(any("under 3:1" in x for x in w), "a token colour that vanishes on the paper is flagged")

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        r = run("new", t / "l.json")
        check(r.returncode == 0 and run("new", t / "l.json").returncode == 2, "new writes a starter once")
        r = run("build", t / "l.json", "-o", t / "l.html")
        check(r.returncode == 0 and (t / "l.html").exists(), "build writes the page")
        bad = json.loads((t / "l.json").read_text())
        bad["steps"][1]["move"] = {"nope": "log"}
        (t / "bad.json").write_text(json.dumps(bad))
        r = run("build", t / "bad.json", "-o", t / "bad.html")
        check(r.returncode == 2 and not (t / "bad.html").exists(), "build refuses a spec with lint errors")
        r = run("states", EX)
        check(" 7. Counted twice  [rows in the warehouse 4, duplicates 2, services down 0]" in r.stdout,
              "states prints each step's counters")

    teardown = (SK / "references/teardown.md").read_text()
    check(all(h in teardown for h in ("## Observed", "## Inferred", "## Not seen")), "the teardown separates observed, inferred and not seen")
    check("@DilumSanjaya" in teardown and "well-kept-secrets.vercel.app" in teardown, "the teardown credits and links the reference")
    for phrase in ("What Runs on Cryptography", "ECB Penguin", "stones", "Eve can read"):
        check(phrase.lower() not in teardown.lower() and phrase.lower() not in page.lower(),
              f"the reference's own text stays out ({phrase})")

    agent = (ROOT / "plugins/top30-ui/agents/explainer-builder.md").read_text()
    fm = dict(l.split(": ", 1) for l in agent.split("---")[1].strip().splitlines())
    check(fm.get("name") == "explainer-builder" and len(fm.get("description", "")) < 1024 and "Use when" in fm["description"],
          "the agent has a name and a description that says when")
    check("evidence ladder" in agent and "Text only" in agent and "not seen" in agent, "the agent climbs an evidence ladder and labels gaps")
    check((ROOT / "plugins/top30-ui/claude-ai/stepped-explainer.zip").exists(), "the skill has a Claude app zip")

    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
