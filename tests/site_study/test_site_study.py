"""Checks the site-study skill (plugins/top30-ui/skills/site-study) and the site-cloner agent:
the brief from the real zeromark.io probe, the lint against pages that do and don't carry the
source's brand, the field guide home page built from the study, and the agent's two modes.

python3 tests/site_study/test_site_study.py   (no network)
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SKILL = ROOT / "plugins/top30-ui/skills/site-study"
SCRIPT = SKILL / "scripts/study_report.py"
PROBE = Path(__file__).resolve().parent / "fixtures/zeromark-io.json"
AGENT = ROOT / "plugins/top30-ui/agents/site-cloner.md"
HOME = ROOT / "guide/home/index.html"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        r = run("brief", PROBE, "--out", tmp / "s")
        check(r.returncode == 0, "brief runs on the zeromark.io probe")
        study = json.loads((tmp / "s/study.json").read_text())
        css = (tmp / "s/tokens.css").read_text()
        md = (tmp / "s/design-brief.md").read_text()
        pal = study["palette"]
        check(pal.get("--bg") == "#faf7f0", "paper background found")
        check(pal.get("--surface") == "#fffdf8", "card surface found (near-white isn't mistaken for a vivid colour)")
        check(pal.get("--text") == "#1c1917", "ink text found")
        check(pal.get("--accent") == "#f0472c", "source accent found when not overridden")
        check(pal.get("--line") in ("#e2dacb", "#e7e0d3"), "hairline border found")
        check("Akmorn Grotesque" in study["fonts"]["licensed_or_unknown"], "licensed display font flagged")
        check("Source Serif 4" in study["fonts"]["open"] and "Space Grotesk" in study["fonts"]["open"], "open fonts recognised, weight ranges stripped")
        check("ZeroMark" in study["leave_out"]["brand_words"] and "Zero Mark" in study["leave_out"]["brand_words"], "brand words, including the split form")
        check(study["leave_out"]["class_prefixes"] == ["zm-"], "class prefix to avoid")
        check("--font-mono: \"IBM Plex Mono\"" in css and "--radius-card: 14px" in css, "tokens.css carries type and shape")
        check("Akmorn" not in css and "zeromark" not in css.split("*/", 1)[1].lower(), "tokens.css names no licensed font or brand")
        for h in ("## Palette by role", "## Type", "## Components", "## Layout", "## Motion", "## Leave out"):
            check(h in md, f"brief has '{h}'")

        r = run("brief", PROBE, "--out", tmp / "o", "--accent", "#2f4fd6")
        o = json.loads((tmp / "o/study.json").read_text())
        check(o["palette"]["--accent"] == "#2f4fd6" and o["accent_overridden"], "--accent replaces the source's accent")
        check(run("brief", PROBE, "--out", tmp / "x", "--accent", "nope").returncode != 0, "a bad --accent is refused")

        bad = tmp / "bad.html"
        bad.write_text('<style>.zm-card{} @keyframes zm-rise{} h1{font-family:"Akmorn Grotesque"}</style>'
                       '<img src="https://www.zeromark.io/og-card.png"><h1>ZeroMark</h1><p>Four things, one pile of saves.</p>')
        r = run("lint", bad, PROBE)
        check(r.returncode == 1, "lint fails a page that copies the source")
        for kind in ("brand", "asset", "font", "css", "copy"):
            check(f"FAIL {kind}:" in r.stdout, f"lint reports {kind}")
        good = tmp / "good.html"
        good.write_text('<style>:root{--bg:#faf7f0;--accent:#2f4fd6}.card{border-radius:14px}</style><h1>My own page</h1><p>Mine.</p>')
        r = run("lint", good, PROBE)
        check(r.returncode == 0 and r.stdout.startswith("PASS"), "lint passes a page that only shares the rules (colours, radius)")
        notprobe = tmp / "n.json"
        notprobe.write_text('{"probe": "motion_probe/1"}')
        check(run("brief", notprobe).returncode == 2, "a motion probe is refused with a pointer to design_probe.js")

    for page in (HOME, ROOT / "guide/merchant-services/index.html"):
        r = run("lint", page, PROBE)
        check(r.returncode == 0, f"{page.relative_to(ROOT)} passes the lint against its source")
        check("prefers-reduced-motion" in page.read_text(), f"{page.relative_to(ROOT)} handles reduced motion")
    html = HOME.read_text()
    check("prefers-reduced-motion" in html, "home page handles reduced motion")
    check("Space Grotesk" in html and "IBM Plex Mono" in html and "Akmorn" not in html, "home page loads open fonts only")
    check(re.search(r"<img [^>]*src=\"https?://", html) is None, "home page images are this repo's own")
    check(html.count('class="card page') >= 6, "home page lists the latest pages")

    probe_js = (SKILL / "scripts/design_probe.js").read_text()
    check("getContext(" not in probe_js.replace("NEVER calls getContext()", "").replace("no getContext()", ""), "probe never calls getContext()")
    check("setTimeout" not in probe_js and "scrollTo" not in probe_js, "probe is synchronous and doesn't scroll")
    check((ROOT / "examples/site-study-zeromark/design-brief.md").exists(), "worked example is committed")

    text = AGENT.read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fm = dict(l.split(": ", 1) for l in m.group(1).splitlines()) if m else {}
    check(fm.get("name") == "site-cloner", "agent name is site-cloner")
    check("Use when" in fm.get("description", "") and len(fm.get("description", "")) < 1024, "agent description says when to use it")
    body = text[m.end():] if m else text
    check("## 1. Clone mode" in body and "## 2. Study mode" in body, "agent has clone and study modes")
    check("/clone-website" in body and "ai-website-cloner-template" in body, "clone mode uses the template")
    check("site-study" in body and "lint" in body, "study mode uses the skill and its lint")
    check(re.search(r"sign-in, payment", body) is not None, "agent refuses look-alike sign-in and payment pages")

    cat = json.loads((ROOT / "catalog.json").read_text())
    item = next((i for i in cat["items"] if i["n"] == 115), None)
    check(item is not None and item["repo"] == "JCodesMore/ai-website-cloner-template", "catalog item 115 is the cloner template")

    print(f"\n{'FAILED' if failures else 'OK'}: {len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
