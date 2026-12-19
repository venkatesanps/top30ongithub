#!/usr/bin/env python3
"""Controls for the data engineering and insights AI team, run by Claude Code hooks through guard.sh.

    guard.sh session-start | user-prompt-submit | pre-tool-use | post-tool-use | stop | audit
    python3 guard.py selftest      load the policy and write one audit record

Reads the hook's JSON on stdin. Exit 2 blocks (pre-tool-use, user-prompt-submit) or sends
Claude back with the reason on stderr (post-tool-use, stop). Every decision is appended to a
hash-chained audit file, audit/<session>.jsonl; controls/verify.py audit checks the chain.

The policy is controls/policy.json. Agents can't edit it, this file, or the audit trail.
"""
import fnmatch
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scan  # noqa: E402

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or HERE.parent.parent).resolve()
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob", "LS"}
GENESIS = "0" * 64
WRITE_BASH = re.compile(r"(^|[^0-9&-])>{1,2}(?!\s*(/dev/null|&))|\btee\b|\bsed\s+(-[a-z]*i|--in-place)|\b(mv|cp|rm|rmdir|"
                        r"mkdir|touch|truncate|chmod|chown|ln|install|patch|dd)\b|\bgit\s+(commit|add|checkout|switch|"
                        r"restore|reset|rebase|merge|cherry-pick|stash|push|tag|apply)\b|\b(npm|pip3?|yarn|pnpm)\s+"
                        r"(install|add|uninstall|remove)\b|python3?\s+-c\b.*\b(open|write)\b")


class Block(Exception):
    pass


def load_policy():
    return json.loads((ROOT / "controls/policy.json").read_text())


def load_team():
    try:
        return json.loads((ROOT / "team.json").read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def change_id(policy):
    cid = os.environ.get("TEAM_CHANGE_ID", "").strip()
    if not cid:
        try:
            cid = (ROOT / ".team/current-change").read_text().strip()
        except OSError:
            cid = ""
    ok = bool(cid) and re.search(policy.get("change_id_pattern", r".+"), cid) is not None
    return cid, ok


def git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def who():
    return git("config", "user.email") or os.environ.get("USER") or os.environ.get("USERNAME") or "unknown"


def protected(branch, policy):
    return any(fnmatch.fnmatch(branch, p) for p in policy.get("protected_branches", []))


def kill_switch():
    f = ROOT / "controls/STOP"
    if f.exists() or os.environ.get("TEAM_KILL_SWITCH"):
        reason = ""
        try:
            reason = f.read_text().strip()[:300]
        except OSError:
            pass
        return reason or os.environ.get("TEAM_KILL_SWITCH") or "no reason given"
    return None


def rel(path):
    try:
        p = Path(path)
        p = (ROOT / p if not p.is_absolute() else p).resolve()
        return p.relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return None


def match_any(path, globs):
    """fnmatch where ** also matches zero folders (so docs/** matches docs/a.md and docs/x/a.md)."""
    for g in globs:
        if fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.replace("**/", "")) or \
                (g.endswith("/**") and (path == g[:-3] or path.startswith(g[:-2]))):
            return True
    return False


def in_read_roots(path, policy):
    """True when path is inside a folder listed in policy extra_read_roots or team.json legacy.path."""
    roots = list(policy.get("extra_read_roots", []))
    legacy = load_team().get("legacy", {}).get("path")
    if legacy:
        roots.append(legacy)
    try:
        p = Path(path).expanduser().resolve()
    except OSError:
        return False
    for r in roots:
        try:
            base = Path(r).expanduser()
            base = (base if base.is_absolute() else ROOT / base).resolve()
            p.relative_to(base)
            return True
        except (ValueError, OSError):
            continue
    return False


# ---------- audit trail ----------

def record_hash(prev, rec):
    body = json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256((prev + "\n" + body).encode()).hexdigest()


def audit(payload, policy, event, decision, reason="", target="", extra=None):
    adir = ROOT / (policy.get("audit", {}).get("dir") or "audit")
    adir.mkdir(parents=True, exist_ok=True)
    sid = re.sub(r"[^A-Za-z0-9_.-]", "_", str(payload.get("session_id") or "no-session"))[:80]
    path = adir / f"{sid}.jsonl"
    allow = policy.get("scan", {}).get("allow_values", [])
    lock = open(adir / ".lock", "a")
    try:
        try:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        except (ImportError, OSError):
            pass
        prev, seq = GENESIS, 0
        if path.is_file():
            lines = [x for x in path.read_text().splitlines() if x.strip()]
            if lines:
                last = json.loads(lines[-1])
                prev, seq = last["hash"], last["seq"] + 1
        cid, _ = change_id(policy)
        rec = {
            "v": 1, "seq": seq, "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "session": sid, "event": event, "agent": payload.get("agent_type") or "", "tool": payload.get("tool_name") or "",
            "target": scan.redact(str(target), allow)[:400], "decision": decision,
            "reason": scan.redact(str(reason), allow)[:400], "change": cid, "user": who(), "prev": prev,
        }
        if extra:
            rec["extra"] = extra
        rec["hash"] = record_hash(prev, rec)
        line = json.dumps(rec, sort_keys=True, ensure_ascii=False)
        with open(path, "a") as f:
            f.write(line + "\n")
    finally:
        lock.close()
    sink = policy.get("audit", {}).get("sink_command")
    if sink:
        try:
            subprocess.run(sink, shell=True, input=line, text=True, timeout=5, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            pass


# ---------- events ----------

def session_start(p, policy):
    team = load_team()
    cid, ok = change_id(policy)
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    print(f"Today is {time.strftime('%Y-%m-%d')}. Data engineering and insights AI team: {team.get('initiative', '[initiative]')}.")
    print(f"Legacy: {team.get('legacy', {}).get('stack', '?')} -> target: {team.get('target', {}).get('stack', '?')}. "
          f"Warehouse target for agents: {team.get('target', {}).get('warehouse_target', 'ci')} only. "
          f"Data allowed: {team.get('data', {}).get('classification', '?')}.")
    cdes = team.get("critical_data_elements") or []
    if cdes:
        print("Critical data elements (column lineage required): " + ", ".join(map(str, cdes[:30])))
    if ok:
        print(f"Active change: {cid}. Work for it lives in changes/{cid}/.")
    else:
        print("NO VALID CHANGE ID IS SET. Edits and commands are blocked until the person starts the session with "
              "./run.sh --change <ID>. Reading and planning in chat are fine.")
    if branch and protected(branch, policy):
        print(f"WARNING: on protected branch '{branch}'. Commits and pushes are blocked; ask the person to switch "
              f"to a change branch (git switch -c ai/{cid or '<change>'}).")
    k = kill_switch()
    if k:
        print(f"KILL SWITCH ENGAGED (controls/STOP): {k}. Every tool call is blocked. Tell the person.")
    mem = ROOT / "memory/MEMORY.md"
    if mem.is_file():
        print("Team memory (memory/MEMORY.md), first 150 lines:")
        print("\n".join(mem.read_text().splitlines()[:150]))
    pbs = sorted(x.stem for x in (ROOT / "playbooks").glob("*.md"))
    if pbs:
        print("Playbooks: " + " ".join(pbs))
    policy_hash = hashlib.sha256((ROOT / "controls/policy.json").read_bytes()).hexdigest()
    audit(p, policy, "SessionStart", "info", target=p.get("source", ""),
          extra={"model": p.get("model", ""), "branch": branch, "policy_sha256": policy_hash,
                 "head": git("rev-parse", "--short", "HEAD")})
    return 0


def user_prompt_submit(p, policy):
    k = kill_switch()
    if k:
        audit(p, policy, "UserPromptSubmit", "block", f"kill switch: {k}")
        raise Block(f"Kill switch engaged (controls/STOP): {k}. Nothing runs until a control owner removes it.")
    prompt = p.get("prompt") or ""
    hits = scan.find(prompt, policy.get("scan", {}).get("allow_values", []))
    if hits:
        kinds = sorted({h["type"] for h in hits})
        audit(p, policy, "UserPromptSubmit", "block", "sensitive data in prompt", extra={"types": kinds})
        raise Block(f"Prompt held: it contains what looks like {', '.join(kinds)}. Use synthetic or masked data "
                    "(controls/data-handling.md). The prompt was not processed, but it can remain in your local "
                    "prompt history and transcript; clear those if it held real data.")
    audit(p, policy, "UserPromptSubmit", "allow", target=f"{len(prompt)} chars")
    return 0


def check_bash(cmd, policy, agent, cid_ok):
    for b in policy.get("blocked_commands", []):
        if re.search(b["pattern"], cmd, re.I):
            raise Block(b["reason"])
    for host in re.findall(r"(?i)\b(?:https?|ftp|s3|gs)://([^/\s\"'`:@]+)", cmd) + \
            re.findall(r"\b[\w.-]+@([\w.-]+\.[a-z]{2,}):", cmd):
        if not any(fnmatch.fnmatch(host.lower(), h) for h in policy.get("egress", {}).get("allowed_hosts", [])):
            raise Block(f"network access to {host} is not on the egress allowlist (controls/policy.json)")
    hits = scan.find(cmd, policy.get("scan", {}).get("allow_values", []))
    if hits:
        raise Block(f"the command contains what looks like {hits[0]['type']}; use a variable from your secret "
                    "store or synthetic data")
    words = set(re.split(r"[\s;|&()<>'\"=]+", cmd))
    for w in words:
        r = rel(w) if w and not w.startswith("-") else None
        if r and match_any(r, policy.get("sensitive_read", [])):
            raise Block(f"{r} holds secrets or production data")
    writes = WRITE_BASH.search(cmd)
    if writes:
        if agent in policy.get("read_only_agents", []):
            raise Block(f"the {agent} agent is read-only (segregation of duties); report the fix instead")
        for w in words:
            r = rel(w) if w and not w.startswith("-") else None
            if r and match_any(r, policy.get("restricted_write", [])):
                raise Block(f"{r} is a controlled file; only its owners change it, outside the agent session")
        if re.search(r"\bgit\s+(commit|push|merge|rebase|cherry-pick)\b", cmd):
            branch = git("rev-parse", "--abbrev-ref", "HEAD")
            if branch and protected(branch, policy):
                raise Block(f"'{branch}' is a protected branch; work on a change branch")


def pre_tool_use(p, policy):
    tool = p.get("tool_name") or ""
    ti = p.get("tool_input") or {}
    agent = p.get("agent_type") or ""
    cid, cid_ok = change_id(policy)
    target = ti.get("command") or ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or \
        ti.get("url") or ti.get("pattern") or ti.get("query") or ti.get("description") or ""
    try:
        k = kill_switch()
        if k:
            raise Block(f"kill switch engaged (controls/STOP): {k}")
        if tool.startswith("mcp__") and not any(fnmatch.fnmatch(tool, m) for m in policy.get("mcp_allowed", [])):
            raise Block(f"MCP tool {tool} is not on the approved list (controls/policy.json mcp_allowed)")
        needs_change = tool in WRITE_TOOLS or tool == "Bash" or tool.startswith("mcp__")
        if needs_change and policy.get("require_change_id", True) and not cid_ok:
            raise Block("no valid change ID for this session; the person starts it with ./run.sh --change <ID>"
                        + (f" ('{cid}' doesn't match the pattern)" if cid else ""))
        if tool in READ_TOOLS:
            raw = ti.get("file_path") or ti.get("path") or "."
            r = rel(raw)
            if r is None and not in_read_roots(raw, policy):
                raise Block(f"{raw} is outside the project and outside extra_read_roots in controls/policy.json")
            if r and match_any(r, policy.get("sensitive_read", [])):
                raise Block(f"{r} holds secrets or production data")
            glob = ti.get("glob") or ""
            if glob and match_any(glob, policy.get("sensitive_read", [])):
                raise Block(f"searching {glob} would read secrets or production data")
        elif tool in WRITE_TOOLS:
            raw = ti.get("file_path") or ti.get("notebook_path") or ""
            r = rel(raw)
            if r is None:
                raise Block(f"{raw} is outside the project; agents write only inside it")
            if match_any(r, policy.get("restricted_write", [])):
                raise Block(f"{r} is a controlled file; only its owners change it, outside the agent session")
            if agent in policy.get("read_only_agents", []):
                raise Block(f"the {agent} agent is read-only (segregation of duties); report the fix instead")
            own = policy.get("write_ownership", {})
            globs = own.get(agent, own.get("_other_agents", [])) if agent else own.get("_session", ["**"])
            if not match_any(r, globs):
                who_ = agent or "this session"
                raise Block(f"{who_} may write only {', '.join(globs)} (segregation of duties); hand {r} to "
                            "the agent that owns it")
            if cid_ok and r.startswith("changes/") and not r.startswith(f"changes/{cid}/"):
                raise Block(f"this session is for {cid}; {r} belongs to another change")
        elif tool == "Bash":
            check_bash(ti.get("command") or "", policy, agent, cid_ok)
        elif tool in ("WebFetch",):
            m = re.match(r"(?i)https?://([^/:]+)", ti.get("url") or "")
            host = (m.group(1) if m else "").lower()
            if not any(fnmatch.fnmatch(host, h) for h in policy.get("egress", {}).get("allowed_hosts", [])):
                raise Block(f"{host or 'that URL'} is not on the egress allowlist (controls/policy.json)")
        elif tool == "WebSearch" and not policy.get("egress", {}).get("allow_web_search", False):
            raise Block("web search is off for this team (controls/policy.json egress.allow_web_search)")
    except Block as e:
        audit(p, policy, "PreToolUse", "block", str(e), target)
        raise
    audit(p, policy, "PreToolUse", "allow", target=target)
    return 0


def post_tool_use(p, policy):
    tool = p.get("tool_name") or ""
    ti = p.get("tool_input") or {}
    allow = policy.get("scan", {}).get("allow_values", [])
    allow_paths = policy.get("scan", {}).get("allow_paths", [])
    if tool in WRITE_TOOLS:
        f = Path(ti.get("file_path") or ti.get("notebook_path") or "")
        f = f if f.is_absolute() else ROOT / f
        if not f.is_file():
            return 0
        r = rel(f) or str(f)
        problems = []
        checks = {".sh": ["bash", "-n"], ".py": [sys.executable, "-m", "py_compile"],
                  ".json": [sys.executable, "-m", "json.tool"]}
        if f.suffix in checks:
            res = subprocess.run(checks[f.suffix] + [str(f)], capture_output=True, text=True)
            if res.returncode:
                problems.append(f"syntax: {(res.stderr or res.stdout).strip()[:300]}")
        text = scan.read_text(f)
        if text and not match_any(r, allow_paths):
            hits = scan.find(text, allow)
            if hits:
                problems.append("contains what looks like " + ", ".join(f"{h['type']} (line {h['line']})"
                                                                       for h in hits[:5])
                                + ". Replace it with synthetic data or a secret-store reference")
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        audit(p, policy, "PostToolUse", "flag" if problems else "ok", "; ".join(problems), r,
              extra={"sha256": digest})
        if problems:
            raise Block(f"{r}: " + " | ".join(problems))
        return 0
    if tool in ("Read", "Bash", "Grep") or tool.startswith("mcp__"):
        out = p.get("tool_response")
        text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
        src = rel(ti.get("file_path") or "") or ""
        if text and not (src and match_any(src, allow_paths)):
            hits = scan.find(text[:2_000_000], allow)
            if hits:
                kinds = sorted({h["type"] for h in hits})
                target = src or (ti.get("command") or tool)
                audit(p, policy, "PostToolUse", "data-exposure", f"output held {', '.join(kinds)}", target)
                raise Block(f"That output held what looks like {', '.join(kinds)} (from {target}). Don't copy it into "
                            "files, summaries or other agents' prompts. Tell the person where it came from; under "
                            "controls/data-handling.md it is reported, and the source should be masked or replaced "
                            "with synthetic data.")
    return 0


def stop(p, policy):
    chk = ROOT / "controls/checks.sh"
    if not chk.is_file():
        return 0
    sid = re.sub(r"[^A-Za-z0-9_.-]", "_", str(p.get("session_id") or "x"))[:80]
    state = ROOT / ".team" / f"stop-tries-{sid}"
    state.parent.mkdir(exist_ok=True)
    res = subprocess.run(["bash", str(chk)], cwd=ROOT, capture_output=True, text=True, timeout=540,
                         stdin=subprocess.DEVNULL)
    if res.returncode == 0:
        state.unlink(missing_ok=True)
        audit(p, policy, "Stop", "pass")
        return 0
    tries = int(state.read_text() or 0) + 1 if state.is_file() else 1
    state.write_text(str(tries))
    tail = "\n".join((res.stdout + res.stderr).strip().splitlines()[-40:])
    if tries > 3:
        state.unlink(missing_ok=True)
        audit(p, policy, "Stop", "gave-up", "controls/checks.sh still failing after 3 tries")
        print(json.dumps({"systemMessage": "controls/checks.sh still fails after 3 tries; stopping. The change is "
                                           "NOT ready: read the failures before using any of it."}))
        return 0
    audit(p, policy, "Stop", "retry", f"checks failed (try {tries} of 3)")
    raise Block(f"controls/checks.sh failed (try {tries} of 3):\n{tail}\nFix it, or say what is blocking you.")


def audit_only(p, policy):
    ev = p.get("hook_event_name") or "Event"
    target = p.get("agent_type") or p.get("reason") or p.get("trigger") or ""
    audit(p, policy, ev, "info", target=target)
    return 0


EVENTS = {"session-start": session_start, "user-prompt-submit": user_prompt_submit, "pre-tool-use": pre_tool_use,
          "post-tool-use": post_tool_use, "stop": stop, "audit": audit_only}


def main(argv):
    if not argv or argv[0] not in list(EVENTS) + ["selftest"]:
        print(f"usage: guard.py {{{'|'.join(EVENTS)}|selftest}}", file=sys.stderr)
        return 64
    ev = argv[0]
    try:
        policy = load_policy()
    except (OSError, json.JSONDecodeError) as e:
        print(f"AI controls: controls/policy.json is missing or invalid ({e}); failing closed.", file=sys.stderr)
        return 2 if ev in ("pre-tool-use", "user-prompt-submit") else 0
    if ev == "selftest":
        audit({"session_id": "selftest"}, policy, "SelfTest", "info")
        print(f"policy ok, audit writable at {ROOT / policy.get('audit', {}).get('dir', 'audit')}")
        return 0
    raw = sys.stdin.read()
    try:
        p = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        print("AI controls: hook input was not JSON; failing closed.", file=sys.stderr)
        return 2 if ev in ("pre-tool-use", "user-prompt-submit") else 0
    try:
        return EVENTS[ev](p, policy)
    except Block as e:
        if ev == "pre-tool-use":
            print(f"Blocked by AI controls: {e}. If the person needs this done, they do it outside the agent "
                  "session or change controls/policy.json through its owners.", file=sys.stderr)
        else:
            print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
