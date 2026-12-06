"""Tests for brief-and-memory (plugins/top30-agents/skills/brief-and-memory/scripts/memory_kit.py):
init writes the folder without overwriting and git-ignores the personal files, check follows
@imports and catches broken imports, budget overruns, secrets and personal files in git, and the
brief lint wants every section plus questions first.

python3 tests/brief_memory/test_memory_kit.py   (needs git; no network)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
K = ROOT / "plugins/top30-agents/skills/brief-and-memory/scripts/memory_kit.py"

GOOD_BRIEF = """# Brief: weekly status email
## Goal
Send the team this week's status.
## Context
Notes are in notes/week.md; readers are on phones.
## Done looks like
A draft in out/status.md under 250 words, ending with a Next week line.
## Avoid
- Don't estimate numbers.
## Check your work
Run `wc -w out/status.md` and confirm every number appears in notes/week.md.
## Before you start
Ask me up to five questions about anything unclear, then wait for my answers.
"""


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(K), *map(str, args)], capture_output=True, text=True, cwd=cwd,
                          stdin=subprocess.DEVNULL, timeout=60)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "proj"
        repo.mkdir()
        git(repo, "init", "-q")
        r = run("init", repo)
        made = {p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git/" not in p.as_posix()}
        check({"AGENTS.md", "CLAUDE.md", "memory/me.md", "memory/voice.md", "briefs/TEMPLATE.md", ".gitignore"} <= made,
              "init writes the memory folder and brief template")
        claude = (repo / "CLAUDE.md").read_text()
        check("@AGENTS.md" in claude and "@memory/me.md" in claude and "@memory/voice.md" in claude,
              "CLAUDE.md pulls the other files in with @imports")
        gi = (repo / ".gitignore").read_text()
        check("memory/me.md" in gi and "memory/voice.md" in gi, "personal files are git-ignored")
        (repo / "AGENTS.md").write_text("# mine\n")
        r = run("init", repo)
        check((repo / "AGENTS.md").read_text() == "# mine\n" and "kept     AGENTS.md" in r.stdout, "init never overwrites")
        check((repo / ".gitignore").read_text().count("memory/me.md") == 1, "init doesn't duplicate .gitignore lines")

        r = run("check", repo)
        check(r.returncode == 0 and "unfilled placeholder" in r.stdout and "always loaded" in r.stdout,
              "check passes a fresh folder, warning about placeholders")
        check("memory/me.md" in r.stdout and "AGENTS.md" in r.stdout, "check lists every imported file")

        (repo / "CLAUDE.md").write_text(claude + "@docs/missing.md\nPing @alice about it.\n")
        r = run("check", repo)
        check(r.returncode == 1 and "@docs/missing.md doesn't exist" in r.stdout and "alice" not in r.stdout,
              "a broken @import is an error; an @mention isn't")
        (repo / "CLAUDE.md").write_text(claude)

        (repo / "memory/voice.md").write_text("token = abcdefghijklmnop\n")
        r = run("check", repo)
        check(r.returncode == 1 and "looks like a secret" in r.stdout, "a secret in memory is an error")
        (repo / "memory/voice.md").write_text("Plain and short.\n")

        (repo / "AGENTS.md").write_text("word " * 2000)
        r = run("check", repo, "--budget", "1000")
        check("over the 1,000 budget" in r.stdout and "keep each file under a page" in r.stdout,
              "check warns when always-loaded text is over budget")
        (repo / "AGENTS.md").write_text("# mine\n")

        (repo / ".gitignore").write_text("memory/voice.md\n")
        r = run("check", repo)
        check(r.returncode == 1 and "memory/me.md isn't git-ignored" in r.stdout, "an un-ignored personal file is an error")
        git(repo, "add", "-f", "memory/me.md")
        (repo / ".gitignore").write_text("memory/me.md\nmemory/voice.md\n")
        r = run("check", repo)
        check(r.returncode == 1 and "memory/me.md is committed to git" in r.stdout and "git rm --cached" in r.stdout,
              "a committed personal file is an error with the fix")

        home = Path(td) / "home"
        r = subprocess.run([sys.executable, str(K), "init", "~/.claude"], capture_output=True, text=True,
                           env={"HOME": str(home), "PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL)
        hc = home / ".claude"
        check(r.returncode == 0 and not (hc / "AGENTS.md").exists() and "@AGENTS.md" not in (hc / "CLAUDE.md").read_text()
              and (hc / "memory/me.md").exists(), "init ~/.claude makes personal memory without a project AGENTS.md")

        b = Path(td) / "b.md"
        r = run("new-brief", b)
        check(b.exists() and run("new-brief", b).returncode == 2, "new-brief writes the template once")
        r = run("brief", b)
        check(r.returncode == 1 and r.stdout.count("empty or still a placeholder") == 5, "an unfilled brief fails on all five sections")
        b.write_text(GOOD_BRIEF)
        r = run("brief", b)
        check(r.returncode == 0 and "0 errors, 0 warnings" in r.stdout, "a complete brief passes clean")
        b.write_text(GOOD_BRIEF.replace("Ask me up to five questions about anything unclear, then wait for my answers.", "Go."))
        r = run("brief", b)
        check(r.returncode == 1 and "questions first" in r.stdout, "a brief that doesn't ask for questions first fails")
        b.write_text(GOOD_BRIEF.replace("A draft in out/status.md under 250 words, ending with a Next week line.",
                                        "A good draft, done properly etc").replace("## Avoid\n- Don't estimate numbers.\n", ""))
        r = run("brief", b)
        check("no 'avoid' section" in r.stdout and "nothing checkable" in r.stdout and "vague word 'properly'" in r.stdout,
              "brief lint catches a missing section, an uncheckable done and vague words")

    for skill in ("skill-evals", "brief-and-memory"):
        text = (ROOT / f"plugins/top30-agents/skills/{skill}/SKILL.md").read_text()
        desc = text.split("description: ", 1)[1].split("\n", 1)[0]
        check(len(desc) <= 1024 and "Use when" in desc, f"{skill} description is under 1,024 characters and says when")
        zf = ROOT / f"plugins/top30-agents/claude-ai/{skill}.zip"
        check(zf.exists(), f"{skill} has a Claude app zip")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
