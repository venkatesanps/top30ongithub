---
name: brief-and-memory
description: Set up the two things that stop agent sessions starting from zero - a memory folder of plain files (AGENTS.md for the project, me.md for who you are, voice.md for how you write, pulled into Claude Code through CLAUDE.md @imports, plus optional facts, decisions, inbox, taste, people and projects files read only on demand) and one-page briefs written like a new hire's first assignment (goal, context, what done looks like, what to avoid, how to check, and ask questions first). An interview prompt has the agent ask you up to 25 questions to fill the files. Checks the always-loaded token cost and length, broken @imports, personal files committed to git, secrets and unfilled placeholders, and lints briefs. Use when starting a memory folder, writing a brief for an agent, asking why Claude keeps forgetting context, or setting up AGENTS.md or CLAUDE.md.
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
python3 $K init ~/.claude --full   # also the files below, read on demand
```

It never overwrites a file; for an existing CLAUDE.md it prints the import lines to add. Check the
output lists `.gitignore` updated for a project folder: me.md and voice.md hold personal details
and must never reach a shared or public repo. Put personal files in `~/.claude` when in doubt.

`--full` adds files that are **not** @imported, so they cost nothing until the agent opens them.
me.md gets a short "Where to look" list naming each one and when to read it:

| File | Holds |
|---|---|
| `memory/facts.md` | Dated facts the agent keeps getting wrong, with where each was checked |
| `memory/decisions.md` | What was decided, why, and what would reopen it |
| `memory/taste.md` | When the user picks one version over others, why the others lost |
| `memory/inbox.md` | Notes dropped without sorting; sort them into the other files weekly |
| `memory/people/` | One file per colleague: role and how they like to get work. Work context only |
| `memory/projects/` | One file per active project: goal, status, who, links to decisions |

Start with `init` and add `--full` once the same background gets repeated; a big folder nobody
reads is busywork, not memory.

## 2. Fill it from the user, not from guesses

Ask the user for each `<...>` placeholder; don't invent their role, opinions or voice. The fastest
way is the interview:

```bash
python3 $K interview          # paste the printed prompt into a new chat
```

It asks one question at a time (at most 25, fine to answer by voice), asks for about 20 sent
messages with names, addresses and account numbers removed first, and shows drafts of me.md,
voice.md, facts.md and people files before anything is saved. Correct the drafts, then save.

For AGENTS.md keep only judgment calls a check can't make: if a rule can be enforced by a linter,
type or test, write that check instead and leave the line out. Keep it to one tight page: a 2026
ETH Zurich study found context files made coding agents do more exploring and raised cost by over
20% without raising success rates. Confirm each file fits on a page.

## 3. Check it

```bash
python3 $K check .
```

Expect 0 errors. It reports the tokens loaded every session (warning over 2,000, ~750 per file,
or 100 lines per file), `@imports` that point nowhere, an on-demand file that was @imported by
mistake, personal files or folders that are committed or not git-ignored, anything that looks like
a secret (on-demand files included), and placeholders still unfilled.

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
| It got a fact about your work wrong | `memory/facts.md`, dated, with where you checked it |
| It reopened something already decided | `memory/decisions.md`, with the reason |
| You picked one draft over another | `memory/taste.md`: why the others lost |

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
| `is @imported, so it loads every session` | Remove the `@` line from CLAUDE.md; me.md's "Where to look" list points to it by path |
| `lines; keep it to one tight page` | Delete lines the code or a check already covers; move detail into a skill |
| The agent never opens facts.md or taste.md | Add the "Where to look" list to me.md (`init --full` prints it) |
