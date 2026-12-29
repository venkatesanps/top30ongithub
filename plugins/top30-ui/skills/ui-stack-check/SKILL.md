---
name: ui-stack-check
description: Check a React project's UI libraries against what's current before an agent writes code for them from memory - renamed packages (Base UI, DayPicker), retired ones (react-beautiful-dnd, popper.js), majors that broke the API (TanStack Table 9, Recharts 3, DayPicker 10), two libraries doing one job, loose ranges, and switched-off motion or chart accessibility - and print the notes to paste into an agent's prompt instead of a list of repo links. Covers cmdk, Embla, input-otp, Base UI, NumberFlow, react-colorful, react-dropzone, DayPicker, Floating UI, dnd kit, Sonner, Recharts and TanStack Table. Use when the user adds or upgrades one of these, shares a UI library list, or asks why agent-written UI code breaks.
---

# UI stack check

AI models write the library API they learned, and several popular React UI libraries have since
been renamed or rewritten. This skill keeps a checked card per library (`references/libraries.json`,
dated) and a script that compares a project against it. It reads files only; `--live` asks npm.
Background and the version table: the kit's [UI libraries guide](../../../../guide/ui-libraries/).

```bash
U=scripts/ui_stack.py     # this skill's script
```

## 1. Check the project

```bash
python3 $U check path/to/app            # exit 1 on 'wrong'
python3 $U check path/to/app --fail-on check
python3 $U check path/to/app --json
```

Expect one block per finding, worst first:

```text
[wrong] tanstack-v8-hook: src/Table.tsx:1: v8 API imported from the v9 package
    fix: use useTable with tableFeatures and createCoreRowModel, or ...
```

- **wrong**: will break or is deprecated (an old package name, a removed prop, a v8 hook on v9).
- **check**: worth a look (behind the checked version, two libraries for one job, a loose range,
  motion or chart accessibility switched off).
- **info**: pre-1.0 packages, and docs a package ships for agents (`skills/`, `AGENTS.md`).

Stale-code rules only fire for the versions they apply to: v8 table code on TanStack Table 8 is
fine; the same code on 9 is wrong. It reads the installed version from `node_modules` when present,
else the range in `package.json`. `node_modules`, build folders and lines containing `ui-stack-ok`
are skipped.

## 2. Give the agent current notes

Instead of pasting a list of repo links, paste this:

```bash
python3 $U prompt path/to/app      # only the libraries this project uses
python3 $U prompt                  # all thirteen
```

It lists each library's current package, installed version, traps and accessibility rules, and
ends by telling the agent to type-check and say which versions it coded against. Check that
the output names only libraries the project really uses.

## 3. Look up one library

```bash
python3 $U card "tanstack table"    # also by id, package or old name
python3 $U list
```

Each card gives the package to install, names not to use, when to use it and when not to, the
shadcn/ui component built on it, traps, accessibility, and the docs link. Expect `install:` as
the second line; `no card for ...` means it isn't one of the thirteen, so check that library's
own docs instead.

## 4. Refresh before trusting old cards

```bash
python3 $U check path/to/app --live   # runs `npm view <pkg> version` for each library present
```

`--live` contacts the npm registry, so ask before running it. A `card-outdated` finding means npm
has a version the card hasn't seen: read that release's notes, update `libraries.json`
(`checked`, `checked_version`, `watch`, rules), and rerun `python3 tests/ui_stack_check/test_ui_stack.py`.

## When it goes wrong

| Problem | Fix |
|---|---|
| `no package.json` | point it at the folder that holds the app's `package.json` (in a monorepo, the package, not the root) |
| a correct line is flagged | add `ui-stack-ok` to that line, or tighten the rule and add a test case |
| it reports `behind` after you upgraded | run `npm install` so `node_modules` has the new version, or update the range |
| an agent still writes the old API | paste `prompt` output, and point it at the package's own `skills/` or `AGENTS.md` when check lists them |
| `--live` finds nothing | npm wasn't reachable; the offline result still stands, dated by `checked` |

## Rules

- Never run `npm install` or `--live` without asking; the default check is offline.
- The cards were checked on the date in `libraries.json`. Say that date when you quote a version.
