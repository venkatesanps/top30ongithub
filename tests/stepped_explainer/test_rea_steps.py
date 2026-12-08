"""Tests for stepped-explainer's rea_steps.py: the REA browser scenario it writes (clicks, settles,
viewport, captures) and extracting per-step screenshots and text from a REA result, including one
REA summarized to a retained Evidence file. Uses a synthetic result; no REA, Chrome or network.

python3 tests/stepped_explainer/test_rea_steps.py
"""
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
H = ROOT / "plugins/top30-ui/skills/stepped-explainer/scripts/rea_steps.py"
PNG = base64.b64encode(bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                                     "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")).decode()


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(H), *map(str, args)], capture_output=True, text=True, cwd=cwd,
                          stdin=subprocess.DEVNULL, timeout=60)


def step(sid, url, text, status="completed"):
    return {"step_id": sid, "status": status, "error": None if status == "completed" else "timeout",
            "after_url": {"url": url},
            "artifacts": {"screenshot": {"state": "captured", "value": {"data_base64": PNG, "media_type": "image/png"}},
                          "accessibility": {"state": "captured", "value": {"text": text}}}}


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        chrome = t / "chrome"
        chrome.write_text("")
        r = run("scenario", "https://example.com/lesson", "--steps", "3", "--viewport", "844x390",
                "--chrome", chrome, "-o", t / "s.json")
        s = json.loads((t / "s.json").read_text()) if r.returncode == 0 else {}
        ids = [a["step_id"] for a in s.get("actions", [])]
        check(ids == ["step-01", "click-02", "step-02", "click-03", "step-03"], f"scenario clicks then settles each step {ids}")
        check(s.get("environment", {}).get("viewport") == {"width": 844, "height": 390}, "the viewport is set")
        check(s.get("actions", [{}, {}])[1].get("locator") == {"kind": "css", "selector": 'button:has-text("Next")'},
              "the Next button is found by its text by default")
        check(s.get("capture", {}).get("after_each_step") == ["accessibility", "screenshot"], "text and a screenshot after every step")
        check(s.get("browser") == {"mode": "launch", "executable_path": str(chrome)}, "REA launches the named Chrome")
        check(run("scenario", "https://example.com", "--steps", "3", "--chrome", chrome, "-o", t / "s.json").returncode == 2,
              "scenario never overwrites")
        check(run("scenario", "ftp://x", "--steps", "3", "--chrome", chrome, "-o", t / "x.json").returncode == 2, "only http(s) URLs")
        check(run("scenario", "https://x.com", "--steps", "3", "--viewport", "big", "--chrome", chrome, "-o", t / "y.json").returncode == 2,
              "a malformed viewport is refused")

        tree = ('- document:\n  - main:\n    - heading "Lesson" [level=1]\n    - text: duplicates 2\n'
                '    - navigation "Steps":\n      - /url: "#step-2"\n    - paragraph: The loader crashes.\n  - button "Next: Replay"\n')
        evidence = {"records": [{"normalized_result": {"steps": [
            step("scenario_start", "https://example.com/lesson", tree),
            step("step-01", "https://example.com/lesson#step-1", tree),
            step("click-02", "https://example.com/lesson#step-1", tree),
            step("step-02", "https://example.com/lesson#step-2", tree, status="failed")]}}]}
        ev = t / "evidence.json"
        ev.write_text(json.dumps(evidence))
        out = t / "result.json"
        out.write_text(json.dumps({"summary": {}, "delivery": {"next": {"arguments": {"source": {"kind": "evidence-file", "path": str(ev)}}}}}))
        r = run("extract", out, t / "phone")
        files = sorted(p.name for p in (t / "phone").iterdir())
        check(files == ["step-01.png", "step-01.txt", "step-02.png", "step-02.txt", "steps.md"],
              f"extract keeps only the settled steps and follows REA's retained Evidence file {files}")
        check((t / "phone/step-01.png").read_bytes()[:8] == bytes.fromhex("89504e470d0a1a0a"), "screenshots are real PNGs")
        md = (t / "phone/steps.md").read_text()
        check('heading "Lesson"' in md and "paragraph: The loader crashes." in md and "/url" not in md,
              "steps.md keeps what a reader sees and drops link targets")
        check(r.returncode == 1 and "didn't complete: step-02" in r.stdout and "status: failed (timeout)" in md,
              "a step that failed is reported, not hidden")
        r = run("extract", ev, t / "phone2")
        check(r.returncode == 1 and (t / "phone2/steps.md").exists(), "extract also reads the Evidence bundle directly")
        check(run("extract", ev, t / "phone").returncode == 2, "extract refuses a non-empty folder")
        (t / "bad.json").write_text(json.dumps({"records": [{"normalized_result": {"targets": []}}]}))
        check(run("extract", t / "bad.json", t / "x").returncode == 2, "a result without steps is refused")

    skill = (ROOT / "plugins/top30-ui/skills/stepped-explainer/SKILL.md").read_text()
    agent = (ROOT / "plugins/top30-ui/agents/explainer-builder.md").read_text()
    check("rea-agents@7.0.0 capture-browser-scenario" in skill and "rea_steps.py" in agent and "fake copies" in agent,
          "the skill and agent use REA, pinned, with the install warning")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
