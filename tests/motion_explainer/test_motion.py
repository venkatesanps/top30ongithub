"""Checks motion-explainer: the spec linter, layout and timing, the built page, the SRT script, and
film.mjs (layout check that passes the example and catches cut-off text, stills, and a real MP4).

python3 tests/motion_explainer/test_motion.py
The browser tests run when Node, Playwright and a Chromium are present, and print SKIP otherwise.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-motion/skills/motion-explainer"
M = SK / "scripts/motion.py"
FILM = SK / "scripts/film.mjs"
EX = SK / "examples/retry-safe-loads.json"
fails = []


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        fails.append(m)


def run(*a, timeout=900):
    return subprocess.run([*map(str, a)], capture_output=True, text=True, timeout=timeout)


def lint(spec, tmp, name="s.json"):
    p = tmp / name
    p.write_text(json.dumps(spec))
    r = run(sys.executable, M, "lint", p)
    return r.returncode, r.stdout + r.stderr


def base(**top):
    return {"title": "T", "format": "16:9", "theme": "ink", "scenes": [
        {"say": "One short line.", "items": [{"id": "a", "type": "title", "text": "Hello"}]}], **top}


def main():
    tmp = Path(tempfile.mkdtemp())

    # the shipped example and the starter are clean
    r = run(sys.executable, M, "lint", EX)
    check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, "the example lints clean")
    for fmt, theme in (("16:9", "ink"), ("9:16", "paper"), ("1:1", "ink")):
        out = tmp / f"new-{fmt.replace(':', 'x')}.json"
        r = run(sys.executable, M, "new", "-o", out, "--format", fmt, "--theme", theme)
        r2 = run(sys.executable, M, "lint", out)
        check(r.returncode == 0 and r2.returncode == 0, f"starter spec is clean in {fmt} {theme}")
    check(run(sys.executable, M, "new", "-o", tmp / "new-16x9.json").returncode != 0, "new won't overwrite a file")

    # lint errors
    cases = [
        ("outside the frame", {"scenes": [{"say": "x", "items": [{"type": "window", "at": [1900, 540]}]}]}, "outside"),
        ("unknown type", {"scenes": [{"say": "x", "items": [{"type": "spinner"}]}]}, "type must be"),
        ("unknown icon", {"scenes": [{"say": "x", "items": [{"type": "icon", "icon": "no-such-icon"}]}]}, "unknown icon"),
        ("unknown tone", {"scenes": [{"say": "x", "items": [{"type": "badge", "text": "ok", "tone": "gold"}]}]}, "tone must be"),
        ("action before enter", {"scenes": [{"say": "x", "items": [
            {"type": "window", "enter": 2, "then": [{"do": "check", "at": 1}]}]}]}, "before the item enters"),
        ("action after the scene", {"scenes": [{"say": "x", "duration": 4, "items": [
            {"type": "window", "then": [{"do": "check", "at": 9}]}]}]}, "after the scene ends"),
        ("unknown action", {"scenes": [{"say": "x", "items": [{"type": "window", "then": [{"do": "spin", "at": 2}]}]}]},
         "action must be"),
        ("arrow to nothing", {"scenes": [{"say": "x", "items": [{"id": "a", "type": "card"},
                                                                 {"type": "arrow", "from": "a", "to": "zz"}]}]}, "isn't an item"),
        ("narration longer than the scene", {"scenes": [{"say": " ".join(["word"] * 40), "duration": 3,
                                                          "items": [{"type": "card"}]}]}, "narration needs"),
        ("bad format", {"format": "4:3"}, "format must be"),
        ("duplicate ids", {"scenes": [{"say": "x", "items": [{"id": "a", "type": "card", "at": [400, 540]},
                                                             {"id": "a", "type": "card", "at": [1400, 540]}]}]}, "duplicate"),
    ]
    for label, over, want in cases:
        code, out = lint(base(**over), tmp)
        check(code != 0 and want in out, f"lint catches {label}")
    overlap = base(scenes=[{"say": "Two windows on top of each other.", "items": [
        {"type": "window", "title": "a", "at": [900, 540]}, {"type": "window", "title": "b", "at": [1000, 560]}]}])
    code, out = lint(overlap, tmp, "overlap.json")
    check(code == 0 and "overlap (80%)" in out, "lint warns on overlap (a later move may clear it) without failing")
    code, out = lint(base(scenes=[{"say": "x", "items": [{"type": "window", "body": {"type": "code", "lines": ["x"] * 16}}]}]), tmp)
    check(code == 0 and "14 code lines" in out, "lint warns on too many code lines without failing")

    # vertical frames: auto layout keeps a default title inside 1080 px
    code, out = lint(base(format="9:16"), tmp)
    check(code == 0, "a default title fits a 9:16 frame")

    # build: one self-contained page with the seek API, layout and timing resolved
    page = tmp / "retry.html"
    r = run(sys.executable, M, "build", EX, "-o", page)
    check(r.returncode == 0 and page.is_file(), "build writes the page")
    h = page.read_text()
    check("window.__seek" in h and "window.__duration" in h and "<script src=" not in h and "http" not in h.split("<script>")[1][:200],
          "the page is self-contained and exposes __seek and __duration")
    shipped = (SK / "examples/retry-safe-loads.html").read_text()
    check(shipped == h, "examples/retry-safe-loads.html is the current build of its spec")
    m = re.search(r"(\d+) scenes, ([\d.]+) s", r.stdout)
    check(m and m.group(1) == "7" and 45 < float(m.group(2)) < 65, "the example is 7 scenes of about a minute")

    # row layout centres the group and connect draws arrows
    sys.path.insert(0, str(SK / "scripts"))
    import motion  # noqa: E402
    rs = motion.resolve({"format": "16:9", "scenes": [{"say": "a b c", "layout": "row", "connect": True, "gap": 100, "items": [
        {"id": "a", "type": "card"}, {"id": "b", "type": "agent"}, {"id": "c", "type": "window"}]}]})
    items = rs["scenes"][0]["items"]
    boxes = [i for i in items if i["type"] != "arrow"]
    left = boxes[0]["at"][0] - boxes[0]["size"][0] / 2
    right = boxes[-1]["at"][0] + boxes[-1]["size"][0] / 2
    check(abs((left + right) / 2 - 960) < 1, "row layout centres the group in the frame")
    check(sum(i["type"] == "arrow" for i in items) == 2, "connect adds an arrow between each pair")
    check(boxes[0]["enter"] < boxes[1]["enter"] < boxes[2]["enter"], "items enter one after another by default")

    # highlighter must not re-scan its own markup
    code = 'return f\'Hi {name}\'  # say hi'
    rs = motion.build({"scenes": [{"say": "x", "items": [{"type": "window", "body": {"type": "code", "lines": [code]}}]}]})
    check("function hl(line)" in rs[0] and "re.exec(line)" in rs[0], "code highlighting is one pass")

    # narration script
    srt = tmp / "retry.srt"
    r = run(sys.executable, M, "script", EX, "-o", srt)
    s = srt.read_text() if srt.is_file() else ""
    blocks = [b for b in s.strip().split("\n\n") if b]
    check(r.returncode == 0 and len(blocks) == 7 and re.match(r"1\n00:00:00,\d{3} --> 00:00:0\d,\d{3}\n", s),
          "script writes one timed SRT block per scene")

    # icons
    r = run(sys.executable, M, "icons", "git")
    check(r.returncode == 0 and "git-branch" in r.stdout, "icons searches names")
    icons = json.loads((SK / "scripts/icons.json").read_text())
    check(len(icons) >= 120 and (SK / "scripts/LUCIDE-LICENSE.txt").is_file(), "icon set and its licence ship together")

    # browser: check, stills, film
    if not shutil.which("node"):
        print("SKIP film.mjs: no Node here")
    else:
        r = run("node", FILM, page, "--check", "--out", tmp / "chk")
        if r.returncode == 2 and ("Playwright" in r.stderr or "Chromium" in r.stderr):
            print("SKIP film.mjs: no Playwright or Chromium here")
        else:
            check(r.returncode == 0 and "0 errors" in r.stdout and (tmp / "chk/contact.png").is_file(),
                  "--check passes the example and writes a contact sheet")
            cramped = base(scenes=[{"say": "A window too small for its code.", "items": [
                {"type": "window", "title": "load.sql", "size": [300, 160], "body": {"type": "code", "lines": [
                    "SELECT order_id, amount, customer_id, created_at, status FROM staged_orders"] * 6}}]}])
            (tmp / "cramped.json").write_text(json.dumps(cramped))
            run(sys.executable, M, "build", tmp / "cramped.json", "-o", tmp / "cramped.html")
            r = run("node", FILM, tmp / "cramped.html", "--check", "--out", tmp / "cchk")
            check(r.returncode == 1 and "cut off" in (r.stdout + r.stderr), "--check catches text cut off in a window")
            run(sys.executable, M, "build", tmp / "overlap.json", "-o", tmp / "overlap.html")
            r = run("node", FILM, tmp / "overlap.html", "--check", "--out", tmp / "ochk")
            check(r.returncode == 1 and "overlap" in (r.stdout + r.stderr), "--check fails items still overlapping when the scene settles")
            r = run("node", FILM, page, "--stills", "9.5,27", "--out", tmp / "st")
            check(r.returncode == 0 and (tmp / "st/still-01.png").is_file() and (tmp / "st/still-02.png").is_file(),
                  "--stills writes one PNG per time")
            if not shutil.which("ffmpeg"):
                print("SKIP filming: no ffmpeg")
            else:
                mp4 = tmp / "part.mp4"
                r = run("node", FILM, page, "-o", mp4, "--from", "8", "--to", "9.5")
                pr = run("ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,nb_frames",
                         "-of", "csv=p=0", mp4) if mp4.is_file() else None
                info = pr.stdout.strip() if pr else ""
                check(r.returncode == 0 and info.startswith("h264,1920,1080"), f"film writes a 1920x1080 H.264 MP4 ({info})")
                frames = int(info.split(",")[3]) if info.count(",") >= 3 and info.split(",")[3].isdigit() else 0
                check(44 <= frames <= 46, f"1.5 s at 30 fps is 45 frames ({frames})")

    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
