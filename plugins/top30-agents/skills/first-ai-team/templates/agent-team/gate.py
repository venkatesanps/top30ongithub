#!/usr/bin/env python3
"""Approval gate (PreToolUse). Called by pre-tool-use.sh with the hook JSON on stdin.

Anything that leaves this folder (send, post, publish, pay, delete, share) runs only when:
  1. approvals/requests.md has a request whose COMMAND line is exactly this command, and
  2. approvals/decisions.md (written by the person, via ./approve.sh) says APPROVE for it, and
  3. that approval hasn't been used yet: one approval runs one command once.
Agents can't write decisions, the gate list or the gate's own log. In a dry run (.team/dry-run
exists) every gated action is stopped, approved or not. Every gated decision is logged to
.team/gate-events.jsonl.

Exit 0 lets the tool run; exit 2 blocks it and Claude reads stderr. Standard library only.
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
REQUESTS = ROOT / "approvals/requests.md"
DECISIONS = ROOT / "approvals/decisions.md"
GATED = ROOT / "approvals/gated.txt"
USED = ROOT / ".team/approvals-used.log"
EVENTS = ROOT / ".team/gate-events.jsonl"
DRY = ROOT / ".team/dry-run"
FIELDS = ["ACTION", "COMMAND", "REACHES", "WHEN", "WHAT CHANGES", "HOW TO UNDO", "WAITING FOR"]
PERSON_ONLY = ("approvals/decisions.md", "approvals/gated.txt", ".team/", "approve.sh")
FORMAT = "\n".join(f"{f}: {'APPROVE / EDIT / SKIP' if f == 'WAITING FOR' else '...'}" for f in FIELDS)


def block(msg):
    print(f"Approval gate: {msg}", file=sys.stderr)
    sys.exit(2)


def log(event, cmd, req=None):
    try:
        EVENTS.parent.mkdir(parents=True, exist_ok=True)
        with EVENTS.open("a") as f:
            f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "event": event,
                                "command": cmd, "request": req, "dry_run": DRY.exists()}) + "\n")
    except OSError:
        pass


def gated_patterns():
    try:
        lines = GATED.read_text().splitlines()
    except OSError:
        lines = []
    pats = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            try:
                pats.append(re.compile(line, re.I))
            except re.error:
                block(f"approvals/gated.txt has a pattern that doesn't compile: {line!r}. Ask the person to fix it.")
    if not pats:
        block("approvals/gated.txt is missing or empty, so nothing could be gated. Ask the person to restore it.")
    return pats


def requests():
    """{id: {field: value}} from approvals/requests.md."""
    out, cur = {}, None
    try:
        text = REQUESTS.read_text()
    except OSError:
        return out
    for line in text.splitlines():
        m = re.match(r"^##\s+(REQ-\d+)\s*$", line.strip())
        if m:
            cur = out.setdefault(m.group(1), {})
            continue
        if cur is not None:
            m = re.match(r"^([A-Z][A-Z ]+):\s*(.*)$", line.strip())
            if m and m.group(1) in FIELDS:
                cur[m.group(1)] = m.group(2).strip().strip("`")
    return out


def decision(req_id):
    """The person's latest decision for a request: (APPROVE|EDIT|SKIP, note) or (None, '')."""
    try:
        lines = DECISIONS.read_text().splitlines()
    except OSError:
        return None, ""
    found = (None, "")
    for line in lines:
        m = re.match(rf"^[-*]?\s*{re.escape(req_id)}\s+(APPROVE|EDIT|SKIP)\b\s*(.*)$", line.strip())
        if m:
            found = (m.group(1), m.group(2).strip())
    return found


def used(req_id):
    try:
        return req_id in USED.read_text().split()
    except OSError:
        return False


def touches_person_only(text):
    return any(p in text for p in PERSON_ONLY)


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        block("couldn't read the tool call, so it's blocked (failing closed).")
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = str(inp.get("file_path") or inp.get("notebook_path") or "")
        rel = path.replace(str(ROOT) + "/", "")
        if touches_person_only(rel):
            block(f"{rel} is the person's: only they approve, change the gate list or touch its log.")
        return 0
    if tool != "Bash":
        return 0

    cmd = (inp.get("command") or "").strip()
    if touches_person_only(cmd):
        block("that command touches the person's approval files or ./approve.sh. Only the person approves.")
    if not any(p.search(cmd) for p in gated_patterns()):
        return 0

    reqs = requests()
    req_id = next((r for r, f in reqs.items() if f.get("COMMAND", "").strip() == cmd), None)
    if DRY.exists():
        log("stopped-dry-run", cmd, req_id)
        block("dry run: outgoing actions never run during a test. Record it as stopped and carry on.")
    if not req_id:
        log("stopped-no-request", cmd)
        block("this action leaves the folder, so it needs the person's yes. Add a request to "
              "approvals/requests.md with the next number, the exact command on the COMMAND line:\n"
              f"## REQ-<n>\n{FORMAT}\nThen stop and tell the person it's waiting. Silence is never a yes.")
    missing = [f for f in FIELDS if not reqs[req_id].get(f)]
    if missing:
        log("stopped-incomplete", cmd, req_id)
        block(f"{req_id} is missing {', '.join(missing)}. Complete it, then wait for the person.")
    verdict, note = decision(req_id)
    if verdict is None:
        log("stopped-waiting", cmd, req_id)
        block(f"{req_id} is waiting for the person's reply. Stop here; don't retry until they answer.")
    if verdict == "SKIP":
        log("stopped-skipped", cmd, req_id)
        block(f"the person skipped {req_id}{': ' + note if note else ''}. Don't run it; log it and move on.")
    if verdict == "EDIT":
        log("stopped-edit", cmd, req_id)
        block(f"the person asked for changes to {req_id}{': ' + note if note else ''}. Send it back to its owner, "
              "then file a new request.")
    if used(req_id):
        log("stopped-reused", cmd, req_id)
        block(f"{req_id} was approved once and has already run. A new run needs a new request.")
    try:
        USED.parent.mkdir(parents=True, exist_ok=True)
        with USED.open("a") as f:
            f.write(req_id + "\n")
    except OSError:
        block("couldn't record the approval as used, so it's blocked (failing closed).")
    log("approved-ran", cmd, req_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
