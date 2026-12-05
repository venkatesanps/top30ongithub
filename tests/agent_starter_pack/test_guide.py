"""Checks the audited 15-agent starter pack page: all 15 agents in order, local links resolve,
and, when the source submodule is checked out, the page's numbers match setup_audit.py agents.

python3 tests/agent_starter_pack/test_guide.py   (no dependencies, no network)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/agent-starter-pack/README.md"
AUDIT = ROOT / "plugins/top30-agents/skills/agent-setup-audit/scripts/setup_audit.py"
PACK = ["ai-specialists/task-decomposition-expert", "development-team/ui-ux-designer", "development-team/frontend-developer",
        "development-team/backend-architect", "database/database-architect", "data-ai/ai-engineer",
        "ai-specialists/prompt-engineer", "expert-advisors/context-manager", "development-tools/debugger",
        "development-tools/test-engineer", "development-tools/code-reviewer", "development-tools/performance-engineer",
        "security/security-auditor", "devops-infrastructure/devops-engineer", "expert-advisors/documentation-expert"]


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    text = G.read_text()
    rows = re.findall(r"^\| (\d\d) \| ([a-z-]+) \|", text, re.M)
    check([n for _, n in rows] == [p.split("/")[1] for p in PACK], f"15 agents in the post's order ({len(rows)})")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", text):
        check((G.parent / target).exists(), f"link {target} resolves")
    check("setup_audit.py agents" in text and "MIT" in text, "names the audit command and the license")

    src = ROOT / "sources/108-claude-code-templates/cli-tool/components/agents"
    if src.is_dir():
        files = [str(src / f"{p}.md") for p in PACK]
        d = json.loads(subprocess.run([sys.executable, str(AUDIT), "agents", *files, "--json"], capture_output=True,
                                      text=True, stdin=subprocess.DEVNULL).stdout)
        check(f"{d['description_chars']:,} characters" in text, f"page states the audited total ({d['description_chars']:,})")
        pinned = {Path(f["file"]).stem for f in d["findings"] if f["check"] == "agent-model-pinned"}
        writes = {Path(f["file"]).stem for f in d["findings"] if f["check"] == "agent-reviewer-writes"}
        check(pinned == {"debugger"} and writes == {"code-reviewer"}, f"pinned model and editing reviewer match ({pinned}, {writes})")
    else:
        print("SKIP numbers: sources/108-claude-code-templates not checked out")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
