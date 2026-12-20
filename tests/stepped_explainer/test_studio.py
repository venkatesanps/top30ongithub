"""Checks stepped-explainer's illustrated look (shapes, icons, colours, themes), the shoot.mjs screenshot
QA (including that it catches a crowded scene) and film.mjs video export.

python3 tests/stepped_explainer/test_studio.py
The browser tests run when Node, Playwright and a Chromium are present, and print SKIP otherwise.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-ui/skills/stepped-explainer"
X = SK / "scripts/explainer.py"
fails = []


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        fails.append(m)


def run(*a, cwd=None, timeout=600):
    return subprocess.run([*map(str, a)], capture_output=True, text=True, cwd=cwd, timeout=timeout)


def spec(places, links=(), steps=None):
    return {"course": "T", "chapter": {"n": 1, "title": "T"},
            "lesson": {"n": 1, "of": 1, "title": "Test lesson", "minutes": 2, "level": "Beginner",
                       "promise": "A scene used by the tests of the explainer."},
            "kinds": {"m": {"label": "message", "color": "#0f6e8c", "dark": "#5cb8d6"}},
            "places": places, "links": list(links), "tokens": [{"id": "t1", "kind": "m", "at": places[0]["id"]}],
            "counters": [{"id": "c", "label": "Messages at the end", "count": {"kind": "m", "at": places[-1]["id"]}}],
            "steps": steps or [
                {"title": "Start here", "caption": "A message waits at the first place in the scene for now."},
                {"title": "It moves", "caption": "The message moves along to the last place in the scene.",
                 "move": {"t1": places[-1]["id"]}},
                {"title": "It arrives", "caption": "The message has arrived and the counter shows it there.",
                 "notes": [{"at": places[-1]["id"], "text": "arrived safely", "tone": "good"}]}]}


def lint(s, tmp):
    p = tmp / "s.json"
    p.write_text(json.dumps(s))
    r = run(sys.executable, X, "lint", p)
    return r.returncode, r.stdout + r.stderr


def main():
    tmp = Path(tempfile.mkdtemp())
    r = run(sys.executable, X, "icons", "lock")
    check(r.returncode == 0 and "lock-open" in r.stdout and "vault" in r.stdout, "icons lists matches, shapes and colours")
    icons = json.loads((SK / "scripts/icons.json").read_text())
    check(len(icons) >= 100 and (SK / "scripts/LUCIDE-LICENSE.txt").is_file(), "icon set and its licence ship together")

    shapes = ["box", "slab", "cylinder", "server", "tower", "person", "building", "laptop", "phone", "cloud", "vault",
              "queue", "bucket", "gateway"]
    places = [{"id": f"p{i}", "label": s.title(), "at": [(i % 5) * 4, (i // 5) * 4], "size": [2, 2, 1.5], "shape": s,
               "icon": "database", "color": "teal"} for i, s in enumerate(shapes)]
    for p in places:
        if p["shape"] in ("person", "phone"):
            p["size"] = [1, 1, 1.5]
    g = spec(places, [{"id": "l1", "a": "p0", "b": "p13"}])
    g["theme"] = "paper"
    code, out = lint(g, tmp)
    check(code == 0 and "0 errors" in out, f"every shape with an icon, a named colour and the paper theme lints: {out[-300:]}")
    (tmp / "g.json").write_text(json.dumps(g))
    r = run(sys.executable, X, "build", tmp / "g.json", "-o", tmp / "g.html")
    page = (tmp / "g.html").read_text() if r.returncode == 0 else ""
    for needle, what in [('class="decal"', "icon decals"), ('class="pico"', "label icons"), ('class="screen"', "screens"),
                         ('class="door"', "a vault door"), ("#f6f0e6", "the paper theme colour")]:
        check(needle in page, f"built page has {what}")

    bad = spec([{"id": "a", "label": "A", "at": [0, 0], "icon": "no-such-icon", "color": "chartreuse"},
                {"id": "b", "label": "B", "at": [4, 0]}])
    bad["theme"] = "neon"
    code, out = lint(bad, tmp)
    check(code != 0 and "unknown icon" in out, "an unknown icon is an error")
    check("color must be" in out, "an unknown colour name is an error")
    check("theme must be" in out, "an unknown theme preset is an error")

    node = shutil.which("node")
    probe = run("node", "-e", "import('" + (SK / "scripts/shoot.mjs").as_uri() + "').then(async m=>{const pw=await m.loadPlaywright();"
                "const b=await m.launch(pw,'');await b.close();console.log('ok')})") if node else None
    if not probe or "ok" not in probe.stdout:
        print("SKIP shoot.mjs and film.mjs: no Node, Playwright or Chromium here")
    else:
        sh = run("node", SK / "scripts/shoot.mjs", SK / "examples/card-tokenization.html", "--out", tmp / "shots",
                 "--sizes", "390x844,1280x900")
        check(sh.returncode == 0 and "0 errors" in sh.stdout, f"the tokenization example shoots clean: {sh.stdout[-400:]}")
        check((tmp / "shots/contact-390x844.png").is_file() and (tmp / "shots/step-09-1280x900.png").is_file(),
              "shoot writes every step and a contact sheet")
        # two 1x1 places on the same screen row (x+y equal), so their labels sit side by side and collide
        crowd = spec([{"id": "a", "label": "Payment gateway", "at": [0, 0], "size": [1, 1, 1]},
                      {"id": "b", "label": "Merchant database", "at": [1, -1], "size": [1, 1, 1]},
                      {"id": "c", "label": "Card issuer", "at": [4, 4], "size": [1, 1, 1]}])
        (tmp / "c.json").write_text(json.dumps(crowd))
        run(sys.executable, X, "build", tmp / "c.json", "-o", tmp / "c.html")
        sh = run("node", SK / "scripts/shoot.mjs", tmp / "c.html", "--out", tmp / "cshots", "--sizes", "390x844")
        check(sh.returncode == 1 and "overlap" in sh.stdout, f"shoot catches labels that collide: {sh.stdout[-300:]}")
        if shutil.which("ffmpeg"):
            fm = run("node", SK / "scripts/film.mjs", SK / "examples/card-tokenization.html", "-o", tmp / "v.mp4",
                     "--steps", "1,3", "--per-step", "0.5")
            dims = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,codec_name",
                       "-of", "csv=p=0", tmp / "v.mp4").stdout.strip()
            check(fm.returncode == 0 and dims == "h264,1080,1920", f"film writes a 1080x1920 H.264 video: {dims} {fm.stderr[-1500:]}")
        else:
            print("SKIP film.mjs: no ffmpeg")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
