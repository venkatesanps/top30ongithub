# Branch rules for main

Two rulesets to import in GitHub (Settings → Rules → Rulesets → New ruleset → Import a ruleset).
They're the stop button that doesn't depend on Claude Code's hooks: GitHub enforces them on the
server, whatever runs on a laptop or in a cloud session.

| File | What it does | Breaks anything? |
|---|---|---|
| `protect-main.json` | main can't be deleted or force-pushed (history can't be rewritten). No bypass, not even for the owner. | No |
| `pr-and-ci.json` | Every change reaches main through a pull request, only after the CI job `check` (from GitHub Actions) has passed, with squash or rebase merges and linear history. GitHub Actions can bypass it, so the nightly refresh job can still commit to main. | Direct pushes to main stop working, Claude sessions included: changes go branch → pull request → CI → merge |

## Import, in this order

1. Import `protect-main.json`, check Enforcement status says **Active**, Create.
2. Import `pr-and-ci.json`. Before you click Create, check the **Bypass list** shows GitHub
   Actions with "Always". If the import left it out, add it (Add bypass → GitHub Actions). If
   GitHub won't offer GitHub Actions there, set this ruleset to **Disabled** and keep only
   `protect-main.json`: the nightly refresh (`.github/workflows/refresh.yml`) pushes to main
   and would start failing.
3. Test it: open any pull request; the merge box should say the `check` job is required.

These are for public repositories on GitHub Free. Private repositories need GitHub Pro or a
paid plan for rulesets.

## Why these settings

- **No approvals required.** With one owner, a required review would block your own pull
  requests (GitHub doesn't let you approve your own). The pull request plus a passing CI job is
  the gate; merging is a separate, visible step.
- **The check is pinned to GitHub Actions (integration 15368).** A status named `check` posted by
  any other app or token doesn't count. If the CI job in `.github/workflows/ci.yml` is renamed,
  rename it here too, or nothing can merge; `tests/rulesets/` fails when they drift.
- **Branch up to date: off.** The refresh job commits most nights; requiring every pull request
  to be rebased on it would re-run CI for no new risk. Pull requests here are rebased before
  they're pushed anyway.
- **Only GitHub Actions can bypass**, and only workflows given `contents: write` can push
  (`ci.yml` has read only). Claude Code sessions push through their own GitHub App, so they
  can't bypass it.

## Working with it

Claude sessions on this repo push a branch, open a pull request, wait for `check` to pass, and
merge it only when you've asked for the merge (squash). To use the same rules on another repo,
import `protect-main.json` as is; for `pr-and-ci.json`, change `check` to that repo's CI job
name, or drop the status-check rule if it has no CI.
