#!/usr/bin/env python3
"""brief-and-memory: a memory folder so sessions stop starting from zero, and briefs that read like
a new hire's first assignment.

  memory_kit.py init DIR [--full]   write AGENTS.md, CLAUDE.md, memory/me.md, memory/voice.md,
                                    briefs/TEMPLATE.md and .gitignore lines (never overwrites);
                                    --full adds facts, decisions, inbox, taste, people/ and
                                    projects/, read on demand rather than loaded every session
  memory_kit.py check DIR           always-loaded size and length, broken @imports, personal
                                    files in git, secrets and unfilled placeholders
  memory_kit.py interview [--out FILE]
                                    print the prompt that has the agent interview you to fill
                                    the memory files
  memory_kit.py brief FILE          lint a brief: goal, context, done, avoid, check, questions first
  memory_kit.py new-brief FILE      copy the brief template to FILE

DIR is a project folder (AGENTS.md and CLAUDE.md shared with the team; me.md and voice.md
git-ignored), or ~/.claude for personal memory that every project loads. Standard library only,
nothing leaves the machine.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

TEMPLATES = {
    "AGENTS.md": """# AGENTS.md

Read by Codex, Cursor and most other agents; Claude Code reads it through CLAUDE.md's `@AGENTS.md`.
Only what a linter, type or test can't enforce goes here. If a rule can be checked by a tool,
make it a check and delete the line.

## What this is
<one or two sentences: what the project does and who uses it>

## Commands
- Test: `<command>`
- Lint: `<command>`
- Run: `<command>`

## Judgment calls the checks can't make
- <e.g. "Prefer a slower query that's easy to read; this runs nightly, not per request.">

## Where things live
- <folder>: <what's in it>
""",
    "CLAUDE.md": """# CLAUDE.md

@AGENTS.md
@memory/me.md
@memory/voice.md
""",
    "memory/me.md": """# Me

Who I am and how I work, so I don't repeat it every session. Keep it under a page.
Git-ignored: it never goes to a shared or public repo.

## Role
<what you do, in one line>

## What I work on
<the two or three areas that most requests touch>

## How I want answers
- <e.g. "Lead with the answer, then the reason.">

## Never
- <e.g. "Never estimate a number; say you don't know, because people forward these.">
""",
    "memory/voice.md": """# Voice

How I write, for anything sent in my name. Git-ignored.

## Tone
<e.g. "plain, short sentences, no exclamation marks">

## Words I use and avoid
- Use: <words>
- Avoid: <words>

## A paragraph I wrote
<paste one real paragraph you're happy with; one example beats ten adjectives>
""",
    "briefs/TEMPLATE.md": """# Brief: <task in a few words>

## Goal
<the outcome, in one sentence: what changes for whom>

## Context
<what a smart new hire wouldn't know: background, where the inputs are, who it's for>

## Done looks like
<something checkable: a file, a passing command, a count, a decision with its reason>

## Avoid
- <what not to touch, assume or send>

## Check your work
<the command, comparison or review that proves it's done, and what to report if it fails>

## Before you start
Ask me up to five questions about anything unclear, then wait for my answers before doing the work.
""",
}
FULL = {
    "memory/facts.md": """# Facts

Things that are true about my work and that the agent keeps getting wrong or asking again:
names of systems, numbers that matter, where things live. One line each, dated, newest first.
Read on demand: not @imported, so it costs nothing until it's opened.

- <YYYY-MM-DD> <fact> (source: <where you checked it>)
""",
    "memory/decisions.md": """# Decisions

What was decided, why, and when to look again, so settled questions stay settled.
Newest first. Read on demand.

| Date | Decision | Why | Revisit when |
|---|---|---|---|
| <YYYY-MM-DD> | <what we chose> | <the reason, in one line> | <the event that would reopen it> |
""",
    "memory/inbox.md": """# Inbox

Drop anything here without deciding where it goes. Once a week, ask the agent to sort each
line into facts, decisions, taste, people/ or projects/, or delete it, and empty this file.

- <YYYY-MM-DD> <note>
""",
    "memory/taste.md": """# Taste

When I pick one of several versions, the reason the others lost goes here. Rules about what
good looks like are worth more than adjectives. Read on demand, before drafting for me.

- <YYYY-MM-DD> picked <which> over <which>, because <the reason>
""",
    "memory/people/README.md": """# People

One file per person I work with, named like `first-last.md`: their role, how they like to
receive work, and what we're doing together. Work context only: no health, family, money or
other private details, and nothing they'd mind reading.
""",
    "memory/projects/README.md": """# Projects

One file per active project, named like `project-name.md`: the goal, current status in one
line, who's involved, and links to its decisions. Move finished ones to `done/`.
""",
}
MAP_HEADER = "## Where to look (read on demand)"
PERSONAL = ("memory/me.md", "memory/voice.md", "memory/facts.md", "memory/decisions.md", "memory/inbox.md",
            "memory/taste.md", "memory/people", "memory/projects")
ON_DEMAND = tuple(p for p in PERSONAL if p not in ("memory/me.md", "memory/voice.md"))
INTERVIEW = """Interview me so you can fill my memory files. Rules:

1. Ask one question at a time, at most 25 in all, and wait for each answer. I may answer by
   voice, so expect rambling and pull out what matters.
2. Cover, in this order: my role and what a good week looks like; the two or three things most
   requests touch; the people I work with most and how each likes to receive work; how I want
   answers (length, format, what to skip); what you must never do or send without asking; and
   what good work looks like to me, with one example I liked and one I didn't.
3. Then ask me to paste about 20 messages or emails I've sent. Before I paste them I'll remove
   names, addresses, phone numbers and account numbers; remind me to. Use them only to describe
   how I write.
4. Don't guess. If an answer is vague, ask a follow-up instead of filling the gap yourself.
5. When you're done, show me drafts, not saved files: {me} (under a page), {voice} (tone,
   words I use and avoid, one real paragraph), {facts} (one dated line per fact), and a file per
   person in {people}. Leave out anything sensitive about other people.
6. Finish with: what you learned, what you're still unsure of, and the three questions you'd
   ask next time. I'll correct the drafts, then you save them.
"""
PLACEHOLDER = re.compile(r"<[^<>\n]{3,120}>")
SECRET = re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*\S{6,}|sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}")
BRIEF_SECTIONS = {"goal": r"goal", "context": r"context", "done": r"done", "avoid": r"avoid|don't|do not",
                  "check": r"check|verify"}


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def memory_map(home_claude):
    pre = "~/.claude/" if home_claude else ""
    rows = [("facts.md", "before stating a fact about my work"), ("decisions.md", "before reopening a settled question"),
            ("taste.md", "before drafting anything for me"), ("people/", "when a person is named"),
            ("projects/", "when a project is named"), ("inbox.md", "when I ask you to sort my notes")]
    return MAP_HEADER + "\n" + "\n".join(f"- `{pre}memory/{f}`: {when}" for f, when in rows) + "\n"


def cmd_init(a):
    root = Path(os.path.expanduser(a.dir)).resolve()
    root.mkdir(parents=True, exist_ok=True)
    home_claude = root == Path(os.path.expanduser("~/.claude")).resolve()
    templates = dict(TEMPLATES)
    if a.full:
        templates["memory/me.md"] = templates["memory/me.md"] + "\n" + memory_map(home_claude)
        templates.update(FULL)
    for rel, text in templates.items():
        if home_claude and rel == "AGENTS.md":
            continue  # personal memory: no project AGENTS.md
        if home_claude and rel == "CLAUDE.md":
            text = text.replace("@AGENTS.md\n", "")
        p = root / rel
        if p.exists():
            print(f"kept     {rel} (exists)")
            if rel == "CLAUDE.md":
                want = [l for l in text.splitlines() if l.startswith("@")]
                have = p.read_text()
                missing = [l for l in want if l not in have]
                if missing:
                    print("         add these lines to it yourself: " + "  ".join(missing))
            if rel == "memory/me.md" and a.full and MAP_HEADER not in p.read_text():
                print("         add this section to it yourself, so the agent knows where to look:\n"
                      + "\n".join("           " + l for l in memory_map(home_claude).splitlines()))
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        print(f"wrote    {rel}")
    gi = root / ".gitignore"
    lines = gi.read_text().splitlines() if gi.exists() else []
    wanted = [x for x in PERSONAL if (root / x).exists()]
    add = [x + ("/" if (root / x).is_dir() else "") for x in wanted
           if x not in lines and x + "/" not in lines]
    if add and not home_claude:
        gi.write_text("\n".join(lines + ["# personal memory: never commit"] + add) + "\n")
        print(f"updated  .gitignore (+{', '.join(add)})")
    print(f"\nNext: fill the <...> placeholders (`memory_kit.py interview` has the agent ask you), keep each file "
          f"under a page, then `memory_kit.py check {a.dir}`.")


def resolve_imports(path, seen, missing):
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        if in_fence:
            continue
        for m in re.finditer(r"(?:^|\s)@([~\w./-]+)", line):
            ref = m.group(1).rstrip(".,)")
            if "/" not in ref and "." not in ref:
                continue  # an @mention, not a file
            p = Path(os.path.expanduser(ref))
            p = (p if p.is_absolute() else path.parent / p).resolve()
            if p in seen:
                continue
            if not p.is_file():
                missing.append((path, ref))
                continue
            seen.append(p)
            resolve_imports(p, seen, missing)


def git_root(path):
    r = subprocess.run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else None


def cmd_check(a):
    root = Path(os.path.expanduser(a.dir)).resolve()
    claude = root / "CLAUDE.md"
    errors, warns = [], []
    if not claude.is_file():
        die(f"no CLAUDE.md in {root}: run `memory_kit.py init {a.dir}` first")
    loaded, missing = [claude.resolve()], []
    resolve_imports(claude, loaded, missing)
    for src, ref in missing:
        errors.append(f"{src.name}: @{ref} doesn't exist, so it silently loads nothing")
    total = 0
    print("always loaded, every session:")
    for p in loaded:
        n = p.stat().st_size
        total += n
        label = p.relative_to(root).as_posix() if p.is_relative_to(root) else str(p)
        print(f"  {n:>7,} bytes  ~{n // 4:>5,} tokens  {label}")
        text = p.read_text(errors="ignore")
        holes = PLACEHOLDER.findall(text)
        if holes:
            warns.append(f"{label}: {len(holes)} unfilled placeholder(s), e.g. {holes[0]}")
        for i, line in enumerate(text.splitlines(), 1):
            if SECRET.search(line):
                errors.append(f"{label}:{i}: looks like a secret; memory files are read by every session and tool")
        if n // 4 > a.file_budget:
            warns.append(f"{label}: ~{n // 4:,} tokens; keep each file under a page (~{a.file_budget:,} tokens)")
        lines = len(text.splitlines())
        if lines > a.max_lines:
            warns.append(f"{label}: {lines} lines; keep it to one tight page (under {a.max_lines}). Context files make "
                         "agents do more work on every task: cut what a check can enforce or the code already says")
        if any(label.endswith(x) or f"/{x}/" in f"/{label}" for x in ON_DEMAND):
            warns.append(f"{label} is @imported, so it loads every session; point to it by path in me.md instead")
    print(f"  total ~{total // 4:,} tokens")
    on_demand = []
    for rel in ON_DEMAND:
        p = root / rel
        files = sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else ([p] if p.is_file() else [])
        on_demand += [f.resolve() for f in files if f.resolve() not in loaded]
    if on_demand:
        print("read on demand (costs nothing until opened):")
        for f in on_demand:
            label = f.relative_to(root).as_posix()
            print(f"  {f.stat().st_size:>7,} bytes  ~{f.stat().st_size // 4:>5,} tokens  {label}")
            for i, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
                if SECRET.search(line):
                    errors.append(f"{label}:{i}: looks like a secret; memory files are read by every session and tool")
    if total // 4 > a.budget:
        warns.append(f"always-loaded total ~{total // 4:,} tokens is over the {a.budget:,} budget: move rules a "
                     "check can enforce into lints or tests, and detail into skills that load on demand")
    repo = git_root(root)
    if repo:
        for rel in PERSONAL:
            p = root / rel
            if not p.exists():
                continue
            tracked = bool(subprocess.run(["git", "-C", str(repo), "ls-files", "--", str(p)],
                                          capture_output=True, text=True).stdout.strip())
            probe = next((f for f in sorted(p.rglob("*")) if f.is_file()), p) if p.is_dir() else p
            ignored = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", str(probe)]).returncode == 0
            if tracked:
                errors.append(f"{rel} is committed to git: `git rm --cached {rel}` and add it to .gitignore")
            elif not ignored:
                errors.append(f"{rel} isn't git-ignored: add it to .gitignore before your next commit")
    for w in warns:
        print("warn ", w)
    for e in errors:
        print("error", e)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


def lint_brief(text):
    errors, warns = [], []
    heads = [h.lower() for h in re.findall(r"^#{1,4}\s+(.+)$", text, re.M)]
    sections = {}
    for name, pat in BRIEF_SECTIONS.items():
        idx = next((i for i, h in enumerate(heads) if re.search(pat, h)), None)
        if idx is None:
            errors.append(f"no '{name}' section")
            continue
        body = re.split(r"^#{1,4}\s+.+$", text, flags=re.M)[idx + 1].strip()
        sections[name] = body
        if not body or PLACEHOLDER.fullmatch(body.strip("- ").strip()):
            errors.append(f"'{name}' section is empty or still a placeholder")
    if not re.search(r"(?i)\bask (me )?(up to \w+ )?(clarifying )?questions?\b|questions (first|before)", text):
        errors.append("doesn't ask for questions first: add 'Ask me up to five questions ..., then wait'")
    done = sections.get("done", "")
    if done and not re.search(r"`[^`]+`|\d|\.\w{2,4}\b|\bpass(es|ing)?\b|\bexits? 0\b", done):
        warns.append("'done' has nothing checkable (a command, number, file or pass condition)")
    goal = sections.get("goal", "")
    if goal and len(re.findall(r"[.!?](\s|$)", goal)) > 3:
        warns.append("'goal' runs past three sentences; one outcome is easier to hit")
    for word in ("asap", "etc", "and so on", "as needed", "properly", "nice"):
        if re.search(rf"(?i)\b{re.escape(word)}\b", text):
            warns.append(f"vague word '{word}': say what you mean")
    return errors, warns


def cmd_brief(a):
    p = Path(a.file)
    if not p.is_file():
        die(f"no such file {p}")
    errors, warns = lint_brief(p.read_text())
    for e in errors:
        print("error", e)
    for w in warns:
        print("warn ", w)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


def cmd_new_brief(a):
    p = Path(a.file)
    if p.exists():
        die(f"{p} exists; not overwriting")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(TEMPLATES["briefs/TEMPLATE.md"])
    print(f"wrote {p}: fill each section, then `memory_kit.py brief {p}`")


def cmd_interview(a):
    text = INTERVIEW.format(me="memory/me.md", voice="memory/voice.md", facts="memory/facts.md",
                            people="memory/people/")
    if a.out:
        p = Path(a.out)
        if p.exists():
            die(f"{p} exists; not overwriting")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        print(f"wrote {p}: paste it into a new chat with the agent")
    else:
        print(text, end="")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("dir")
    s.add_argument("--full", action="store_true", help="also facts, decisions, inbox, taste, people/ and projects/")
    s.set_defaults(fn=cmd_init)
    s = sub.add_parser("check"); s.add_argument("dir")
    s.add_argument("--budget", type=int, default=2000, help="always-loaded tokens before a warning (default 2,000)")
    s.add_argument("--file-budget", type=int, default=750, help="tokens per file before a warning (~a page)")
    s.add_argument("--max-lines", type=int, default=100, help="lines per always-loaded file before a warning")
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("brief"); s.add_argument("file"); s.set_defaults(fn=cmd_brief)
    s = sub.add_parser("new-brief"); s.add_argument("file"); s.set_defaults(fn=cmd_new_brief)
    s = sub.add_parser("interview"); s.add_argument("--out"); s.set_defaults(fn=cmd_interview)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
