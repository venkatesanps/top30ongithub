"""Tests for the visual-course skill (plugins/top30-ui): the example course lints clean, the build
writes the shell, every lesson and the reference sheets, lessons are stitched (numbering, next links,
embed mode), the shell has its navigation and search with no external loads, lint catches broken
courses, and the committed example site is current.

python3 tests/visual_course/test_course.py   (no dependencies, no network)
"""
import filecmp
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SK = ROOT / "plugins/top30-ui/skills/visual-course"
V = SK / "scripts/course.py"
EX = SK / "examples/data-in-motion"


def run(*args):
    return subprocess.run([sys.executable, str(V), *map(str, args)], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=120)


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    r = run("lint", EX / "course.json", "--strict")
    check(r.returncode == 0, "the example course lints clean " + r.stdout[-300:])
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "site"
        r = run("build", EX / "course.json", "-o", out)
        check(r.returncode == 0, "build succeeds " + r.stderr[-300:])
        shell = (out / "index.html").read_text()
        lessons = sorted(p.name for p in (out / "lessons").glob("*.html"))
        check(lessons == ["replay-duplicates.html", "row-trip.html"], f"every lesson is built {lessons}")
        check(len(list((out / "reference").glob("*.svg"))) == 3, "reference sheets are copied")
        check(not re.search(r'(src|href)="https?://', shell), "the shell loads nothing external")
        for needle in ('id="tree"', 'id="q"', 'id="t-ref"', "explainer-step", "explainer-next", "localStorage", "#/reference"):
            check(needle in shell, f"shell carries {needle}")
        data = json.loads(re.search(r"const C=(\{.*?\}), \$=", shell).group(1))
        check([l["id"] for l in data["lessons"]] == ["row-trip", "replay-duplicates"], "lessons in course order")
        check(any(x["where"].startswith("Step") for x in data["index"]) and any(x["where"] == "Cheat sheet" for x in data["index"]),
              "search indexes steps and sheets")
        first = (out / "lessons/row-trip.html").read_text()
        check("replay-duplicates.html?embed" in first, "lesson 1 links on to lesson 2 in embed mode")
        check("Lesson 1 of 2" in first or '"of": 2' in first or '"of":2' in first, "lessons are numbered within the course")
        # committed site is current
        cmp = filecmp.dircmp(out, EX / "site")
        same = not cmp.diff_files and not cmp.left_only and not cmp.right_only and all(
            not filecmp.dircmp(out / d, EX / "site" / d).diff_files for d in ("lessons", "reference"))
        check(same, "the committed example site is current (rebuild with course.py build)")
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td)
        shutil.copytree(EX / "lessons", bad / "lessons")
        (bad / "course.json").write_text(json.dumps({
            "title": "", "chapters": [{"title": "A", "icon": "nope", "lessons": ["lessons/row-trip.json", "lessons/missing.json", "lessons/row-trip.json"]},
                                      {"title": "", "lessons": []}], "reference": {"dir": "none"}}))
        r = run("lint", bad / "course.json")
        check(r.returncode == 1, "a broken course fails lint")
        for needle in ("no title", "not found", "used twice", "has no lessons", "unknown icon", "no poster files"):
            check(needle in r.stdout, f"lint catches: {needle}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
