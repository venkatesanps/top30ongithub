#!/usr/bin/env python3
"""rea_steps: step through a reference explainer with REA (github.com/morluto/rea) and keep the evidence.

REA is a free, MIT-licensed reverse-engineering tool; its browser scenarios drive a Chrome you have
installed, on your own computer. This helper writes the scenario and reads the result back. It
never runs REA or contacts anything itself.

  rea_steps.py scenario URL --steps 10 [--viewport 390x844] [--next-css SELECTOR] [--chrome PATH] -o phone.json
  npx -y rea-agents@7.0.0 capture-browser-scenario phone.json --json > phone.out.json      (you run this)
  rea_steps.py extract phone.out.json phone/      one PNG and one text block per step, plus steps.md

`extract` accepts the command's JSON output (it follows the retained Evidence file REA points to
when the result was too large to print) or the Evidence bundle itself. Standard library only.
"""
import argparse
import base64
import json
import re
import shutil
import sys
from pathlib import Path

CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Chromium.app/Contents/MacOS/Chromium",
           "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
KEEP = re.compile(r"^\s*- (heading|paragraph|text|img|button|link|status|listitem|cell|row)\b")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def find_chrome(given):
    if given:
        if not Path(given).exists():
            die(f"--chrome {given} doesn't exist")
        return given
    for c in CHROMES:
        if Path(c).exists():
            return c
    found = shutil.which("google-chrome") or shutil.which("chromium")
    if found:
        return found
    die("no Chrome-family browser found; pass --chrome /path/to/chrome")


def cmd_scenario(a):
    if not re.match(r"https?://", a.url):
        die("URL must start with http:// or https://")
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", a.viewport)
    if not m:
        die("--viewport must look like 390x844")
    if not 1 <= a.steps <= 60:
        die("--steps must be 1 to 60")
    actions = [{"step_id": "step-01", "action": "wait_for_timeout", "duration_ms": a.settle_ms + 600}]
    for i in range(2, a.steps + 1):
        actions += [{"step_id": f"click-{i:02d}", "action": "click",
                     "locator": {"kind": "css", "selector": a.next_css}, "timeout_ms": 10000},
                    {"step_id": f"step-{i:02d}", "action": "wait_for_timeout", "duration_ms": a.settle_ms}]
    scenario = {
        "browser": {"mode": "launch", "executable_path": find_chrome(a.chrome)},
        "start_url": {"url": a.url},
        "environment": {"viewport": {"width": int(m.group(1)), "height": int(m.group(2))}},
        "actions": actions,
        "capture": {"after_each_step": ["accessibility", "screenshot"], "at_end": ["url"]},
    }
    out = Path(a.out)
    if out.exists():
        die(f"{out} exists; not overwriting")
    out.write_text(json.dumps(scenario, indent=1) + "\n")
    print(f"wrote {out}: {a.steps} steps at {a.viewport}. Check it, then run:\n"
          f"  npx -y rea-agents@7.0.0 validate-browser-scenario {out} --json\n"
          f"  npx -y rea-agents@7.0.0 capture-browser-scenario {out} --json > {out.stem}.out.json\n"
          f"  python3 {Path(__file__).name} extract {out.stem}.out.json {out.stem}/")


def load_steps(path):
    d = json.loads(Path(path).read_text())
    if isinstance(d, dict) and "delivery" in d:
        nxt = d["delivery"].get("next", {}).get("arguments", {}).get("source", {})
        if nxt.get("path"):
            d = json.loads(Path(nxt["path"]).read_text())
        else:
            die("the output was summarized and points to no retained Evidence file; rerun with --detail complete")
    records = d.get("records") if isinstance(d, dict) else None
    result = records[0]["normalized_result"] if records else d.get("normalized_result", d)
    steps = result.get("steps")
    if not isinstance(steps, list):
        die(f"{path}: no browser-scenario steps found; is this capture-browser-scenario output?")
    return steps


def readable(tree):
    """Keep the lines a reader sees: headings, paragraphs, text, buttons, images, links."""
    lines = [l.rstrip() for l in tree.splitlines() if KEEP.match(l)]
    return "\n".join(lines)


def cmd_extract(a):
    steps = load_steps(a.result)
    out = Path(a.outdir)
    if out.exists() and any(out.iterdir()):
        die(f"{out} isn't empty")
    out.mkdir(parents=True, exist_ok=True)
    kept, md = 0, ["# Steps captured with REA", ""]
    for st in steps:
        sid = st.get("step_id", "")
        if not sid.startswith("step-") and not a.all:
            continue
        arts = st.get("artifacts", {})
        shot = (arts.get("screenshot") or {}).get("value") or {}
        acc = (arts.get("accessibility") or {}).get("value") or {}
        name = sid or f"index-{st.get('step_index')}"
        if shot.get("data_base64"):
            (out / f"{name}.png").write_bytes(base64.b64decode(shot["data_base64"]))
        text = readable(acc.get("text", ""))
        (out / f"{name}.txt").write_text(acc.get("text", ""))
        url = (st.get("after_url") or {}).get("url", "")
        md += [f"## {name}", "", f"- status: {st.get('status')}" + (f" ({st['error']})" if st.get("error") else ""),
               f"- url: {url}", f"- screenshot: {name}.png" if shot.get("data_base64") else "- screenshot: missing", "",
               "```", text or "(no accessibility text)", "```", ""]
        kept += 1
    (out / "steps.md").write_text("\n".join(md))
    failed = [s.get("step_id") for s in steps if s.get("status") not in ("completed", None)]
    print(f"wrote {kept} steps to {out}/ (steps.md, PNGs, full accessibility trees)"
          + (f"; steps that didn't complete: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scenario")
    s.add_argument("url"); s.add_argument("--steps", type=int, required=True)
    s.add_argument("--viewport", default="390x844"); s.add_argument("--next-css", default='button:has-text("Next")')
    s.add_argument("--settle-ms", type=int, default=1200); s.add_argument("--chrome")
    s.add_argument("-o", "--out", required=True); s.set_defaults(fn=cmd_scenario)
    s = sub.add_parser("extract")
    s.add_argument("result"); s.add_argument("outdir")
    s.add_argument("--all", action="store_true", help="also keep the moment right after each click")
    s.set_defaults(fn=cmd_extract)
    a = ap.parse_args(argv)
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
