#!/usr/bin/env python3
"""Static review of an MCP server's source before you run it or ship it: tool descriptions and
parameters an agent can use, tool-set size and overlap, and the mistakes that break or expose a
server (stdout logging on stdio, open HTTP binds, secrets, shell and SQL injection, path traversal).
Python (FastMCP / official SDK decorators, parsed with ast) and TypeScript/JavaScript (regex, best
effort). Standard library only. Never runs, imports or connects to the server.

    mcp_lint.py PATH [PATH ...] [--json] [--fail-on error|warning|info] [--max-tools 20]

Exit: 0 ok, 1 findings at or above --fail-on (default error), 2 bad input.
"""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

SEV = {"info": 0, "warning": 1, "error": 2}
DESTRUCTIVE = re.compile(r"(^|_)(delete|drop|remove|truncate|purge|destroy|send|email|post|publish|transfer|pay|"
                         r"refund|charge|execute|exec|run_sql|write|update|create|insert|deploy|kill|cancel|restart|stop|shutdown)(_|$)")
SECRET = [(re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,})"), "API key"),
          (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
          (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "GitHub token"),
          (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
          (re.compile(r"""(?i)\b(api_?key|secret|password|passwd|token)\b\s*[:=]\s*["'][^"'\s]{8,}["']"""),
           "hard-coded credential")]
LISTY = re.compile(r"(^|_)(list|search|find|query|get_all|fetch_all|scan|browse)(_|$)")


class Finding(dict):
    pass


def add(out, rule, sev, file, line, msg):
    out.append(Finding(rule=rule, severity=sev, file=str(file), line=line, message=msg))


def words(t):
    return set(re.findall(r"[a-z]{3,}", (t or "").lower()))


# ---------------------------------------------------------------- python


def deco_kind(d):
    f = d.func if isinstance(d, ast.Call) else d
    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
    if name in ("tool", "resource", "prompt"):
        return name
    return None


def kw(d, key):
    if isinstance(d, ast.Call):
        for k in d.keywords:
            if k.arg == key:
                return k.value
    return None


def const(v):
    return v.value if isinstance(v, ast.Constant) else None


def py_file(path, text, tools, out):
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        add(out, "S00", "error", path, e.lineno, f"does not parse: {e.msg}")
        return
    stdio = bool(re.search(r"transport\s*=\s*[\"']stdio|stdio_server|\.run\(\s*\)|run_stdio", text))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            kinds = [deco_kind(d) for d in node.decorator_list]
            kind = next((k for k in kinds if k), None)
            if not kind:
                continue
            d = next(d for d in node.decorator_list if deco_kind(d))
            name = const(kw(d, "name")) or node.name
            desc = const(kw(d, "description")) or ast.get_docstring(node) or ""
            args = [a for a in node.args.args + node.args.kwonlyargs if a.arg not in ("self", "ctx", "context")]
            ann = kw(d, "annotations")
            has_hint = ann is not None and "destructive" in ast.unparse(ann).lower()
            body_src = ast.get_source_segment(text, node) or ""
            tools.append({"file": str(path), "line": node.lineno, "kind": kind, "name": name, "desc": desc,
                          "params": [a.arg for a in args], "hint": has_hint, "body": body_src,
                          "untyped": [a.arg for a in args if a.annotation is None],
                          "undocumented": [a.arg for a in args if a.arg not in desc and
                                           "Field(" not in ast.unparse(a.annotation or ast.Constant(None)) and
                                           "Annotated" not in ast.unparse(a.annotation or ast.Constant(None))],
                          "uri": const(d.args[0]) if isinstance(d, ast.Call) and d.args else None})
        if isinstance(node, ast.Call):
            fn = node.func
            fname = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
            if fname == "print" and stdio and not any(k.arg == "file" for k in node.keywords):
                add(out, "S07", "error", path, node.lineno, "print() to stdout in a stdio server. stdout carries the "
                    "JSON-RPC stream, so stray prints corrupt it; log to stderr (print(..., file=sys.stderr) or "
                    "logging).")
            if fname in ("system", "popen") and isinstance(fn, ast.Attribute) and getattr(fn.value, "id", "") == "os":
                add(out, "S10", "error", path, node.lineno, f"os.{fname}() runs a shell. With model-chosen arguments "
                    "this is command injection; use subprocess with an argument list and an allow-list.")
            if fname in ("run", "call", "Popen", "check_output", "check_call") and \
                    any(k.arg == "shell" and const(k.value) is True for k in node.keywords):
                add(out, "S10", "error", path, node.lineno, "subprocess with shell=True. Pass an argument list and "
                    "validate each argument against an allow-list.")
            if fname in ("eval", "exec") and isinstance(fn, ast.Name):
                add(out, "S10", "error", path, node.lineno, f"{fname}() on server input runs arbitrary code.")
            if fname in ("execute", "executemany", "exec_driver_sql") and node.args:
                a0 = node.args[0]
                if isinstance(a0, ast.JoinedStr) or (isinstance(a0, ast.BinOp) and isinstance(a0.op, (ast.Add, ast.Mod))) \
                        or (isinstance(a0, ast.Call) and getattr(a0.func, "attr", "") == "format"):
                    add(out, "S11", "warning", path, node.lineno, "SQL built from strings. Use bound parameters, and a "
                        "read-only database role for any tool the model can call freely.")
            if fname in ("run", "uvicorn_run") or fname == "run_http":
                for k in node.keywords:
                    if k.arg == "host" and const(k.value) == "0.0.0.0" and not re.search(
                            r"(?i)auth|bearer|token_verifier|oauth|api_key_header", text):
                        add(out, "S08", "warning", path, node.lineno, "HTTP server bound to 0.0.0.0 with no auth in "
                            "this file. Bind to 127.0.0.1 for local use, or add authentication (and check Origin) "
                            "before exposing it.")


# ---------------------------------------------------------------- typescript / javascript

TS_TOOL = re.compile(r"""\.(?:tool|registerTool)\(\s*["'`]([\w.-]+)["'`]\s*,\s*(?:["'`]((?:[^"'`\\]|\\.)*)["'`]|\{)""")
TS_ADD = re.compile(r"""addTool\(\s*\{[^}]*?name:\s*["'`]([\w.-]+)["'`]""", re.S)


def ts_file(path, text, tools, out):
    stdio = "StdioServerTransport" in text or "transportType: \"stdio\"" in text or "transportType: 'stdio'" in text
    for m in TS_TOOL.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        seg = text[m.start(): m.start() + 1500]
        desc = m.group(2) or ""
        if not desc:
            dm = re.search(r"""description:\s*["'`]((?:[^"'`\\]|\\.)*)["'`]""", seg)
            desc = dm.group(1) if dm else ""
        params = re.findall(r"(\w+)\s*:\s*z\.", seg[:800])
        undoc = [p for p in params if not re.search(rf"{p}\s*:\s*z\.[^,\n]*\.describe\(", seg)]
        tools.append({"file": str(path), "line": line, "kind": "tool", "name": m.group(1), "desc": desc,
                      "params": params, "untyped": [], "undocumented": undoc, "uri": None, "body": seg,
                      "hint": "destructiveHint" in seg})
    for m in TS_ADD.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        seg = text[m.start(): m.start() + 1500]
        dm = re.search(r"""description:\s*["'`]((?:[^"'`\\]|\\.)*)["'`]""", seg)
        tools.append({"file": str(path), "line": line, "kind": "tool", "name": m.group(1),
                      "desc": dm.group(1) if dm else "", "params": re.findall(r"(\w+)\s*:\s*z\.", seg[:800]),
                      "untyped": [], "undocumented": [], "uri": None, "body": seg, "hint": "destructiveHint" in seg})
    for i, ln in enumerate(text.split("\n"), 1):
        if stdio and re.search(r"\bconsole\.log\(", ln):
            add(out, "S07", "error", path, i, "console.log in a stdio server writes to stdout and corrupts the "
                "JSON-RPC stream; use console.error.")
        if re.search(r"child_process|\bexec(Sync)?\(", ln) and "execFile" not in ln and re.search(r"\$\{|\+\s*\w", ln):
            add(out, "S10", "error", path, i, "shell command built from strings; use execFile with an argument "
                "array and an allow-list.")
        if re.search(r"""listen\([^)]*["']0\.0\.0\.0["']""", ln) and not re.search(r"(?i)auth|bearer|oauth", text):
            add(out, "S08", "warning", path, i, "HTTP server bound to 0.0.0.0 with no auth in this file.")
        if re.search(r"""\.(query|execute|raw)\(\s*`[^`]*\$\{""", ln):
            add(out, "S11", "warning", path, i, "SQL built with a template string; use bound parameters.")


# ---------------------------------------------------------------- tool-level rules


def tool_rules(tools, out, max_tools):
    real = [t for t in tools if t["kind"] == "tool"]
    for t in tools:
        f, ln, nm = t["file"], t["line"], t["name"]
        if t["kind"] == "tool":
            if not t["desc"].strip():
                add(out, "S01", "error", f, ln, f"tool '{nm}' has no description. The model picks tools by their "
                    "description; say what it does, when to use it (and when not), and what it returns.")
            elif len(t["desc"].strip()) < 40:
                add(out, "S02", "warning", f, ln, f"tool '{nm}' description is {len(t['desc'].strip())} characters. "
                    "Add when to use it and what it returns.")
            if t["untyped"]:
                add(out, "S03", "warning", f, ln, f"tool '{nm}' parameters without type hints: "
                    f"{', '.join(t['untyped'])}. Untyped parameters become loose schemas the model has to guess.")
            if t["undocumented"]:
                add(out, "S03b", "info", f, ln, f"tool '{nm}' parameters not described: {', '.join(t['undocumented'][:6])}. "
                    "Describe units, formats and allowed values (Field(description=...) / .describe()).")
            if DESTRUCTIVE.search(nm.lower()) and not t["hint"] and not any(p in ("confirm", "dry_run", "preview")
                                                                             for p in t["params"]):
                add(out, "S06", "warning", f, ln, f"tool '{nm}' looks like it changes or sends something, with no "
                    "destructiveHint annotation and no confirm/dry_run parameter. Mark it so clients can ask the "
                    "user first, and make it safe to call twice.")
            if LISTY.search(nm.lower()) and not any(re.search(r"limit|max|top|page|count", p) for p in t["params"]):
                add(out, "S13", "info", f, ln, f"tool '{nm}' returns a list with no limit or paging parameter. "
                    "Unbounded results flood the model's context; default to a small page.")
            if not re.fullmatch(r"[a-zA-Z][\w-]{0,63}", nm):
                add(out, "S15", "info", f, ln, f"tool name '{nm}' should be 1-64 letters, digits, _ or -.")
        body = t.get("body", "")
        pm = [p for p in t["params"] if re.search(r"path|file|dir|uri", p)]
        if (pm or (t["uri"] and "{" in str(t["uri"]))) and re.search(r"\bopen\(|read_text\(|readFile", body) and \
                not re.search(r"resolve\(|realpath|is_relative_to|commonpath|startswith\(|normalize|ALLOWED|allowed_",
                              body):
            add(out, "S12", "warning", f, ln, f"'{nm}' opens a path from its input with no check that it stays "
                "inside an allowed folder. Resolve it and reject anything outside the root (../, symlinks).")
    if len(real) > max_tools:
        add(out, "S04", "warning", "server", None, f"{len(real)} tools. Every tool definition is sent with every "
            f"request and more tools mean more wrong picks; aim for {max_tools} or fewer, split by job, or merge.")
    for i in range(len(real)):
        for j in range(i + 1, len(real)):
            a, b = real[i], real[j]
            wa, wb = words(a["desc"]), words(b["desc"])
            if wa and wb and len(wa & wb) / len(wa | wb) > 0.6:
                add(out, "S05", "warning", a["file"], a["line"], f"tools '{a['name']}' and '{b['name']}' have "
                    "near-identical descriptions. Merge them or say when to use each.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="+")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fail-on", choices=list(SEV), default="error")
    p.add_argument("--max-tools", type=int, default=20)
    a = p.parse_args(argv)
    files = []
    for x in a.paths:
        q = Path(x)
        if not q.exists():
            print(f"error: {x} not found", file=sys.stderr)
            return 2
        if q.is_dir():
            files += [f for f in q.rglob("*") if f.suffix in (".py", ".ts", ".js", ".mjs")
                      and not any(part in ("node_modules", ".venv", "venv", "dist", "build", "__pycache__")
                                  for part in f.parts)]
        else:
            files.append(q)
    out, tools = [], []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        secret_lines = set()
        for rx, what in SECRET:
            for m in rx.finditer(text):
                ln = text.count("\n", 0, m.start()) + 1
                if ln not in secret_lines:
                    secret_lines.add(ln)
                    add(out, "S09", "error", f, ln, f"{what} in source. Read it from the environment or a secret "
                        "store, and rotate this one.")
        if f.suffix == ".py":
            py_file(f, text, tools, out)
        else:
            ts_file(f, text, tools, out)
    tool_rules(tools, out, a.max_tools)
    out.sort(key=lambda x: (-SEV[x["severity"]], x["file"], x["line"] or 0))
    worst = max((SEV[x["severity"]] for x in out), default=-1)
    counts = {k: sum(1 for t in tools if t["kind"] == k) for k in ("tool", "resource", "prompt")}
    if a.json:
        print(json.dumps({"files": len(files), "capabilities": counts, "findings": out}, indent=2))
    else:
        print(f"files {len(files)}   tools {counts['tool']}   resources {counts['resource']}   prompts {counts['prompt']}")
        for x in out:
            loc = f"{x['file']}:{x['line']}" if x["line"] else x["file"]
            print(f"{x['rule']:4} {x['severity']:7} {loc}  {x['message']}")
        if not out:
            print("no findings")
        if not tools:
            print("no tool, resource or prompt definitions found; is this the server's source folder?")
    return 1 if worst >= SEV[a.fail_on] else 0


if __name__ == "__main__":
    sys.exit(main())
