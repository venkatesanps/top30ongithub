#!/usr/bin/env python3
"""Approval gate (PreToolUse). Called by pre-tool-use.sh with the hook JSON on stdin.

Anything that leaves this folder (send, post, publish, pay, delete, share) runs only when:
  1. approvals/requests.md has a request whose COMMAND line is exactly this command, and
  2. approvals/decisions.md (written by the person, via ./approve.sh) says APPROVE for it, and
  3. that approval hasn't been used yet: one approval runs one command once.
Agents can't write decisions, the gate list or the gate's own log. In a dry run (.team/dry-run
exists) every gated action is stopped, approved or not. Every gated decision is logged to
.team/gate-events.jsonl. A command that runs a script in this folder (bash x.sh, ./x.sh,
python3 x.py) is also gated when the script's own text matches the gate list.

Read-only agents: an agent whose tools list has no Edit or Write (the reviewer) may use Bash
only for the commands in .claude/hooks/read-only-commands.txt, and may redirect output only to
>> reviews/log.md or /dev/null. Claude Code sends agent_type with each subagent tool call, so
the agent's own tools list is the contract and this hook holds its Bash to it. This stops the
usual ways of writing; it isn't a sandbox.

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
PERSON_ONLY = ("approvals/decisions.md", "approvals/gated.txt", ".team/", "approve.sh", ".claude/hooks/",
               ".claude/settings.json", ".claude/settings.local.json")
AGENTS = ROOT / ".claude/agents"
READ_ONLY_CMDS = ROOT / ".claude/hooks/read-only-commands.txt"
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
OK_REDIRECTS = re.compile(r"^(\d?>&\d|[&\d]?>>?/dev/null|>>(\./)?reviews/log\.md)$")
SCRIPT_RUN = re.compile(r"(?:^|[\s;&|(])(?:(?:ba|z|da)?sh|python3?|node|ruby|perl)\s+([\w./-]+\.(?:sh|py|js|rb|pl))\b"
                        r"|(?:^|[\s;&|(])(\./[\w./-]+)")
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


def agent_tools(agent):
    """The tools and disallowedTools lists of .claude/agents/<name>.md, or None if no such agent."""
    if not agent or not AGENTS.is_dir():
        return None
    for p in AGENTS.glob("*.md"):
        m = re.match(r"---\n(.*?)\n---", p.read_text(errors="replace"), re.S)
        if not m:
            continue
        fm = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l and not l.startswith(" "))
        fm = {k.strip(): v.strip() for k, v in fm.items()}
        if fm.get("name") == agent:
            split = lambda v: {x.strip() for x in v.split(",") if x.strip()}
            return split(fm.get("tools", "")), split(fm.get("disallowedTools", ""))
    return None


def is_read_only(agent):
    t = agent_tools(agent)
    if t is None:
        return False
    tools, disallowed = t
    return bool(tools) and not (tools & WRITE_TOOLS) or WRITE_TOOLS <= disallowed


def split_shell(cmd):
    """Split on ; && || | & and newlines outside quotes. Returns (subcommands, redirects per subcommand)."""
    subs, cur, q, i = [], "", None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            cur += c
            if c == q:
                q = None
            elif c == "\\" and q == '"' and i + 1 < len(cmd):
                cur += cmd[i + 1]
                i += 1
        elif c in "'\"":
            q = c
            cur += c
        elif c == "\\" and i + 1 < len(cmd):
            cur += c + cmd[i + 1]
            i += 1
        elif c in ";|&\n":
            if c == "&" and cur.rstrip().endswith((">", "<")) or (c == "&" and i + 1 < len(cmd) and cmd[i + 1] == ">"):
                cur += c
            else:
                subs.append(cur)
                cur = ""
        else:
            cur += c
        i += 1
    subs.append(cur)
    return [s.strip() for s in subs if s.strip()], q is not None


def redirects(sub):
    """(sub without its redirects, [redirects with spaces removed]). Only > outside quotes counts."""
    out, reds, q, i = "", [], None, 0
    while i < len(sub):
        c = sub[i]
        if q:
            out += c
            if c == q:
                q = None
            i += 1
            continue
        if c in "'\"":
            q = c
            out += c
            i += 1
            continue
        m = re.match(r"(&|\d)?>>?\s*(&\d|[^\s;|&<>]+)?", sub[i:]) if c in ">&0123456789" else None
        if m and ">" in m.group(0) and (c == ">" or i == 0 or sub[i - 1] in " \t"):
            reds.append(re.sub(r"\s+", "", m.group(0)))
            i += len(m.group(0))
            continue
        out += c
        i += 1
    return out.strip(), reds


def read_only_patterns():
    try:
        lines = READ_ONLY_CMDS.read_text().splitlines()
    except OSError:
        return []
    pats = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            try:
                pats.append(re.compile(line))
            except re.error:
                block(f".claude/hooks/read-only-commands.txt has a pattern that doesn't compile: {line!r}.")
    return pats


def check_read_only(agent, tool, inp):
    """Block anything but the allowed read-only commands for an agent whose tools can't edit."""
    if tool in WRITE_TOOLS:
        block(f"the {agent} agent is read-only: it reports problems and never edits. Send the fix to the builder.")
    if tool != "Bash":
        return
    cmd = (inp.get("command") or "").strip()
    if "`" in cmd or "$(" in cmd or "<(" in cmd:
        block(f"the {agent} agent is read-only, and command substitution can't be checked. Run the parts separately.")
    subs, open_quote = split_shell(cmd)
    if open_quote:
        block(f"the {agent} agent is read-only, and this command has an unclosed quote.")
    pats = read_only_patterns()
    for sub in subs:
        bare, reds = redirects(sub)
        bad = [r for r in reds if not OK_REDIRECTS.match(r)]
        if bad:
            block(f"the {agent} agent is read-only: it may append only to reviews/log.md (>> reviews/log.md), "
                  f"not {bad[0]}. Report the change instead of making it.")
        bare = re.sub(r"^(\w+=\S*\s+)+", "", bare)
        if not any(p.fullmatch(bare) for p in pats):
            block(f"the {agent} agent is read-only, and `{bare[:80]}` isn't on its list of allowed commands "
                  "(.claude/hooks/read-only-commands.txt: reading, searching, git status/diff/log, the checks "
                  "and tests). Report what needs doing instead.")


def script_text(cmd):
    """Text of local scripts the command runs, so gated actions hidden in a script are still gated."""
    out = []
    for m in SCRIPT_RUN.finditer(cmd):
        name = m.group(1) or m.group(2)
        p = (ROOT / name).resolve()
        try:
            if p.is_relative_to(ROOT) and p.is_file() and p.stat().st_size < 500_000:
                out.append(p.read_text(errors="replace"))
        except OSError:
            pass
    return "\n".join(out)


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        block("couldn't read the tool call, so it's blocked (failing closed).")
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}
    agent = data.get("agent_type") or ""
    if agent and is_read_only(agent):
        check_read_only(agent, tool, inp)

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = str(inp.get("file_path") or inp.get("notebook_path") or "")
        rel = path.replace(str(ROOT) + "/", "")
        if touches_person_only(rel):
            block(f"{rel} is the person's: only they approve, change the gate list, the hooks or the settings.")
        return 0
    if tool != "Bash":
        return 0

    cmd = (inp.get("command") or "").strip()
    if touches_person_only(cmd):
        block("that command touches the person's approval files, ./approve.sh, the hooks or the settings. "
              "Only the person changes those; propose the change in your reply instead.")
    pats = gated_patterns()
    if not any(p.search(cmd) for p in pats):
        inner = script_text(cmd)
        if not (inner and any(p.search(inner) for p in pats)):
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
