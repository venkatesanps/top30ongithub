#!/usr/bin/env python3
"""desk guard: a PreToolUse hook for a paper-trading desk folder (installed by desk.py init).

Acts only in a folder with .desk/DESK, so it never touches your other projects.

Always blocked:  edits to .desk/, .claude/settings*.json, .claude/hooks/, risk/limits.json and to
                 reports/winners.csv and trials.csv (only backtest.py writes those);
                 reading .env or key files; running desk.py lock/unlock; deleting STOP.flag;
                 order-placing calls (this desk has none).
Once locked:     edits to risk/, engine/ and backtest/ too (you lock with desk.py lock in your own terminal).

This is a speed bump, not a wall: a hook reads command text, and a determined script can get
around text matching. The sandbox adds OS limits on Bash (Anthropic doesn't call it a security
boundary either), the engine checks a manifest before it starts, and the real wall is keeping live
keys off this machine.
"""
import json
import os
import re
import sys
from pathlib import Path

ALWAYS = [".desk/", ".claude/settings.json", ".claude/settings.local.json", ".claude/hooks/", "risk/limits.json",
          "reports/winners.csv", "reports/trials.csv"]
LOCKED = ["risk/", "engine/", "backtest/"]
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob"}
SECRET_PATH = re.compile(r"(^|/)(\.env(\.(?!example\b)[\w-]+)?|[^/]*\.(pem|key|p12)|secrets?/.*|[^/]*credentials[^/]*)$")
SECRET_CMD = re.compile(r"(^|[\s'\"=/<])\.env(?!\.example)\b|\b[\w-]+\.(pem|key|p12)\b|\bsecrets?/")
ORDER_CALL = re.compile(r"\b(create_order|create_market_order|create_limit_order|submit_order|place_order)\b|/v2/orders\b")
LOCK_CMD = re.compile(r"desk\.py\b[^|;&]*\b(lock|unlock)\b")
STOP_DELETE = re.compile(r"\b(rm|mv|unlink|remove)\b[^|;&]*STOP\.flag|STOP\.flag['\"]?\s*\)?\.unlink")
NOTE = ("\n(The desk guard is a speed bump, like the sandbox; keeping live keys off this machine is the wall. If you "
        "need this change, make it yourself.)")


def block(msg):
    print(msg + NOTE, file=sys.stderr)
    sys.exit(2)


def rel(path, proj):
    if not path:
        return None
    p = Path(path)
    p = (p if p.is_absolute() else proj / p).resolve()
    try:
        return p.relative_to(proj).as_posix()
    except ValueError:
        return None


def hits(r, prefixes):
    return next((x for x in prefixes if r == x.rstrip("/") or r.startswith(x)), None)


def write_patterns(prefix):
    path = r"(?:\./|/[^\s'\"]*/)?" + re.escape(prefix)
    return [r">>?\s*['\"]?" + path, r"\btee\b[^|;&]*" + path, r"\b(?:sed|perl)\s+-[a-zA-Z]*i[^|;&]*" + path,
            r"\b(?:mv|cp|rm|rmdir|ln|truncate|chmod|chown|dd|install|rsync|unlink)\b[^|;&]*" + path,
            r"\bgit\s+(?:checkout|restore|reset|rm|mv|apply)\b[^|;&]*" + path,
            r"(?:open|write_text|write_bytes|unlink|remove|rename|replace)\([^)]*" + path]


def main():
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    proj = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
    if not (proj / ".desk" / "DESK").exists():
        return 0
    locked = (proj / ".desk" / "LOCKED").exists()
    protected = ALWAYS + (LOCKED if locked else [])
    tool, ti = data.get("tool_name", ""), data.get("tool_input") or {}

    if tool in EDIT_TOOLS:
        r = rel(ti.get("file_path") or ti.get("notebook_path"), proj)
        if r:
            h = hits(r, protected)
            if h:
                why = "the desk is locked" if h in LOCKED else "only you change it"
                block(f"desk guard: {r} is protected ({why}).")
            if SECRET_PATH.search(r):
                block(f"desk guard: {r} looks like a secrets file.")
    elif tool in READ_TOOLS:
        r = rel(ti.get("file_path") or ti.get("path"), proj)
        if r and SECRET_PATH.search(r):
            block(f"desk guard: {r} looks like a secrets file; the desk never reads keys.")
        if tool == "Grep" and SECRET_CMD.search(str(ti.get("glob") or "")):
            block("desk guard: searching secrets files is blocked.")
    elif tool == "Bash":
        cmd = str(ti.get("command") or "")
        if SECRET_CMD.search(cmd):
            block("desk guard: this command touches .env or key files; the desk never reads keys.")
        if LOCK_CMD.search(cmd):
            block("desk guard: desk.py lock and unlock are yours to run, in your own terminal.")
        if STOP_DELETE.search(cmd):
            block("desk guard: only you delete STOP.flag.")
        if ORDER_CALL.search(cmd):
            block("desk guard: this desk places no orders, on paper accounts or real ones.")
        for prefix in protected:
            if any(re.search(p, cmd) for p in write_patterns(prefix)):
                why = "the desk is locked" if prefix in LOCKED else "only you change it"
                block(f"desk guard: this command would change {prefix} ({why}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
