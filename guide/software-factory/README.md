# How to build a software factory, checked (December 2026)

Built from a sixteen-page workbook, "How to Build a Software Factory" (an independent guide, 2027
edition, read December 2026). It sets up coding agents as a production line with four stations,
a repair loop, a risk sorter, a way to score it and a seven-day plan. Rewritten here in my own
words, with every company figure checked, the workbook's scripts run on a test repo, and the
fixed versions in top30's [`software-factory`](../../plugins/top30-agents/skills/software-factory/)
skill.

**Verdict:** the idea holds up. Agents do the work, and plain scripts decide what gets through:
a test that must go red on the old code and green on the new, a sorter that says who must look,
and a person on anything risky. Most of the company numbers check out, dated below. The scripts,
though, have holes that defeat the workbook's own rules: an empty change was labelled low, a test
moved and weakened got "medium", and the "same problem twice" brake never fired. Use the fixed
scripts, not the ones on the pages.

## How to use this

1. Read [the four stations](#the-four-stations) for the shape.
2. Check [the numbers](#checks-and-corrections) before you quote any of them to your team.
3. Run the [`software-factory`](../../plugins/top30-agents/skills/software-factory/) skill on a
   small repo: `new.sh`, then `prove.sh`, then `risk.py`. Each prints one line that says what to do.
4. Try the [self-checks](#self-check).

## The four stations

1. **Isolate.** Each job gets its own copy of the repo (a git worktree) on its own branch, so
   two agents can't step on each other. *Make it real:* start from the remote's latest main, not
   local main; give the copy test keys only. *top30:* `software-factory` (`new.sh`), or
   `claude --worktree NAME` with a `.worktreeinclude`.
2. **Build.** The agent works from a one-page order: the goal, the test that proves it, the files
   in scope, what to ask first, when to stop. Business rules go in one service layer so the
   agent changes one place. *Make it real:* if you can't name the test that will go red, the
   order isn't ready. *top30:* `software-factory` (`templates/order.md`), `goal-writer`.
3. **Prove.** The new test must fail on the old code, pass on the new, and leave every other test
   green. *Make it real:* red has to come from a failed check, not a typo or a missing import,
   and the logs must not land in the repo. *top30:* `software-factory` (`prove.sh`).
4. **Ship.** A pull request with a short card (what, why, proof, risk, not checked, undo), a
   second reviewer, and a risk label that decides whether a person must look. *Make it real:* the
   label only means something when the base branch's copy of the sorter writes it, in CI, a person
   must approve changes to the workflow and the sorter, and anything that merges on its own re-runs
   the sorter rather than trusting the label. *top30:* `software-factory` (`risk.py`, `templates/risk-label.yml`),
   the kit's [branch rulesets](../../.github/rulesets/), `code-reviewer`.

Around the stations: a **repair loop** (`loop.py`: three rounds, stop on the same problem twice),
**watching after the merge** (errors and undo rate), and a **score** (`score.py`: cost per merged
change, counting every thrown-away try). For longer, multi-session work, `harness-starter` and
`agent-loop` cover the same ground with a feature list and round limits; `skill-evals` runs your
own benchmark, which is how you choose models instead of trusting leaderboards.

## What broke when the scripts ran

Typed from the pages into a scratch repo and run on purpose-built changes (not committed here):

| Script | What happened | Fixed version does |
|---|---|---|
| risk sorter | an empty change (nothing committed) came out **low**: an empty list passes "all files are docs" | empty or unreadable diff is high |
| risk sorter | a test moved out of `tests/` and weakened to `assertTrue(True)` came out **medium**: the rename hid the removed lines | reads renames as delete plus add, names weakened tests and skips |
| risk sorter | an agent editing its own `AGENTS.md`, `.claude/settings.json`, `requirements.txt` or `package.json` came out **medium** | agent rules, CI, test setup and dependency files are high |
| risk sorter | a small image was "too big to check"; `docs/authors.md` was high because "auth" matched inside "authors" | binaries are medium; sensitive words match whole path parts |
| risk sorter | a submodule pointer or a file made executable wasn't considered | both are high |
| repair loop | the same failure never counted as "the same problem": the test output includes the run time, which changes every run | compares failing test names and error types |
| prove script | left `before.txt`, `after.txt` and `all.txt` in the copy, where `git add -A` commits them | logs go to a temp folder |
| prove script | red from an import error counted as proof | refused unless you say the test calls something new |
| new-copy script | branched from local main after fetching, so a stale main; a second job with the same name died mid-way | starts from `origin/main`, refuses duplicates and unsafe names |

The workbook also says to copy `.env` into each copy, and elsewhere that agents get test keys
only. The second rule wins: copy `.env.test`.

## Checks and corrections

| The workbook says | Checked against | Verdict |
|---|---|---|
| Ramp's agent opens about three in four merged changes | Ramp, Oct 27, 2026: 74% of merged PRs ([Ramp](https://ramp.com/blog/introducing-inspect)); InfoQ, Jan 2026: about 30% ([InfoQ](https://www.infoq.com/news/2026/01/ramp-coding-agent-platform)) | true; it rose from 30% to 74% within the year, and a share of pull requests isn't a share of the work |
| Stripe ships 1,300+ agent-written pull requests a week | Stripe's own write-up ([Stripe](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2)) | true; every one is reviewed by a person, and Stripe caps CI at two rounds |
| Databricks runs 700+ factories, 46,000 merged changes a month | Databricks, Dec 2026 ([Databricks](https://www.databricks.com/blog/how-databricks-runs-700-software-factories-omnigent)) | true, the company's own figures |
| Warp cut cost per change from $80 to $30 | Warp's case study ([Warp](https://www.warp.dev/blog/warpbench-case-study-reduce-cost-per-pr)) | true; Warp's CEO has also said $15–20 in talks, so quote the written $30 |
| Vercel merges 58% of changes without a person, none undone | Vercel, Apr 6, 2026 ([Vercel](https://vercel.com/blog/58-percent-of-prs-in-our-largest-monorepo-merge-without-human-review)) | true, but the sorter is an AI classifier tuned to prefer false HIGHs, with hard rules on top; not plain code |
| Runway: agents went from 0.1% to 38% of merged changes; code owners still approve migrations, secrets, auth and CI | Runway's write-up ([Runway](https://runway.com/news/engineering/building-a-software-factory)) | true; Runway calls 38% a floor (only changes it can attribute) |
| Runway's agent-approved changes are undone 1 in 1,000 times vs 1 in 200 for people; a 2 a.m. question cost an hour | searched, not found in Runway's write-up | unverified: don't quote |
| Under 4% of 486 companies run agents unattended (Swarmia) | searched, not found | unverified: don't quote |
| AGENTS.md files don't help and cost more | ETH Zurich, ICLR 2026 workshop ([arXiv](https://arxiv.org/html/2602.11988)) | true: no improvement in success and over 20% more cost; developer-written files helped slightly. Keep yours short and specific |
| Harvard: agents raise output a lot | Chen and Stratton working paper, Nov 2026 revision, as reported ([BERI](https://www.beri.net/article/harvard-jellyfish-study-ai-coding-agents-code-review-bottleneck-output-employment-engineering-org-design)) | overstated: pull requests +35.7%, but resolved issues +13.7% is only borderline and the +44% in lines of code isn't clearly significant; an earlier version found no significant rise in finished work. Review is the bottleneck |
| AI-written changes merge far less often | LinearB 2026 benchmarks, 8.1M pull requests ([LinearB](https://linearb.io/engineering-benchmarks/)) | true: 32.7% vs 84.4% accepted within 30 days; correlation, not cause |
| `claude --worktree` gives each job its own copy | Claude Code docs ([Claude Code](https://code.claude.com/docs/en/worktrees)) | true; `.worktreeinclude` copies only git-ignored files it lists |
| Let a bot label and merge from CI | GitHub docs on `pull_request_target` ([GitHub](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)) | use `pull_request` and read the sorter from the base branch; GitHub blocks `pull_request_target` in public repos by default, and checking out pull request code there is the classic "pwn request". With `pull_request` the workflow file comes from the pull request, so a code owner must approve workflow changes |
| The cost chart: $23.33 vs $51.00 per merged change | ($180 + $450) / 27 and ($60 + $450) / 10 (design) | true; AI per merged change is about the same ($6.67 vs $6.00), people's time is the difference |

## Make one real

Fifteen minutes on any repo with tests:

1. `bash new.sh fix-something` and write the order from `templates/order.md`.
2. Let the agent work in the copy, then `bash prove.sh tests/test_something.py`. Don't open a pull
   request until it prints PROVED.
3. `python3 risk.py` and paste the first line into the card from `templates/pr-card.md`.
4. Add a row to `log.csv` for every attempt, kept or not, and run `score.py` weekly.
5. When you trust the labels, copy `templates/risk-label.yml` into `.github/workflows/`, and make
   high paths need a code owner. top30 runs its own copy of this workflow on every pull request.

## Self-check

<details><summary>The agent forgot to commit. What should the risk sorter say?</summary>

High. An empty change has nothing in it to check; "all files are docs" is true of an empty list,
which is how the workbook's version said low.
</details>

<details><summary>The agent's new test fails on the old code with ImportError. Is that proof?</summary>

Not by itself. A typo fails the same way. Read the log: if the test calls a function that doesn't
exist yet, accept it on purpose (`PROVE_ALLOW_ERROR=1`); otherwise make it fail on a real check.
</details>

<details><summary>Round 1 and round 2 fail the same test, but the output differs by "0.003s" and "0.011s". Same problem?</summary>

Yes. Compare which tests fail and with what error, not the raw text, or the brake never fires.
</details>

<details><summary>The risk workflow runs the sorter from the pull request's own branch. What can go wrong?</summary>

The agent can edit the sorter in the same pull request and label its own change low. Read the
sorter from the base branch, and treat changes to it as high. That still leaves the workflow file,
which comes from the pull request: make a person approve changes to it, and have any merge bot
re-run the base sorter itself.
</details>

## Sources

- The workbook itself (independent guide, 2027 edition); not linked, prompts and images not copied.
- Company and study figures: the links in the table above, read December 2026.
