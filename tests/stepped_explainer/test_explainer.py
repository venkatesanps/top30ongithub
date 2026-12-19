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
    check(seq("landed") == [0, 0, 0, 2, 2, 2, 2, 2, 3], f"orders landed per step {seq('landed')}")
    check(seq("dups") == [0, 0, 0, 0, 0, 0, 2, 0, 0], f"duplicates per step {seq('dups')}")
    check(seq("down") == [0, 0, 0, 0, 1, 0, 0, 0, 0], f"loader down per step {seq('down')}")
    check("analyst" not in states[5]["visible"] and "analyst" in states[6]["visible"], "the analyst appears at step 7")
    check(states[4]["links"]["l3"] == "broken" and states[5]["links"]["l3"] == "open", "the loader link breaks at the crash and recovers")
    check("l4" not in states[5]["links"] and states[6]["links"]["l4"] == "open", "a link appears with its places")

    page = explainer.build(spec)
    m = re.search(r"const STATES=(\[.*?\]), STR=", page)
    baked = json.loads(m.group(1)) if m else []
    check(baked == explainer.bake(spec), "the page bakes exactly the resolved states")
    cards = lambda i: {c["id"]: (c["key"], c["val"], c["tone"]) for c in baked[i]["cards"]}
    check(cards(0)["dups"] == ("not_yet", None, "") and cards(3)["dups"] == ("number", 0, "good"), "duplicates show a dash until step 4")
    check(cards(6)["dups"] == ("number", 2, "bad"), "two duplicates turn the card red")
    check(cards(4)["down"] == ("yes", None, "bad") and cards(5)["down"] == ("no", None, "good"), "a yes/no counter with good and bad tones")
    check(cards(7)["landed"] == ("of", [2, 3], "") and cards(8)["landed"] == ("of", [3, 3], "good"), "a fraction goes green when complete")
    check(baked[6]["flow"] == ["l3", "l4"] and [n["tone"] for n in baked[6]["notes"]] == ["bad"], "step 7 bakes its flows and note")
    check(baked[8]["card"] == ["bad", "warn", "good"] and baked[7]["card"] is None, "the recap scorecard bakes on the last step only")
    check((SK / "examples/replay-duplicates.html").read_text() == page, "the committed example page is current")

    for feature, why in (('aria-live="polite"', "step text and counters are announced"),
                         ("prefers-reduced-motion", "motion respects reduced-motion"),
                         ('"#step-"', "steps deep-link with #step-N"),
                         ('"ArrowRight"', "arrow keys move between steps"), ('"Home"', "Home and End jump"),
                         ('id="transcript"', "a transcript of every step"), ('id="langsel"', "a language switch"),
                         ("orientation:portrait", "a phone-portrait hint"),
                         ("orientation:landscape) and (max-height:520px)", "a compact sideways layout"),
                         ("min-height:44px", "buttons are at least 44px tall"), (":focus-visible", "visible focus"),
                         ('id="pause"', "a pause button for the flows"), ('id="replay"', "a replay button"),
                         ('id="full"', "a full-screen button"), ('id="theme"', "a light/dark toggle"),
                         ("prefers-color-scheme:dark", "dark mode follows the system"), ('id="nextlabel"', "the Next button names the next step"),
                         ('id="labels"', "labels draw above blocks"), ("<animateMotion", "messages travel along links"),
                         ('id="scorecard"', "a recap scorecard over the scene"), ('id="scorecard2"', "and in the step panel when sideways"),
                         ("st.card?", "the transcript includes the scorecard")):
        check(feature in page, why)
    outside = re.sub(r"const SOURCES=\[.*?\];?", "", page)
    outside = re.sub(r'const STATES=.*?\n', "", outside)
    check("<script src" not in page and "@import" not in page and "https://" not in outside.replace("http://www.w3.org/2000/svg", ""),
          "the page loads nothing from the network")
    ta = re.search(r"STR=(\{.*?\}), KINDS=", page)
    strs = json.loads(ta.group(1)) if ta else {}
    check(set(strs) == {"en", "ta"} and strs["ta"]["chrome"]["next"] == "அடுத்து: {t}" and strs["ta"]["steps"][6]["notes"] == ["வருவாய் இரட்டிப்பு"],
          "the Tamil translation, its notes and its buttons are baked in")

    def broken(mutate):
        s = json.loads(json.dumps(spec))
        mutate(s)
        return explainer.lint(s)

    e, _ = broken(lambda s: s["places"].append({"id": "x", "label": "X", "at": [1, 1], "size": [1, 1, 1]}))
    check(any("overlap" in x for x in e), "overlapping places are an error")
    e, _ = broken(lambda s: s["steps"][3].update({"flow": ["l4"]}))
    check(any("flow on link 'l4', which isn't visible yet" in x for x in e), "a flow on a link that hasn't appeared is an error")
    e, _ = broken(lambda s: s["steps"][0]["notes"].append({"at": "analyst", "text": "hello there"}))
    check(any("note at 'analyst', which isn't visible yet" in x for x in e), "a note on a place that hasn't appeared is an error")
    e, _ = broken(lambda s: s["steps"][2]["move"].update({"r3": "analyst"}))
    check(any("which isn't visible yet" in x and "r3" in x for x in e), "a token can't sit on a place that hasn't appeared")
    e, _ = broken(lambda s: s["counters"][0].update({"of": 1}))
    check(any("goes above its 'of'" in x for x in e), "a fraction that overflows is an error")
    _, w = broken(lambda s: s["steps"][0]["notes"][0].update({"text": "three brand new orders just arrived here"}))
    check(any("over 6 words" in x for x in w), "a long note is flagged")
    e, _ = broken(lambda s: s["translations"]["ta"]["steps"][8]["card"]["rows"].pop())
    check(any("steps[9].card" in x for x in e), "an untranslated scorecard is an error")
    e, _ = broken(lambda s: s["steps"][8]["card"].update({"rows": s["steps"][8]["card"]["rows"][:1]}))
    check(any("2 to 6 rows" in x for x in e), "a one-row scorecard is an error")
    e, _ = broken(lambda s: s["steps"][8]["card"]["rows"][0].update({"tone": "great"}))
    check(any("card row tone" in x for x in e), "an unknown verdict tone is an error")
    e, _ = broken(lambda s: s["translations"]["ta"]["steps"][0].update({"notes": []}))
    check(any("steps[1].notes" in x for x in e), "untranslated notes are an error")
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
    _, w = broken(lambda s: s["kinds"]["row"].update({"color": "#eef3f5"}))
    check(any("under 3:1 against the light panel" in x for x in w), "a token colour that vanishes on the light panel is flagged")
    _, w = broken(lambda s: s["kinds"]["row"].pop("dark"))
    check(any("under 3:1 against the dark panel" in x for x in w), "a token colour without a dark variant is checked against dark")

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
        check(" 7. Counted twice  [orders landed 2 of 3, duplicates 2 (bad), loader down no (good)]" in r.stdout
              and "note at analyst (bad): revenue doubled" in r.stdout and "flow: l3, l4" in r.stdout,
              "states prints each step's counters, flows and notes")

    teardown = (SK / "references/teardown.md").read_text()
    check(all(h in teardown for h in ("## Observed", "## Inferred", "## Not seen")), "the teardown separates observed, inferred and not seen")
    check("@DilumSanjaya" in teardown and "well-kept-secrets.vercel.app" in teardown, "the teardown credits and links the reference")
    check("## Observed" in teardown and "screenshots" in teardown, "the teardown records the screenshot evidence")
    for phrase in ("What Runs on Cryptography", "ECB Penguin", "stones", "Eve can read", "Everything talks", "four stones", "Brute force"):
        check(phrase.lower() not in teardown.lower() and phrase.lower() not in page.lower(),
              f"the reference's own text stays out ({phrase})")

    agent = (ROOT / "plugins/top30-ui/agents/explainer-builder.md").read_text()
    fm = dict(l.split(": ", 1) for l in agent.split("---")[1].strip().splitlines())
    check(fm.get("name") == "explainer-builder" and len(fm.get("description", "")) < 1024 and "Use when" in fm["description"],
          "the agent has a name and a description that says when")
    check("evidence ladder" in agent and "Text only" in agent and "not seen" in agent, "the agent climbs an evidence ladder and labels gaps")
    check((ROOT / "plugins/top30-ui/claude-ai/stepped-explainer.zip").exists(), "the skill has a Claude app zip")

    # OS Visualized extras: kinds, blocks, goals, camera zoom
    sp = json.loads(EX.read_text())
    baked = explainer.bake(sp)
    base = [round(v, 1) for v in explainer.bounds(sp)]
    zi = [i for i, st in enumerate(sp["steps"]) if st.get("zoom")]
    check(zi and all(baked[i]["view"][2] < base[2] for i in zi), "zoom steps get a tighter camera view")
    check(all(baked[i]["view"] == base for i, st in enumerate(sp["steps"]) if not st.get("zoom")), "steps without zoom keep the full view")
    for i in zi:
        v = baked[i]["view"]
        check(v[0] >= base[0] - .2 and v[1] >= base[1] - .2 and v[0] + v[2] <= base[0] + base[2] + .2 and v[1] + v[3] <= base[1] + base[3] + .2,
              f"step {i + 1} camera stays inside the scene")
    bad = json.loads(EX.read_text())
    bad["steps"][0]["kind"] = "story"
    bad["steps"][1]["blocks"] = [{"type": "callout", "tone": "loud", "text": "four words are here"}, {"type": "number", "value": "9"}]
    bad["steps"][2]["zoom"] = 2
    bad["steps"][2].pop("focus", None)
    bad["lesson"]["goals"] = [{"text": "Too late", "step": 99}, {"text": "Fine", "step": 2}]
    e, w = explainer.lint(bad)
    joined = " | ".join(e)
    for needle in ("kind must be", "callout tone", "number block needs", "zoom needs focus", "isn't a step"):
        check(needle in joined, f"lint catches: {needle}")
    page = explainer.build(sp)
    for needle in ('id="goals"', 'id="tag"', "explainer-step", "setView(", "const md=", "embed"):
        check(needle in page, f"page carries {needle}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
