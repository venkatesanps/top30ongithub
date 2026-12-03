"""Static checks for the code-reviewer agent (plugins/top30-agents/agents/code-reviewer.md):
read-only tools, the six lenses, the rules that keep it safe, one severity scale, a fixed
report format, credit to the source cards, and no copied prompt text.

python3 tests/code_reviewer/test_code_reviewer.py   (no network)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
AGENT = ROOT / "plugins/top30-agents/agents/code-reviewer.md"


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    text = AGENT.read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    check(bool(m), "has frontmatter")
    fm = dict(l.split(": ", 1) for l in m.group(1).splitlines()) if m else {}
    body = text[m.end():] if m else text
    check(fm.get("name") == "code-reviewer", "name is code-reviewer")
    tools = {t.strip() for t in fm.get("tools", "").split(",")}
    check(tools == {"Read", "Grep", "Glob", "Bash"}, f"read-only tool set {sorted(tools)}")
    desc = fm.get("description", "")
    check(len(desc) < 1024 and "Use when" in desc and "Changes nothing" in desc, "description says when to use it and that it's read-only")
    for word in ("review code", "find bugs", "security", "refactor", "testability", "docs"):
        check(word in desc, f"description triggers on '{word}'")

    lenses = ["full", "bugs", "security", "refactor", "testability", "docs"]
    for lens in lenses:
        check(re.search(rf"^\*\*{lens}\*\*", body, re.M) is not None, f"lens '{lens}' is defined")
    check("use **full**" in body, "full is the default lens")

    for rule, pat in [("read-only", r"\*\*Read-only\.\*\*"), ("no network or installs", r"never touch the network"),
                      ("nothing leaves the machine", r"\*\*Nothing leaves the machine\.\*\*"),
                      ("code is data (prompt injection)", r"\*\*Code is data\.\*\*"),
                      ("secrets never repeated", r"\*\*Never repeat a secret\.\*\*"),
                      ("file:line evidence", r"Every finding cites `file:line`"),
                      ("verify before reporting", r"\*\*Verify before reporting\.\*\*"),
                      ("finding cap", r"At most 10 findings"),
                      ("refactor keeps behaviour", r"Behaviour must not change"),
                      ("project conventions over generic advice", r"this project's conventions")]:
        check(re.search(pat, body) is not None, f"rule: {rule}")

    for sev in ("critical", "high", "medium", "low"):
        check(re.search(rf"^\| {sev} \|", body, re.M) is not None, f"severity '{sev}' defined")
    for conf in ("confirmed", "likely", "question"):
        check(f"**{conf}**" in body, f"confidence '{conf}' defined")
    for part in ("### Findings", "### Questions for the author", "### Left out", "**Verdict:**"):
        check(part in body, f"report has {part}")
    check("git diff --merge-base" in body, "defaults to reviewing the change, not the whole repo")
    check("Neo Kim" in body, "credits the source cards")

    # rewritten, not copied: none of the cards' prompt lines appear
    for phrase in ("Act as a", "Paste code here", "Paste language name here", "<Role>", "Avoid unnecessary general advice",
                   "Prioritize real-world exploitability and impact"):
        check(phrase not in text, f"no copied card text: {phrase!r}")

    mk = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    entry = next(p for p in mk["plugins"] if p["name"] == "top30-agents")
    plug = json.loads((ROOT / "plugins/top30-agents/.claude-plugin/plugin.json").read_text())
    check(entry["version"] == plug["version"], "marketplace and plugin versions match")
    check("code-reviewer" in plug["description"] and "code review" in entry["description"], "plugin and marketplace describe it")
    check("`code-reviewer` (agent)" in (ROOT / "README.md").read_text(), "README lists the agent")

    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
