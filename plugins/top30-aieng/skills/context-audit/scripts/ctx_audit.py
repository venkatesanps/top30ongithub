#!/usr/bin/env python3
"""Audit an agent's request log for context-engineering problems: prompt-cache breakers, edited
history, tool churn, unstable JSON, bloated tool sets, stale tool output and repetition ruts.
Standard library only. Reads a log; never calls a model.

    ctx_audit.py audit requests.jsonl [--stale-after 10] [--big 1500] [--json] [--fail-on warning]
    ctx_audit.py budget requests.jsonl [--index -1] [--json]

requests.jsonl: one line per model request, as sent. Anthropic Messages shape
  {"system": "..." | [blocks], "tools": [{"name", "description", "input_schema"}], "messages": [...],
   "usage": {"input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"}}   (usage optional)
or OpenAI chat shape ({"messages": [{"role": "system", ...}, ...], "tools": [{"type": "function",
"function": {...}}]}). Requests of one session in order; add "session" to mix several sessions.

Token counts are estimates (characters / 4). Exit: 0 ok, 1 findings at or above --fail-on, 2 bad input.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

SEV = {"info": 0, "warning": 1, "error": 2}
VOLATILE = [
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?"), "ISO timestamp"),
    (re.compile(r"\b\d{1,2}:\d{2}:\d{2}\b"), "clock time with seconds"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "UUID"),
    (re.compile(r"\b(?:current (?:date|time)|today is|now is|the date is)\s*(?:is|:)?\s*(?:\d|(?:jan|feb|mar|apr|may|jun|"
                r"jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun)\w*\b)", re.I), "date or time value"),
    (re.compile(r"\b(?:request|session|trace)[_ ]?id\s*[:=]\s*\S+", re.I), "per-request id"),
    (re.compile(r"\b1[6-9]\d{8}(?:\d{3})?\b"), "Unix timestamp"),
]


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def tok(s):
    return len(s) // 4


def dumps(o):
    return json.dumps(o, ensure_ascii=False)


def load(path):
    reqs = []
    try:
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        reqs.append(normalize(json.loads(line)))
                    except json.JSONDecodeError as e:
                        die(f"{path}:{n} is not JSON ({e})")
    except FileNotFoundError:
        die(f"{path} not found")
    if not reqs:
        die("no requests in the log")
    return reqs


def normalize(r):
    """Return {session, system(str), tools(list of {name, description, schema, raw}), messages(list), usage}."""
    msgs = list(r.get("messages") or [])
    system = r.get("system", "")
    if not system and msgs and msgs[0].get("role") in ("system", "developer"):
        system = msgs[0].get("content", "")
        msgs = msgs[1:]
    if isinstance(system, list):
        system = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in system)
    tools = []
    for t in r.get("tools") or []:
        f = t.get("function", t) if isinstance(t, dict) else {}
        tools.append({"name": f.get("name", "?"), "description": f.get("description", "") or "",
                      "schema": f.get("input_schema", f.get("parameters", {})), "raw": t})
    return {"session": str(r.get("session", "default")), "system": str(system), "tools": tools, "messages": msgs,
            "usage": r.get("usage") or {}}


def blocks(msg):
    c = msg.get("content")
    if isinstance(c, list):
        return c
    out = [{"type": "text", "text": c if isinstance(c, str) else dumps(c)}] if c is not None else []
    for tc in msg.get("tool_calls") or []:  # OpenAI assistant tool calls
        fn = tc.get("function", {})
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except json.JSONDecodeError:
            args = {"_raw": fn.get("arguments")}
        out.append({"type": "tool_use", "name": fn.get("name"), "input": args, "_raw_args": fn.get("arguments")})
    if msg.get("role") == "tool":
        out = [{"type": "tool_result", "content": c if isinstance(c, str) else dumps(c)}]
    return out


def segments(r):
    segs = [("tools", dumps([t["raw"] for t in r["tools"]])), ("system", r["system"])]
    segs += [(f"message {i}", dumps(m)) for i, m in enumerate(r["messages"])]
    return segs


def text_of(b):
    if b.get("type") == "text":
        return b.get("text", "")
    if b.get("type") == "tool_result":
        c = b.get("content")
        if isinstance(c, list):
            return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
        return c if isinstance(c, str) else dumps(c)
    if b.get("type") == "tool_use":
        return dumps(b.get("input"))
    return dumps(b)


def jaccard(a, b):
    a, b = set(re.findall(r"\w+", a.lower())), set(re.findall(r"\w+", b.lower()))
    return len(a & b) / len(a | b) if a | b else 0.0


def audit(reqs, stale_after=10, big=1500):
    findings = []

    def add(rule, sev, where, msg):
        findings.append({"rule": rule, "severity": sev, "where": where, "message": msg})

    by_session = defaultdict(list)
    for i, r in enumerate(reqs):
        by_session[r["session"]].append((i, r))

    reuse_tokens = total_tokens = 0
    measured = Counter()
    for sess, items in by_session.items():
        first = items[0][1]
        # C01 volatile values in the cacheable prefix
        for label, txt in (("system", first["system"]), ("tools", dumps([t["raw"] for t in first["tools"]]))):
            for rx, what in VOLATILE:
                m = rx.search(txt)
                if m:
                    add("C01", "error", f"{sess}: {label}", f"{what} '{m.group(0)}' in the {label}. It changes every "
                        "request and invalidates the prompt cache from that point on. Move it to the latest user "
                        "message or drop it.")
                    break
        prev = None
        tool_sig_prev = None
        err_seen = {}
        for idx, r in items:
            segs = segments(r)
            full = "".join(t for _, t in segs)
            for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
                measured[k] += int(r["usage"].get(k) or 0)
            sig = [dumps(t["raw"]) for t in r["tools"]]
            if tool_sig_prev is not None and sig != tool_sig_prev:
                names_prev = {json.loads(s).get("name", json.loads(s).get("function", {}).get("name")) for s in tool_sig_prev}
                names_now = {t["name"] for t in r["tools"]}
                change = []
                if names_now - names_prev:
                    change.append("added " + ", ".join(sorted(names_now - names_prev)))
                if names_prev - names_now:
                    change.append("removed " + ", ".join(sorted(names_prev - names_now)))
                add("C03", "warning", f"{sess}: request {idx}", "Tool definitions changed mid-session ("
                    + ("; ".join(change) or "same names, edited definitions") + "). Tools sit at the front of the "
                    "prompt, so this re-bills everything after them, and old calls may name tools that no longer "
                    "exist. Keep the set fixed and restrict choices by state (tool_choice, prefill, or a prefix "
                    "such as browser_*).")
            tool_sig_prev = sig
            if prev is not None:
                pfull = "".join(t for _, t in segments(prev))
                lcp = len(os.path.commonprefix([pfull, full]))
                reuse_tokens += tok(full[:lcp])
                total_tokens += tok(full)
                # history edits, compared message by message (independent of where the prefix broke)
                for k in range(min(len(prev["messages"]), len(r["messages"]))):
                    was, now = prev["messages"][k], r["messages"][k]
                    if dumps(was) == dumps(now):
                        continue
                    lost_err = any(b.get("is_error") for b in blocks(was) if isinstance(b, dict)) and \
                        not any(b.get("is_error") for b in blocks(now) if isinstance(b, dict))
                    if lost_err:
                        add("C12", "warning", f"{sess}: request {idx}", f"An error result in message {k} was removed "
                            "or rewritten. Keep failed actions and their errors in the history; the model uses them "
                            "to avoid repeating the mistake.")
                    else:
                        add("C04", "warning", f"{sess}: request {idx}", f"History edited: message {k} differs from "
                            "the previous request. Keep context append-only; compact on purpose (all at once) "
                            "instead of rewriting old turns.")
                    break
                if len(r["messages"]) < len(prev["messages"]):
                    add("C04", "info", f"{sess}: request {idx}", f"History shortened from {len(prev['messages'])} to "
                        f"{len(r['messages'])} messages. Fine for deliberate compaction; if it happens every turn the "
                        "cache never warms.")
                # where did it break?
                pos = 0
                for label, txt in segments(prev):
                    if lcp < pos + len(txt):
                        if label == "system":
                            add("C02", "error", f"{sess}: request {idx}", f"System prompt changed (at char "
                                f"{lcp - pos}); nothing after it can be served from the prompt cache.")
                        # a change inside "tools" is reported by C03
                        break
                    pos += len(txt)
            prev = r
        # repetition and key order over the last request of the session
        last = items[-1][1]
        calls = []
        for m in last["messages"]:
            for b in blocks(m):
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls.append((b.get("name"), b.get("input"), b.get("_raw_args")))
        exact = Counter((n, dumps(i)) for n, i, _ in calls)
        for (n, i), c in exact.items():
            if c >= 2:
                add("C08", "warning", f"{sess}", f"Tool '{n}' called {c} times with identical input {i[:80]}. "
                    "Cache the result in a file the agent can re-read, or tell the model the result is already "
                    "in context.")
        run, longest, lname = 1, 1, None
        for x in range(1, len(calls)):
            run = run + 1 if calls[x][0] == calls[x - 1][0] else 1
            if run > longest:
                longest, lname = run, calls[x][0]
        if longest >= 5:
            add("C08b", "info", f"{sess}", f"'{lname}' called {longest} times in a row. If these are separate "
                "lookups, let the tool take a list; if the agent is copying its own pattern, vary the "
                "serialization of results so it doesn't fall into a rut.")
        orders = defaultdict(set)
        for n, i, raw in calls:
            src = raw if isinstance(raw, str) else None
            if src:
                try:
                    keys = tuple(json.loads(src).keys())
                except (json.JSONDecodeError, AttributeError):
                    continue
            elif isinstance(i, dict):
                keys = tuple(i.keys())
            else:
                continue
            orders[(n, frozenset(keys))].add(keys)
        for (n, _), ks in orders.items():
            if len(ks) > 1:
                add("C05", "warning", f"{sess}", f"Tool '{n}' inputs serialized with different key orders "
                    f"({' vs '.join(','.join(k) for k in list(ks)[:2])}). Serialize with sorted keys so identical "
                    "history serializes identically.")
        # stale big tool results
        nmsg = len(last["messages"])
        for k, m in enumerate(last["messages"]):
            for b in blocks(m):
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    t = tok(text_of(b))
                    if t >= big and nmsg - k > stale_after:
                        add("C07", "info", f"{sess}: message {k}", f"Tool result of ~{t} tokens is {nmsg - k} "
                            "messages old and still sent every turn. Clear it (keep the path, URL or query that "
                            "can fetch it again) or write it to a file and keep a pointer.")
        # recitation in long runs
        if len(calls) >= 30:
            tail = last["messages"][-20:]
            if not any(re.search(r"(- \[[ x]\]|\btodo\b|\bplan:|\bprogress\b|\bnext steps?\b)", text_of(b), re.I)
                       for m in tail for b in blocks(m) if isinstance(b, dict)):
                add("C11", "info", f"{sess}", f"{len(calls)} tool calls and no plan or todo restated in the last 20 "
                    "messages. Have the agent keep a todo file and re-read or rewrite it, so the goal stays near "
                    "the end of the context.")
    # tool set shape (first request)
    tools = reqs[0]["tools"]
    if len(tools) > 20:
        add("C10", "warning", "tools", f"{len(tools)} tools loaded. Large tool sets raise wrong-tool picks and cost "
            "tokens every request; keep the minimum set, or load groups on demand at session start.")
    for x in range(len(tools)):
        for y in range(x + 1, len(tools)):
            if tools[x]["description"] and jaccard(tools[x]["description"], tools[y]["description"]) > 0.6:
                add("C10b", "warning", "tools", f"'{tools[x]['name']}' and '{tools[y]['name']}' have near-identical "
                    "descriptions. If a person can't say which to use, the model can't either: merge them or say "
                    "when to use each.")
    for t in tools:
        if len(t["description"]) < 20:
            add("C10c", "warning", "tools", f"Tool '{t['name']}' has a description under 20 characters. Say what it "
                "does, when to use it and what it returns.")
        props = (t["schema"] or {}).get("properties", {}) if isinstance(t["schema"], dict) else {}
        undoc = [p for p, v in props.items() if isinstance(v, dict) and not v.get("description") and not v.get("enum")]
        if undoc:
            add("C10d", "info", "tools", f"Tool '{t['name']}' parameters without descriptions: {', '.join(undoc[:6])}.")
    if len(tools) > 10:
        prefixes = Counter(t["name"].split("_")[0] for t in tools if "_" in t["name"])
        grouped = sum(c for c in prefixes.values() if c >= 2)
        if grouped < len(tools) / 2:
            add("C09", "info", "tools", "Most tool names share no prefix. Consistent prefixes (browser_, db_, fs_) "
                "let you restrict the model to a group by state without removing definitions.")
    summary = {"requests": len(reqs), "sessions": len(by_session),
               "est_prefix_reuse": round(reuse_tokens / total_tokens, 3) if total_tokens else 0.0}
    m_total = measured["input_tokens"] + measured["cache_read_input_tokens"] + measured["cache_creation_input_tokens"]
    if m_total:
        summary["measured_cache_hit"] = round(measured["cache_read_input_tokens"] / m_total, 3)
    return summary, findings


def budget(r):
    parts = Counter()
    parts["tools"] = tok(dumps([t["raw"] for t in r["tools"]]))
    parts["system"] = tok(r["system"])
    for m in r["messages"]:
        for b in blocks(m):
            if not isinstance(b, dict):
                continue
            kind = b.get("type")
            key = {"tool_result": "tool results", "tool_use": "tool calls"}.get(
                kind, "user text" if m.get("role") == "user" else "assistant text")
            parts[key] += tok(text_of(b))
    return parts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("audit")
    s.add_argument("log")
    s.add_argument("--stale-after", type=int, default=10)
    s.add_argument("--big", type=int, default=1500)
    s.add_argument("--fail-on", choices=["info", "warning", "error"], default="error")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("budget")
    s.add_argument("log")
    s.add_argument("--index", type=int, default=-1)
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    reqs = load(a.log)
    if a.cmd == "budget":
        try:
            r = reqs[a.index]
        except IndexError:
            die(f"--index {a.index} out of range (log has {len(reqs)} requests)")
        parts = budget(r)
        tot = sum(parts.values()) or 1
        if a.json:
            print(json.dumps({"tokens": dict(parts), "total": tot}, indent=2))
        else:
            print(f"request {a.index}: ~{tot} tokens")
            for k, v in parts.most_common():
                print(f"  {k:15} {v:>8}  {v / tot:6.1%}  " + "#" * int(40 * v / tot))
            if parts["tool results"] / tot > 0.5:
                print("tool results are over half the context: clear old ones or return less from tools")
        return 0
    summary, findings = audit(reqs, a.stale_after, a.big)
    worst = max((SEV[f["severity"]] for f in findings), default=-1)
    if a.json:
        print(json.dumps({"summary": summary, "findings": findings}, indent=2))
    else:
        line = f"requests {summary['requests']}  sessions {summary['sessions']}  estimated prefix reuse " \
               f"{summary['est_prefix_reuse']:.0%}"
        if "measured_cache_hit" in summary:
            line += f"  measured cache hit {summary['measured_cache_hit']:.0%}"
        print(line)
        for f in sorted(findings, key=lambda f: -SEV[f["severity"]]):
            print(f"{f['rule']:5} {f['severity']:7} [{f['where']}] {f['message']}")
        if not findings:
            print("no findings")
    return 1 if worst >= SEV[a.fail_on] else 0


if __name__ == "__main__":
    sys.exit(main())
