---
name: brief-and-memory
description: Set up the two things that stop agent sessions starting from zero - a memory folder of plain files (AGENTS.md for the project, me.md for who you are, voice.md for how you write, pulled into Claude Code through CLAUDE.md @imports) and one-page briefs written like a new hire's first assignment (goal, context, what done looks like, what to avoid, how to check, and ask questions first). Checks the always-loaded token cost, broken @imports, personal files committed to git, secrets and unfilled placeholders, and lints briefs. Use when starting a memory folder, writing a brief for an agent, asking why Claude keeps forgetting context, or setting up AGENTS.md or CLAUDE.md.
---

# Brief and memory

Two habits do most of the work: tell the agent who you are once, in files it reads every session,
and hand it each task the way you'd brief a capable new hire. `scripts/memory_kit.py` writes the
files, checks them and lints briefs. Standard library only; nothing leaves the machine.

```bash
K=plugins/top30-agents/skills/brief-and-memory/scripts/memory_kit.py   # or wherever it's installed
```

Claude Code reads **CLAUDE.md**, not AGENTS.md or me.md, so the CLAUDE.md written here is just
`@AGENTS.md`, `@memory/me.md` and `@memory/voice.md`. Other agents read AGENTS.md directly.
Everything it pulls in loads in every session, so every line costs tokens on every request.

## 1. Create the folder

```bash
python3 $K init .            # a project: AGENTS.md shared, me.md and voice.md git-ignored
python3 $K init ~/.claude    # personal memory every project loads (no AGENTS.md)
```

It never overwrites a file; for an existing CLAUDE.md it prints the import lines to add. Check the
output lists `.gitignore` updated for a project folder: me.md and voice.md hold personal details
and must never reach a shared or public repo. Put personal files in `~/.claude` when in doubt.

## 2. Fill it from the user, not from guesses

Ask the user for each `<...>` placeholder; don't invent their role, opinions or voice. For
voice.md ask for one real paragraph they're happy with. For AGENTS.md keep only judgment calls a
check can't make: if a rule can be enforced by a linter, type or test, write that check instead
and leave the line out. Confirm each file fits on a page.

## 3. Check it

```bash
python3 $K check .
```

Expect 0 errors. It reports the tokens loaded every session (warning over 2,000, or ~750 per
file), `@imports` that point nowhere, personal files that are committed or not git-ignored,
anything that looks like a secret, and placeholders still unfilled.

## 4. Brief each task

```bash
python3 $K new-brief briefs/weekly-status.md
python3 $K brief briefs/weekly-status.md
```

A brief has: **Goal** (one outcome), **Context** (what a new hire wouldn't know), **Done looks
like** (something checkable: a file, a passing command, a count), **Avoid**, **Check your work**,
and ends by asking for questions first. Verify the lint passes, then give the brief to the agent
and answer its questions before it starts.

## 5. Route every correction to the right place

When you correct the agent, fix the cause so it doesn't come back:

| What went wrong | Where the fix goes |
|---|---|
| It misunderstood the task | The brief, and the brief template if it keeps happening |
| You explained the same background again | `me.md` or AGENTS.md |
| It skipped a step of a repeated job | That job's skill, with the reason written into the step |
| It made the same mistake twice | A case in [skill-evals](../skill-evals/), or a lint or test |

Rerun `check` after each memory change to confirm the always-loaded total stayed in budget.

## When it fails

| Failure | Fix |
|---|---|
| `doesn't exist, so it silently loads nothing` | Fix the `@path` in CLAUDE.md; paths are relative to the file that imports them |
| `is committed to git` | `git rm --cached memory/me.md`, add it to `.gitignore`, and treat what was pushed as public |
| `isn't git-ignored` | Add the path to `.gitignore` before the next commit |
| `looks like a secret` | Remove it and rotate it; use your shell's environment or a secret store instead |
| Over the always-loaded budget | Move enforceable rules into checks and detail into skills that load on demand |
| Claude ignores AGENTS.md | Claude Code reads CLAUDE.md: add `@AGENTS.md` to it |
