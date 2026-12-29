#!/usr/bin/env python3
"""ui_stack.py - check a React project's UI libraries against what's current, before an agent
writes code for them from memory.

    python3 ui_stack.py check app/                # package.json + source: renamed, retired, outdated, overlapping
    python3 ui_stack.py check app/ --live         # also ask npm for today's versions (contacts registry.npmjs.org)
    python3 ui_stack.py prompt app/               # the block to paste into an agent's prompt instead of a link list
    python3 ui_stack.py card "tanstack table"     # one library: package, version, when to use, traps, a11y
    python3 ui_stack.py list

Reads files only (plus `npm view` with --live). Standard library only. Lines containing
`ui-stack-ok` are skipped.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references" / "libraries.json"
RANK = {"info": 0, "check": 1, "wrong": 2}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "coverage", ".turbo", ".vercel", "vendor"}
CODE = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
CSS = {".css", ".scss", ".sass", ".less"}


def load():
    return json.loads(REF.read_text(encoding="utf-8"))


def ver(text):
    """'^9.3.1' -> (9, 3); 'latest' or a URL -> None."""
    m = re.search(r"(\d+)(?:\.(\d+))?", text or "")
    if not m or re.match(r"\s*(?:file:|link:|git|https?:|workspace:|npm:)", text or ""):
        return None
    return int(m.group(1)), int(m.group(2) or 0)


def loose(spec):
    s = (spec or "").strip()
    return s in ("*", "", "latest", "x", "next") or (s.startswith(">") and "<" not in s)


def behind(a, b):
    """Is version a behind b in a way that can break? Majors, or minors before 1.0."""
    if a is None or b is None:
        return False
    if b[0] == 0:
        return a[0] == 0 and a[1] < b[1]
    return a[0] < b[0]


def find_lib(data, query):
    q = query.strip().lower()
    for lib in data["libraries"]:
        names = {lib["id"], lib["name"].lower(), lib["package"], *lib.get("old_names", {})}
        if q in names or q.replace(" ", "-") in names:
            return lib
    return None


def read_project(root):
    pj = root / "package.json"
    if not pj.is_file():
        raise FileNotFoundError(f"no package.json in {root}")
    data = json.loads(pj.read_text(encoding="utf-8-sig"))
    deps = {}
    for key in ("dependencies", "devDependencies"):
        deps.update(data.get(key) or {})
    installed = {}
    for name in deps:
        p = root / "node_modules" / name / "package.json"
        if p.is_file():
            try:
                installed[name] = json.loads(p.read_text(encoding="utf-8")).get("version")
            except (OSError, ValueError):
                pass
    return deps, installed


def lib_version(lib, deps, installed):
    """The version in use for a library under its current or an old name, and that name."""
    for name in [lib["package"], *lib.get("old_names", {})]:
        if name in deps:
            v = ver(installed.get(name) or "") or ver(deps[name])
            return name, v
    return None, None


def source_files(root):
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            ext = os.path.splitext(f)[1]
            if ext in CODE or ext in CSS:
                yield Path(dirpath) / f, ("code" if ext in CODE else "css")


def check(root, data, live=False):
    out = []

    def add(sev, fid, msg, fix="", where=""):
        out.append({"severity": sev, "id": fid, "where": where, "message": msg, "fix": fix})

    deps, installed = read_project(root)
    for name, info in data["retired"].items():
        if name in deps:
            add(info["severity"], "retired", f"{name}: {info['message']}", info["fix"], "package.json")
    for lib in data["libraries"]:
        name, v = lib_version(lib, deps, installed)
        if not name:
            continue
        current = ver(lib["checked_version"])
        if name == lib["package"] and behind(v, current):
            shown = installed.get(name) or deps[name]
            add("check", "behind", f"{name} {shown} is behind {lib['checked_version']} (checked {data['checked']})",
                f"read the upgrade notes before an agent writes code for it: ui_stack.py card {lib['id']}", "package.json")
        if loose(deps[name]):
            add("check", "loose-range", f"{name} is '{deps[name]}': any release can land", "pin a range such as ^"
                + lib["checked_version"], "package.json")
        if lib.get("pre1") and name == lib["package"]:
            add("info", "pre-1.0", f"{name} is before 1.0: minor versions can break", "upgrade on purpose", "package.json")
        pkg_dir = root / "node_modules" / name
        docs = [str(p.relative_to(root)) for p in (pkg_dir / "skills", pkg_dir / "AGENTS.md", pkg_dir / "llms.txt") if p.exists()]
        if docs:
            add("info", "agent-docs", f"{name} ships docs for agents: {', '.join(docs)}", "have the agent read them first")
    for group in data["overlaps"]:
        present = [p for p in group["packages"] if p in deps]
        if len(present) > 1:
            add("check", "overlap", f"two libraries for {group['job']}: {', '.join(present)}", "keep one", "package.json")
    if "@base-ui/react" in deps and "@floating-ui/react" in deps:
        add("info", "overlap", "Base UI positions its own popups", "keep @floating-ui/react only for custom floating elements", "package.json")

    rules = []
    for lib in data["libraries"]:
        name, v = lib_version(lib, deps, installed)
        for r in lib.get("stale", []):
            if r.get("only_if_dep") and r["only_if_dep"] not in deps:
                continue
            since = ver(r["since"])
            always = r["id"] == "base-ui-old-import"
            if not always and (v is None or v < since):
                continue
            rules.append((r, re.compile(r["pattern"])))
    for path, kind in source_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        for r, rx in rules:
            if r["files"] != kind:
                continue
            for m in rx.finditer(text):
                n = text.count("\n", 0, m.start()) + 1
                if "ui-stack-ok" in lines[n - 1]:
                    continue
                add(r["severity"], r["id"], r["message"], r["fix"], f"{path.relative_to(root)}:{n}")
    if live:
        for lib in data["libraries"]:
            name, _ = lib_version(lib, deps, installed)
            if name != lib["package"]:
                continue
            try:
                latest = subprocess.run(["npm", "view", name, "version"], capture_output=True, text=True,
                                        timeout=30).stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                latest = ""
            if latest and behind(ver(lib["checked_version"]), ver(latest)):
                add("check", "card-outdated", f"npm has {name} {latest}, newer than the card's {lib['checked_version']}",
                    "read the release notes; the card may be out of date")
    return sorted(out, key=lambda f: (-RANK[f["severity"]], f["where"], f["id"]))


def card(lib, checked):
    lines = [f"{lib['name']}: {lib['job']}",
             f"  install: {lib['package']} (checked {lib['checked_version']} on {checked})"]
    for old, why in lib.get("old_names", {}).items():
        lines.append(f"  not: {old} ({why})")
    lines += [f"  use when: {lib['use_when']}", f"  skip when: {lib['skip_when']}"]
    if lib.get("shadcn"):
        lines.append(f"  shadcn/ui: {lib['shadcn']}")
    lines += [f"  watch: {w}" for w in lib["watch"]]
    lines += [f"  a11y: {a}" for a in lib["a11y"]]
    lines.append(f"  docs: {lib['docs']}")
    return "\n".join(lines)


def prompt(data, libs, installed):
    out = [f"UI libraries in this project (checked {data['checked']}). Use these exact packages and the current",
           "API, not one remembered from older versions. If an import below doesn't match the installed types,",
           "read the package's own docs in node_modules before writing more code.", ""]
    for lib, name, version in libs:
        out.append(f"- {lib['name']} ({lib['job']}): {lib['package']}"
                   + (f", installed {version}" if version else f", current {lib['checked_version']}"))
        if name and name != lib["package"]:
            out.append(f"  - This project still uses {name}: {lib['old_names'][name]}.")
        out += [f"  - {w}" for w in lib["watch"]]
        out += [f"  - Accessibility: {a}" for a in lib["a11y"]]
    out += ["", "After any change, run the project's type check and tests, and say which library versions you coded against."]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a project's React UI libraries against current versions.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check package.json and source files")
    c.add_argument("dir", nargs="?", default=".")
    c.add_argument("--json", action="store_true")
    c.add_argument("--fail-on", choices=["wrong", "check", "never"], default="wrong")
    c.add_argument("--live", action="store_true", help="also ask npm for current versions (contacts registry.npmjs.org)")
    p = sub.add_parser("prompt", help="print the library notes to paste into an agent's prompt")
    p.add_argument("dir", nargs="?", help="project folder; omit for all thirteen libraries")
    k = sub.add_parser("card", help="show one library")
    k.add_argument("name", nargs="+")
    sub.add_parser("list", help="list the libraries")
    a = ap.parse_args(argv)
    data = load()

    if a.cmd == "list":
        for lib in data["libraries"]:
            print(f"{lib['id']:15} {lib['package']:24} {lib['checked_version']:9} {lib['job']}")
        return 0
    if a.cmd == "card":
        lib = find_lib(data, " ".join(a.name))
        if not lib:
            print(f"no card for {' '.join(a.name)}; try: ui_stack.py list")
            return 1
        print(card(lib, data["checked"]))
        return 0
    if a.cmd == "prompt":
        libs = []
        if a.dir:
            try:
                deps, installed = read_project(Path(a.dir))
            except (OSError, ValueError) as e:
                print(f"can't read the project: {e}", file=sys.stderr)
                return 2
            for lib in data["libraries"]:
                name, _ = lib_version(lib, deps, installed)
                if name:
                    libs.append((lib, name, installed.get(name)))
        else:
            libs = [(lib, None, None) for lib in data["libraries"]]
        if not libs:
            print("none of the thirteen libraries is in this project's package.json")
            return 0
        print(prompt(data, libs, {}))
        return 0

    root = Path(a.dir)
    if a.live:
        print("asking the npm registry (registry.npmjs.org) for current versions", file=sys.stderr)
    try:
        found = check(root, data, a.live)
    except (OSError, ValueError) as e:
        print(f"can't check: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(found, indent=2))
    elif not found:
        print("no problems found with the checked UI libraries")
    else:
        for f in found:
            where = f" {f['where']}:" if f["where"] else ""
            print(f"[{f['severity']}] {f['id']}:{where} {f['message']}")
            if f["fix"]:
                print(f"    fix: {f['fix']}")
        counts = {s: sum(f["severity"] == s for f in found) for s in ("wrong", "check", "info")}
        print(f"{len(found)} finding(s): {counts['wrong']} wrong, {counts['check']} to check, {counts['info']} info")
    worst = max((RANK[f["severity"]] for f in found), default=-1)
    return 1 if worst >= {"wrong": 2, "check": 1, "never": 99}[a.fail_on] else 0


if __name__ == "__main__":
    sys.exit(main())
