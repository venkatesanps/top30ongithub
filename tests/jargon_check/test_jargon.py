#!/usr/bin/env python3
"""jargon-check: every rule's examples behave, the terms file is complete and its links resolve,
the CLI skips code, opted-out and negated lines, exit codes follow --fail-on, define finds
aliases and near misses, and the repo's own docs come out clean.

python3 tests/jargon_check/test_jargon.py   (no dependencies, no network)
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/top30-aieng/skills/jargon-check"
sys.path.insert(0, str(SKILL / "scripts"))
import jargon  # noqa: E402

FAIL = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def run(*args, stdin=None):
    out = io.StringIO()
    old_in = sys.stdin
    if stdin is not None:
        sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = jargon.main(list(args))
    finally:
        sys.stdin = old_in
    return code, out.getvalue()


def main():
    terms, rules = jargon.load()
    ids = [t["id"] for t in terms["terms"]]
    groups = {g["id"] for g in terms["groups"]}
    ok(len(ids) == 58 and len(set(ids)) == 58, f"58 unique terms ({len(ids)})")
    ok(len(groups) == 11, "eleven groups")
    for g in groups:
        n = sum(t["group"] == g for t in terms["terms"])
        ok(n == (8 if g == "builders" else 5), f"group {g} has {n} terms")
    for t in terms["terms"]:
        ok(t["group"] in groups and t["plain"].strip().endswith("."), f"{t['id']}: group and a full-sentence definition")
        if t.get("use"):
            ok((ROOT / t["use"]).exists(), f"{t['id']}: use link {t['use']} exists")
        if t.get("source"):
            ok(t["source"].startswith("https://"), f"{t['id']}: source is a link")
    names = {}
    for t in terms["terms"]:
        for n in [t["term"].lower(), *[a.lower() for a in t.get("aliases", [])]]:
            ok(names.setdefault(n, t["id"]) == t["id"], f"name {n!r} points to one term only")

    ok(len(rules) >= 20, f"at least 20 rules ({len(rules)})")
    for r in rules:
        ok(r["term"] in ids, f"rule {r['id']} links a real term")
        ok(r["severity"] in ("wrong", "check"), f"rule {r['id']} has a known severity")
        ok(len(r.get("flag", [])) >= 1 and len(r.get("ok", [])) >= 1, f"rule {r['id']} has examples both ways")
        for s in r["flag"]:
            ok(r["id"] in [f["id"] for f in jargon.check_text(s, rules)], f"{r['id']} flags: {s}")
        for s in r["ok"]:
            hits = [f["id"] for f in jargon.check_text(s, rules)]
            ok(not hits, f"{r['id']} leaves alone: {s} {hits}")

    text = ("Intro line.\n```\ntemperature 0 stops hallucinations\n```\n"
            "Inline `MCP is secure` is code.\nMCP is secure. <!-- jargon-ok -->\n"
            "Don't call it hallucination-free.\nWe use an open-source model.\n"
            "Set temperature to 0 so it stops hallucinating.\n")
    found = jargon.check_text(text, rules)
    ok([f["line"] for f in found] == [8, 9], f"code, inline code, jargon-ok and negated lines skipped ({[f['line'] for f in found]})")
    ok(found[1]["severity"] == "wrong" and found[1]["col"] == 5, "line, column and severity reported")
    q = 'Avoid wording like "MCP is secure" in the deck.\nThe slide says \u201cRAG eliminates hallucinations\u201d.\n'
    ok(not jargon.check_text(q, rules), "double-quoted examples are skipped")
    ok([f["id"] for f in jargon.check_text(q, rules, quotes=True)] == ["mcp-safe", "rag-cures", "no-hallucination"],
       "quotes=True checks quoted text too")
    ok(jargon.check_text("Use `jargon-ok` lines. MCP is secure.", rules), "jargon-ok inside code doesn't opt the line out")
    ok(jargon.check_text("Low temperature doesn't stop made-up numbers.", rules) == [], "a claim denied inside the match is skipped")
    html = "<p>Our assistant is <b>hallucination-free</b>.</p><pre>MCP is secure</pre>"
    ok([f["id"] for f in jargon.check_text(html, rules, is_html=True)] == ["no-hallucination"], "HTML tags stripped, <pre> skipped")

    code, out = run("check", "-", stdin="We use an open-source model.\n")
    ok(code == 0 and "[check] open-source-weights" in out, "a 'check' finding passes by default")
    code, _ = run("check", "-", "--fail-on", "check", stdin="We use an open-source model.\n")
    ok(code == 1, "--fail-on check fails on it")
    code, _ = run("check", "-", stdin="RAG eliminates hallucinations.\n")
    ok(code == 1, "a 'wrong' finding fails by default")
    code, _ = run("check", "-", "--fail-on", "never", stdin="RAG eliminates hallucinations.\n")
    ok(code == 0, "--fail-on never always passes")
    code, out = run("check", "-", "--json", stdin="MoE models use less GPU memory.\n")
    data = json.loads(out)
    ok(code == 1 and data[0]["id"] == "moe-memory" and data[0]["file"] == "-", "--json lists findings")
    code, out = run("check", "-", "--include-quotes", stdin='They told us "MCP is secure".\n')
    ok(code == 1 and "mcp-safe" in out, "--include-quotes on the command line")
    code, out = run("check", "-", stdin="Nothing to see here.\n")
    ok(code == 0 and "no misused AI terms" in out, "clean text says so")
    code, _ = run("check", str(ROOT / "no-such-file.md"))
    ok(code == 2, "a missing file is a usage error")

    code, out = run("define", "moe")
    ok(code == 0 and out.startswith("Mixture of experts:") and "Watch:" in out, "define finds an alias")
    code, out = run("define", "Context", "Window")
    ok(code == 0 and "Use it: plugins/top30-aieng/skills/context-audit/" in out, "define is case-insensitive and shows the link")
    code, out = run("define", "temprature")
    ok(code == 1 and "Did you mean: Temperature" in out, "define suggests a near miss")
    code, out = run("list")
    ok(out.count("\n") == 11 and "Eight more for builders:" in out, "list shows every group")
    code, out = run("glossary", "--base", "../../")
    ok(out.count("- **") == 58 and "](../../plugins/top30-aieng/skills/rag-eval/)" in out, "glossary renders 58 terms with links")

    docs = subprocess.run(["git", "ls-files", "guide/*.md", "plugins/*/SKILL.md", "playbooks/*.md", "README.md"],
                          cwd=ROOT, capture_output=True, text=True).stdout.split()
    with contextlib.chdir(ROOT) if hasattr(contextlib, "chdir") else contextlib.nullcontext():
        code, out = run("check", "--fail-on", "check", *[str(ROOT / d) for d in docs])
    ok(code == 0, "the repo's own docs pass: " + out.strip().splitlines()[-1][:120])

    skill = (SKILL / "SKILL.md").read_text()
    ok(skill.startswith("---\nname: jargon-check\n"), "SKILL.md names itself")
    ok(not re.search(r"\b(?:requests|urllib|socket|http\.client)\b", (SKILL / "scripts/jargon.py").read_text()),
       "the script imports nothing that reaches the network")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "draft.md"
        p.write_text("Fine-tuning the model with the latest policies is the plan.\n")
        r = subprocess.run([sys.executable, str(SKILL / "scripts/jargon.py"), "check", str(p)], capture_output=True, text=True)
        ok(r.returncode == 0 and "fine-tune-facts" in r.stdout, "runs as a command")
    print(f"\n{len(FAIL)} failure(s)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
