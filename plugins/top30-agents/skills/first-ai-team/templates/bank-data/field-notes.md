# Field notes

Lessons this kit is built on, from Venkatesan's 20+ years as a lead data engineer and manager in
card acquiring and merchant services: from Visual Basic, Actuate, Oracle and Tableau to AWS and
Snowflake, with AI agents in the development workflow. The agents read these before planning.
Add your team's own lessons at the bottom; keep each one to a few lines.

## Rewrite, don't translate

Moving Oracle PL/SQL to a cloud warehouse goes best as a rewrite to the target's idioms, not a
line-by-line translation. Cursor loops become set-based SQL; row-by-row upserts become one
idempotent `MERGE` per batch keyed on the business key, so a rerun changes nothing. Then test the
behaviour, not the code: the parity tests compare outputs with the legacy run on the same inputs.

Semantics that change silently and need a parity case each:

- Oracle treats an empty string as NULL; most cloud warehouses don't.
- An Oracle `DATE` carries a time; `TRUNC` hides it in one place and not another.
- `NUMBER` without precision, implicit string-to-number conversions, `NVL` defaults.
- Sequences and `ROWNUM` ordering that downstream logic quietly depends on.

## Locks don't port

A multi-threaded process that let each worker update its own row in a shared status table worked
on Oracle's row-level locks. In a cloud warehouse concurrent `UPDATE`s on one table serialise, so
the same design stalls. Redesign instead of tuning: append-only status events with the current
state derived by a view or a single `MERGE`, or a table per worker, or let the orchestrator track
state.

## High-volume post-processing

For post-processing ("refiner") pipelines at around half a billion transactions a day:

- Partition and process by business date, so any day can be rerun alone.
- Make every step idempotent; a rerun of a finished day is a no-op.
- Give production scripts a dry-run mode that prints what would change, and use it in lower
  environments first.
- Keep a living `LESSONS_LEARNED.md` beside the code; most incidents are a lesson nobody wrote down.
- Useful agent roles here: a SQL reviewer, a pipeline debugger and a performance optimiser. In
  this kit those are the reviewer agent and the `warehouse-performance-cost` skill.

## Legacy reports

In legacy report tools (Actuate eRDPro `.ROD`/`.BAS`, and similar), most of the business logic
lives in the database packages behind the report, not in the report. Discovery has to read both.

- Parameters switch sections, controls and whole layouts on and off. Every parameter
  combination a business user runs is a separate parity case.
- Score each report before planning: parameters, sections, data sources, logic and performance,
  1 to 5 each (5 to 25 in total), green, yellow or red. Migrate a few greens first to prove the
  path, and give reds a discovery spike each.
- Product owners, merchants and business analysts usually have no access to the tools. Share
  lineage and report specs with them as a static HTML explorer and a document, not a repo.

## Merchant services

Most report and metric disputes trace back to the merchant hierarchy level or the date basis
(transaction, settlement or funding). New team members need the end-to-end payment flow and fee
structure explained once, with pictures, before they touch the data. The `card-acquiring-domain`
skill holds the checks.

## Operate it like a product

Monitor by domain (ingestion, refiners, reporting APIs), with SLOs and error budgets on one
scorecard leadership can read. A pipeline that "ran" isn't healthy if the report it feeds is late.

## AI in a restricted environment

- You often can't share real source files with any AI tool. Build and tune skills from structure
  descriptions and synthetic samples, and test them on those.
- Without an enterprise AI plan, prefer tools that run from a git clone on the standard library,
  and outputs non-technical colleagues can open without an account.
- A reusable "master prompt" that deploys to a lower environment, reads the errors and loops to
  fix them is worth turning into a command or agent with a check that can fail. Lower
  environments only: production stays a human step.

## Team lessons

<!-- Date, what happened, what to do next time. -->
