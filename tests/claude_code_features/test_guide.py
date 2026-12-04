"""Checks the 40 Claude Code features guide: 40 numbered features in 8 chapters, every docs link
is a full code.claude.com URL to a page that was in the docs index when checked (December 2026),
the deck lints and its rendered files are current, and which-command carries the new rows.

python3 tests/claude_code_features/test_guide.py   (no dependencies, no network)
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
G = ROOT / "guide/claude-code-features"
FC = ROOT / "plugins/top30-learn/skills/flashcards/scripts/flashcards.py"
# Pages found in https://code.claude.com/docs/llms.txt on 3 December 2026.
VERIFIED = {
    "how-claude-code-works", "memory", "permission-modes", "checkpointing", "sessions", "context-window",
    "prompt-caching", "model-config", "fast-mode", "advisor", "skills", "hooks-guide", "mcp", "sub-agents",
    "plugins/overview", "worktrees", "agent-view", "agent-teams", "workflows", "cross-session-messaging",
    "headless", "scheduled-tasks", "routines", "goal", "channels", "code-review-local", "code-review",
    "ultrareview", "ship-command", "github-actions", "security-guidance", "remote-control",
    "claude-code-on-the-web", "desktop", "vs-code", "chrome", "permissions", "sandboxing", "statusline",
    "output-styles", "best-practices",
}


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    readme = (G / "README.md").read_text()
    rows = re.findall(r"^\| (\d\d) \| \[([^\]]+)\]\((https://[^)]+)\)", readme, re.M)
    check([int(n) for n, _, _ in rows] == list(range(1, 41)), f"features 01-40 in order ({len(rows)} rows)")
    check(len(re.findall(r"^## \d\. ", readme, re.M)) == 8, "eight chapters")
    links = re.findall(r"\]\((https://code\.claude\.com/docs/en/[^)#]+)\)", readme)
    slugs = {l.split("/docs/en/", 1)[1] for l in links}
    check(slugs <= VERIFIED, f"every docs link is a verified page {sorted(slugs - VERIFIED)}")
    check("…" not in readme, "no shortened links")
    check(readme.count("◇") >= 7 and "agent-view) ◇" in readme, "preview markers, including agent view")
    check("/code-review ultra" in readme and "security-guidance plugin" in readme and "formerly routines" in readme,
          "corrections: ultrareview, security plugin, routines")
    for target in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", readme):
        check((G / target).exists(), f"README link {target} resolves")

    r = subprocess.run([sys.executable, str(FC), "lint", str(G / "deck.json")], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    check(r.returncode == 0 and "40 cards, 0 errors, 0 warnings" in r.stdout and "40 cards" in readme, "deck: 40 cards, lints clean")
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable, str(FC), "render", str(G / "deck.json"), "-o", td, "--formats", "anki,print,study,md"],
                       capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        for f in sorted(Path(td).iterdir()):
            have = G / "flashcards" / f.name
            check(have.exists() and have.read_bytes() == f.read_bytes(), f"flashcards/{f.name} is current")

    wc = (ROOT / "plugins/top30-agents/skills/which-command/SKILL.md").read_text()
    for cmd in ("`/ship`", "`/fast`", "`claude agents`", "--channels", "--teleport", "dynamic workflow", "`--fix`"):
        check(cmd in wc, f"which-command covers {cmd}")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
