#!/usr/bin/env python3
"""risk.py - sort a branch's change into low, medium or high before anyone merges it.

    python3 risk.py                      # this branch against origin/main (or main)
    python3 risk.py --base BASE_SHA --head HEAD_SHA --json
    python3 risk.py --high 'scripts/**' --low-path 'guide/**' --label

It fails closed: an empty change, a diff it can't read, a moved or weakened test, a change
to the agent's own rules, CI, dependencies, a submodule pointer or a file mode is never "low".
Run the copy on your main branch (in CI), never the copy on the branch it is judging.
Standard library only; reads git, writes nothing.
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys

MAX_LINES = 400

# Agent instructions, CI, hooks and test setup: a change here changes what checks the agent.
CONTROL = (
    "AGENTS.md", "CLAUDE.md", "GEMINI.md", "SKILL.md", "REVIEW.md", ".cursorrules",
    "copilot-instructions.md", "CODEOWNERS", ".mcp.json", ".worktreeinclude",
    ".pre-commit-config.yaml", ".gitlab-ci.yml", "Jenkinsfile", ".gitmodules", ".gitattributes",
    "conftest.py", "pytest.ini", "tox.ini", "setup.cfg", ".coveragerc", "noxfile.py",
)
CONTROL_DIRS = (".claude/", ".cursor/", ".codex/", ".github/", ".husky/", ".factory/", "factory/")
CONTROL_GLOBS = ("jest.config.*", "vitest.config.*", "karma.conf.*", ".eslintrc*", "*.code-workspace")

# Dependencies and build: one line here can pull in someone else's code.
DEPS = (
    "requirements*.txt", "constraints*.txt", "pyproject.toml", "setup.py", "Pipfile", "Pipfile.lock",
    "poetry.lock", "uv.lock", "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "go.mod", "go.sum", "Cargo.toml", "Cargo.lock", "Gemfile", "Gemfile.lock", "pom.xml",
    "build.gradle*", "settings.gradle*", "Makefile", "Dockerfile*", "docker-compose*.y*ml",
    "*.tf", "*.tfvars", "Chart.yaml", "values*.yaml",
)

# Whole path segments, not substrings: "docs/authors.md" is not auth.
SENSITIVE = re.compile(
    r"^(auth|authn|authz|authenticat\w*|authori[sz]\w*|oauth\w*|login|logout|sso|saml|"
    r"passwords?|passwd|secrets?|credentials?|crypto\w*|encrypt\w*|decrypt\w*|"
    r"pay|payments?|billing|migrations?|migrate|deploy\w*|infra|terraform|iam|permissions?|rbac)$"
)

TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "testing"}
TEST_FILE = re.compile(
    r"(^test_.+\.py$|.+_test\.(py|go|rb)$|.+\.(test|spec)\.[cm]?[jt]sx?$|^Test.+\.java$|.+Tests?\.(java|kt|cs)$)"
)
WEAKENED = re.compile(
    r"assertTrue\(\s*True\s*\)|assert\s+True\b|assertEqual\(\s*(\w+)\s*,\s*\1\s*\)|"
    r"@(unittest\.)?skip|pytest\.mark\.(skip|xfail)|pytest\.skip\(|self\.skipTest\(|"
    r"\b(it|test|describe)\.(skip|only|todo)\(|\bx(it|describe)\(|expect\(true\)\.toBe\(true\)|"
    r"@Disabled|@Ignore|t\.Skip\("
)
LOW_EXT = (".md", ".rst", ".txt", ".css", ".scss", ".svg")
RANK = {"low": 0, "medium": 1, "high": 2}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def default_base():
    for ref in ("origin/main", "origin/master", "main", "master"):
        if subprocess.run(["git", "rev-parse", "-q", "--verify", ref + "^{commit}"],
                          capture_output=True).returncode == 0:
            return ref
    return "main"


def is_test(path):
    parts = path.split("/")
    return bool(TEST_DIRS & set(parts[:-1])) or bool(TEST_FILE.match(parts[-1]))


def matches(path, globs):
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(name, g) for g in globs)


def read_diff(base, head):
    """Return file rows: path, added, removed, binary, old_mode, new_mode, status, added_text."""
    rng = f"{base}...{head}"
    rows = {}
    raw = git("diff", "--raw", "--no-renames", "-z", "--no-abbrev", rng).split("\0")
    i = 0
    while i < len(raw) - 1:
        meta, path = raw[i], raw[i + 1]
        i += 2
        if not meta.startswith(":"):
            continue
        old_mode, new_mode, _, _, status = meta[1:].split()
        rows[path] = {"path": path, "added": 0, "removed": 0, "binary": False,
                      "old_mode": old_mode, "new_mode": new_mode, "status": status, "added_text": []}
    num = git("diff", "--numstat", "--no-renames", "-z", rng).split("\0")
    for entry in num:
        if not entry.strip():
            continue
        added, removed, path = entry.split("\t", 2)
        row = rows.setdefault(path, {"path": path, "added": 0, "removed": 0, "binary": False,
                                     "old_mode": "", "new_mode": "", "status": "M", "added_text": []})
        if added == "-" or removed == "-":
            row["binary"] = True
        else:
            row["added"], row["removed"] = int(added), int(removed)
    tests = [p for p in rows if is_test(p) and not rows[p]["binary"]]
    if tests:
        patch = git("diff", "-U0", "--no-renames", "--no-color", rng, "--", *tests)
        current = None
        for line in patch.splitlines():
            if line.startswith("+++ "):
                current = line[6:] if line.startswith("+++ b/") else None
            elif line.startswith("+") and current in rows:
                rows[current]["added_text"].append(line[1:])
    return list(rows.values())


def judge(rows, extra_high=(), low_paths=(), max_lines=MAX_LINES):
    """Return (level, reasons). Each reason is (level, text)."""
    if not rows:
        return "high", [("high", "empty change: nothing to check (did the agent commit its work?)")]
    reasons = []
    total = sum(r["added"] + r["removed"] for r in rows)
    if total > max_lines:
        reasons.append(("high", f"too big to check well: {total} lines changed (limit {max_lines})"))
    for r in rows:
        p, name = r["path"], r["path"].rsplit("/", 1)[-1]
        segs = [s.lower() for s in re.split(r"[/._\-]+", p) if s]
        hit = None
        if "160000" in (r["old_mode"], r["new_mode"]):
            hit = "submodule pointer moved: pulls in code this diff doesn't show"
        elif "120000" in (r["old_mode"], r["new_mode"]):
            hit = "symlink added or changed"
        elif (r["status"] == "M" and r["old_mode"] and r["new_mode"]
              and r["old_mode"] != r["new_mode"]):
            hit = f"file mode changed {r['old_mode']} -> {r['new_mode']}"
        elif name in CONTROL or p.startswith(CONTROL_DIRS) or matches(p, CONTROL_GLOBS):
            hit = "agent rules, CI or test setup: changes what checks the agent"
        elif matches(p, extra_high):
            hit = "marked high for this repo"
        elif matches(p, DEPS):
            hit = "dependency or build file: one line can pull in outside code"
        elif any(SENSITIVE.match(s) for s in segs):
            hit = "sensitive area (" + next(s for s in segs if SENSITIVE.match(s)) + ")"
        if hit:
            reasons.append(("high", f"{p}: {hit}"))
            continue
        if is_test(p):
            if r["removed"] or r["status"] == "D":
                reasons.append(("high", f"{p}: test lines removed (a moved, renamed or deleted test counts)"))
                continue
            weak = next((t.strip() for t in r["added_text"] if WEAKENED.search(t)), None)
            if weak:
                reasons.append(("high", f"{p}: test weakened: {weak[:60]}"))
                continue
        if r["binary"]:
            reasons.append(("medium", f"{p}: binary file, check it by eye"))
        elif p.lower().endswith(LOW_EXT) and (not low_paths or matches(p, low_paths)):
            reasons.append(("low", f"{p}: words or looks only"))
        else:
            reasons.append(("medium", f"{p}: normal code"))
    level = max((lv for lv, _ in reasons), key=RANK.get)
    return level, sorted(reasons, key=lambda x: -RANK[x[0]])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sort a change into low, medium or high risk.")
    ap.add_argument("--base", help="base ref or SHA (default: origin/main, else main)")
    ap.add_argument("--head", default="HEAD", help="head ref or SHA (default: HEAD)")
    ap.add_argument("--high", action="append", default=[], metavar="GLOB",
                    help="extra paths that are always high for this repo (repeatable)")
    ap.add_argument("--low-path", action="append", default=[], metavar="GLOB",
                    help="only these paths can be low (repeatable); default: any doc or style file")
    ap.add_argument("--max-lines", type=int, default=MAX_LINES)
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--label", action="store_true", help="print only low, medium or high")
    a = ap.parse_args(argv)
    base = a.base or default_base()
    try:
        rows = read_diff(base, a.head)
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError) as e:
        msg = getattr(e, "stderr", "") or str(e)
        print(f"high: could not read the diff {base}...{a.head}: {msg.strip()[:200]}")
        return 2
    level, reasons = judge(rows, a.high, a.low_path, a.max_lines)
    lines = sum(r["added"] + r["removed"] for r in rows)
    if a.json:
        print(json.dumps({"level": level, "files": len(rows), "lines": lines, "base": base,
                          "head": a.head, "reasons": [t for _, t in reasons]}, indent=2))
    elif a.label:
        print(level)
    else:
        print(f"{level}: {reasons[0][1]}")
        for lv, text in reasons[1:]:
            print(f"  [{lv}] {text}")
        print(f"({len(rows)} file(s), {lines} line(s), {base}...{a.head})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
