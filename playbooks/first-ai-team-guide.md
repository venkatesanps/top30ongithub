# First AI team: install and use it in a new repo

How to install the `first-ai-team` kit, create a team in a new or existing repository, and run it
day to day. Two profiles:

| Profile | For | What you get |
|---|---|---|
| `starter` | one person, one use case (content, product, growth) | 6 agents, 4 hooks, an approval gate, 3 skills, 5 playbooks (with a dry run and a weekly review), test cases, a scorecard, a voice file, memory, `run.sh` and `approve.sh` |
| `bank-data` | a data engineering and insights team in a bank or other regulated firm, modernizing pipelines, streaming, marts and reports | 9 agents, 10 skills, 7 playbooks, field notes, a control policy, fail-closed hooks with a hash-chained audit trail, kill switch, change-ID gate, segregation of duties, data scanning, evidence packs with maker-checker approvals, a pull-request gate, CODEOWNERS, a managed-settings example |

Most of this guide is about `bank-data`; the starter needs sections 1, 2 and 4, and the
"Starter team" section at the end.

## 1. Prerequisites

| Need | Why | Check |
|---|---|---|
| Claude Code, installed and signed in with your firm's approved account | runs the agents | `claude --version` |
| Python 3.9+ | the hooks and verifier (standard library only, nothing to `pip install`) | `python3 --version` |
| bash and git | hooks, `run.sh`, evidence | `bash --version; git --version` (Windows: WSL or Git Bash) |
| GitHub, or any CI that can run Python | the pull-request gate | other CI: run `python3 controls/verify.py ci --base <target branch>` |
| A non-production warehouse role (bank-data) | the real data boundary | reads synthetic or masked schemas, writes only your dev schemas |

Check with your firm first: whether Claude Code is approved for this use, which data classes are
allowed, and who your risk or control partner is. This kit adds controls to an approved setup;
it doesn't replace that approval.

## 2. Install the kit

Pick one.

**Claude Code plugin (recommended)**, from a terminal:

```bash
claude plugin marketplace add venkatesanps/top30ongithub
claude plugin install top30-agents@top30ongithub
```

The skill is then available as `first-ai-team`, and its script lives at
`${CLAUDE_PLUGIN_ROOT}/skills/first-ai-team/scripts/team_kit.py` inside Claude Code. If your firm
allows plugins only from an internal marketplace (`strictKnownMarketplaces`), ask the platform
team to mirror the repo there and install from that name instead.

**Clone and run the script directly** (no plugin needed; works in locked-down environments):

```bash
git clone https://github.com/venkatesanps/top30ongithub.git ~/tools/top30ongithub
K="python3 $HOME/tools/top30ongithub/plugins/top30-agents/skills/first-ai-team/scripts/team_kit.py"
$K --help
```

**Claude app (design only):** upload `plugins/top30-agents/claude-ai/first-ai-team.zip` as a
skill. In the app you can design the team (steps 1-7 of the skill), but scaffolding needs a
terminal.

## 3. Create a bank-data team in a new repo

```bash
mkdir card-risk-modernization && cd card-risk-modernization && git init -b main
$K init . --profile bank-data \
   --initiative "Card risk mart to Snowflake" \
   --legacy-stack "Oracle PL/SQL packages + ETL mappings + legacy reports" \
   --target-stack "Snowflake + dbt + Airflow, Tableau" \
   --legacy-path ../legacy-card-risk           # dry run: lists what it will create
$K init . --profile bank-data --initiative "Card risk mart to Snowflake" --write
# or start from a preset stack and domain:
$K init . --profile bank-data --stack gcp-spark --domain card-acquiring --initiative "Merchant data platform" --write
$K check .                                     # expect: 0 errors
$K hook-test .                                 # expect: every line ok
git add -A && git commit -m "AI team scaffold" # then push and protect main
```

**Presets.** `--stack gcp-spark` fills team.json for SQL Server/SSIS, Teradata and Autosys moving
to BigQuery, BigLake/Iceberg, Dataplex, Pub/Sub, Spark (Java), Kafka and dbt, with Power BI;
`--stack aws-snowflake` for Oracle PL/SQL, Informatica and Actuate moving to Snowflake on AWS, with
Tableau. Both add `checks_examples` to copy into `checks`. `--domain card-acquiring` presets the
critical data elements for merchant services data (hierarchy ids, amounts and currencies, the three
date bases, fees, chargeback reason codes, tokens instead of card numbers).

In an **existing repo**, run the same `init` at its root. It never overwrites a file: existing
ones print `keep`, and for an existing `.gitignore` it prints the lines to add. If the repo
already has a `.claude/settings.json` or `.github/CODEOWNERS`, merge the template's hooks, deny
rules and owner lines into yours by hand, then run `check` and `hook-test`.

What lands where:

```
team.json                    initiative, stacks, critical data elements, test commands
run.sh                       the only way to start a session: ./run.sh --change <ID>
.claude/CLAUDE.md            lifecycle and hard rules, loaded every session
.claude/settings.json        deny/allow rules and the hooks
.claude/hooks/               guard.sh (fail-closed shim), guard.py (all controls), scan.py (data scanner)
.claude/agents/              discovery, planner, test-engineer, data-engineer, insights-analyst,
                             reconciler, reviewer, risk-reviewer, documenter
.claude/skills/              legacy-discovery, parity-testing, data-reconciliation, report-parity,
                             ssis-to-spark, streaming-parity, warehouse-performance-cost,
                             card-acquiring-domain, evidence-pack, change-record
playbooks/                   assess, migrate-pipeline, migrate-ssis, build-streaming, migrate-report,
                             reconcile, release-readiness
docs/field-notes.md          lessons from earlier migrations; agents read it before planning
controls/                    policy.json, checks.sh (stop gate), verify.py, data-handling.md,
                             ai-use-record.md, managed-settings.example.json
changes/TEMPLATE/            plan, approvals, change record
.github/                     CODEOWNERS, workflows/ai-controls.yml
memory/MEMORY.md             loaded at session start
audit/, .team/               created at run time, git-ignored
```

## 4. Configure it (once, about an hour)

1. **team.json.** Fill the stacks and set `critical_data_elements` (the columns that need
   column-level lineage). Add your test commands to `checks`; until you do, nothing gates the code:

   ```json
   "checks": [
     {"name": "dbt build (ci)", "run": "dbt build --select state:modified+ --target ci --state target-prod"},
     {"name": "parity tests", "run": "pytest -q tests/parity"},
     {"name": "sql lint", "run": "sqlfluff lint models"}
   ]
   ```

   Also set `model` if your firm pins one, and `headless` limits (turns, budget, permission mode).
2. **controls/policy.json** (with the control owner). Set `change_id_pattern` to your ticketing
   system's format, `egress.allowed_hosts` to your internal package mirrors, `mcp_allowed` to
   approved MCP tools, `extra_read_roots` for read-only legacy folders, and `approvals.required_roles`.
   Add `blocked_commands` patterns for your platform's production names, then rerun `hook-test`.
3. **Warehouse.** Point the agents' dbt profile or CLI connection at a `dev` or `ci` target with
   the non-production role. Keep `profiles.yml` and connection files outside the repo; the
   agents can't read them anyway.
4. **Repository.** Replace `@your-org/...` in `.github/CODEOWNERS`. Protect `main`: require a
   pull request, the **AI controls** check, and review from code owners.
5. **Paperwork.** Fill `memory/MEMORY.md`, and `controls/ai-use-record.md` with your risk
   partner. The AI-use record is the entry for your firm's AI inventory.

## 5. Daily use

Start every session through `run.sh`. It refuses without a valid change ID, on a protected
branch, and while the kill switch is on.

```bash
./run.sh --change CHG0012345 --new-branch                                   # interactive
./run.sh --change CHG0012345 assess "card risk mart"                        # headless playbook
./run.sh --change CHG0012345 migrate-pipeline "card txn daily load"
./run.sh --change CHG0012346 migrate-report "monthly delinquency report"
./run.sh --change CHG0012347 migrate-ssis "LoadMerchantDaily.dtsx"
./run.sh --change CHG0012348 build-streaming "authorization events to BigQuery"
./run.sh --dry-run --change CHG0012345 migrate-pipeline "x"                 # show the command only
```

Interactively, ask for each lifecycle step by agent, e.g. "use the discovery agent on
PKG_CARD_TXN", "have the test-engineer pin slice 1", "run the reviewer". Headless runs follow the
playbook and stop before approvals; their output goes to `.team/runs/`.

Then the people's part, which agents can't do:

1. Read `changes/<ID>/review.md`, `risk-review.md` and the reports.
2. Each approver adds a line to `changes/<ID>/approvals.md`:
   `Approved-by: Full Name <email> | role: tech-lead | date: 2026-12-19`. Someone who ran agent
   sessions for the change can't approve it, and each required role needs a different person.
3. `python3 controls/verify.py evidence <ID>`. It must print `Status: COMPLETE`; otherwise
   its Missing list says what to fix.
4. Commit everything, including `changes/<ID>/evidence/`, push the `ai/<ID>` branch, open a pull
   request, and paste the audit chain heads from `evidence/summary.md` into the ticket.
5. Deploy, schedule and publish through your normal release process. The agents never do.

**Kill switch:** `./run.sh --kill "reason"` creates `controls/STOP`; every tool call and prompt
is then blocked in every session in that checkout. A control owner removes the file after review.
To stop the agents organisation-wide, administrators change managed settings (section 7).

**Reading the audit trail:** `audit/<session>.jsonl` holds one record per decision: time, user,
change, agent, tool, target (redacted), decision and reason. Run `python3 controls/verify.py audit`
or `$K audit-verify .` to check nothing was edited, deleted or reordered. To keep records
somewhere tamper-proof as well, set `audit.sink_command` in the policy to a command that ships
each line to your log platform (for example `logger -t ai-team`).

## 6. What the controls do, and what they don't

| Control | Enforced by | Limit |
|---|---|---|
| No production targets (warehouse, BigQuery, Kafka, Teradata), GRANT/DROP, unloads and exports, bucket copies, cluster submits, Kafka topic/offset changes, scheduler and CI/CD triggers, SSIS runs, publishing, deploys | `blocked_commands` + deny rules, checked before every command | Pattern-based: an unusual spelling can slip past. The warehouse role is the real boundary |
| Egress allowlist | URLs in commands, WebFetch, MCP tools; web search off | A program the agent runs can still open connections. Pair with the sandbox network allowlist in managed settings |
| Data scanning | prompts, written files, tool output | Finds card numbers (Luhn), national IDs, IBANs and common secrets; not names, addresses or encoded data |
| Segregation of duties | agents' `tools:` lists (reviewers can't edit); per-agent write paths in the policy | Path rules apply when Claude Code reports `agent_type` for subagent tool calls. Check the `agent` field in your audit records; if it's empty, the `tools:` lists are what holds |
| Maker-checker | `verify.py evidence` compares approvers with the users in the audit trail | Relies on git `user.email` being set truthfully |
| Audit trail | hash chain per session, independent verifier | Tamper-evident, not tamper-proof: anchor chain heads in the ticket, or ship records with `sink_command` |
| Evidence and CI | manifest hashes every artifact and changed file; CI recomputes | Only as strong as branch protection on `main` |
| Fail closed | `guard.sh` turns a missing interpreter, broken policy or crash into a block | Someone who can edit `.claude/` locally can turn hooks off; CODEOWNERS and managed settings cover that |

The verdicts in `review.md` and `risk-review.md` are transcribed by the documenter. Approvers
should read the reviewer output, not only the verdict line.

## 7. Rolling it out across a firm (administrators)

1. **Pilot** with one team and one change type for two to four weeks. Measure: changes through
   to COMPLETE evidence, blocked events per change (high means friction or misuse), data-exposure
   events (should be zero), reviewer findings per change, and lead time compared with before.
2. **Managed settings.** `controls/managed-settings.example.json` shows the shape. It disables
   bypass mode, makes the managed deny rules the only permission rules
   (`allowManagedPermissionRulesOnly`), pins approved models, limits MCP servers and plugin
   marketplaces, and turns on the sandbox with a network allowlist. Deploy it through the
   claude.ai admin console (server-managed settings), MDM or `managed-settings.json`. Two cautions
   from the settings docs: `allowManagedPermissionRulesOnly` ignores the project's deny rules, so
   copy the ones you rely on into managed settings; and `allowManagedHooksOnly` would switch off
   this project's hooks, so either leave it unset or deploy the hooks themselves as managed hooks.
3. **Templates.** Fork the `bank-data` templates into an internal repo with your firm's policy
   values (ticket pattern, hosts, production names, roles), and have teams run `init` from that copy.
4. **Review cadence.** The control owner reviews `controls/policy.json` changes (CODEOWNERS
   enforces it) and the AI-use record every six months, or when the model or tools change.

**Regulatory context**, checked 2026-12-19. US bank regulators replaced SR 11-7 with SR 26-2 on
17 April 2026. A footnote in SR 26-2 puts generative and agentic AI models outside its scope and
points firms to their own risk management and governance practices for them. NIST's Generative AI
Profile (AI 600-1, July 2024) is voluntary and organises that work under Govern, Map, Measure and
Manage: the AI-use record covers Govern and Map, the parity, reconciliation and evidence gates
cover Measure, and the kill switch, policy and audit trail cover Manage. Your firm's own AI policy
decides what applies; treat this mapping as a starting point for your risk partner, not compliance.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Every tool call is blocked | The stderr says which: kill switch (`controls/STOP`), no change ID (start with `./run.sh --change`), or a policy that doesn't parse (fails closed; run `python3 -m json.tool controls/policy.json`) |
| "AI control hook error ... failing closed" | `python3 .claude/hooks/guard.py selftest` shows the error |
| An everyday command is blocked | Run `$K hook-test .` and read the block reason in the audit record; narrow the pattern in `controls/policy.json` through its owners, add a case for it, rerun hook-test |
| Headless run stops on a permission | In `-p` mode nothing can answer a prompt: add the command to `permissions.allow` in `.claude/settings.json` (control owners) or run interactively |
| Reads of the legacy folder are blocked | Set `legacy.path` in team.json or add the folder to `extra_read_roots` |
| Stop keeps sending Claude back | `controls/checks.sh` or a team check fails; after three tries it stops and says the change isn't ready |
| Evidence says "no audit records carry this change ID" | The work wasn't started with `./run.sh --change <ID>` |
| CI: "changed after the evidence was built" | Rebuild with `python3 controls/verify.py evidence <ID>` and commit |
| Audit `agent` field always empty | Your Claude Code version doesn't report subagents to hooks; per-agent write paths aren't enforced, the `tools:` lists still are |
| Hooks don't run in a cloud session | Cloud threads in a Claude project don't apply a repository's `.claude/settings.json` hooks. Use this team in a local terminal, or deliver the controls as server-managed settings |

## Starter team: approve, test, improve

```bash
$K init my-team --write && cd my-team
$K check . && $K hook-test .       # 57 hook checks: the approval gate, the stop drill, the read-only reviewer
$K stop-drill .                    # the stop button the usual way and the ways around it
```

1. **Fill it in.** README, `memory/MEMORY.md`, `memory/voice.md` (paste two or three past
   pieces you liked) and `playbooks/checks.sh`. Put every outgoing action in `actions/` as a
   script, and add your own sending tools to `approvals/gated.txt`.
2. **Test before real work.** Copy `tests/cases/case-01.md` once per past task, ten in all,
   with the result you accepted. `./run.sh test` runs them with every outgoing action stopped;
   check the scores it writes to `tests/scores.csv`, then `python3 tools/scorecard.py score`.
   Fix the weakest agent and rerun until it says GO, then `python3 tools/scorecard.py
   save-baseline`.
3. **Work.** `./run.sh content "topic"` or an interactive `./run.sh`. When an agent needs to
   send or post, it files a request and stops; `./approve.sh` shows what's waiting, and
   `./approve.sh REQ-3` (or `edit` / `skip` with a note) answers it. Each approval runs its
   exact command once.
4. **Every week.** `./run.sh weekly-review` writes up to three proposed fixes in `proposals/`.
   Reply which to apply; each is rerun on the test cases and kept only if no score drops
   (`python3 tools/scorecard.py score --baseline tests/scorecard-baseline.json`), then logged in
   `memory/changes.md`.

## Field notes

`docs/field-notes.md` carries lessons from 20+ years of data engineering in card acquiring and
merchant services: rewrite rather than translate when leaving Oracle, why status tables built on
row-level locks stall in a cloud warehouse, idempotent date-partitioned refiners at around half a
billion transactions a day, scoring legacy reports before migrating them, sharing lineage with
product owners who have no tool access, domain-based SLOs, and using AI tools in a restricted
environment. The agents read it before planning; add your team's lessons at the bottom.

## Related kit pieces

- `top30-data`: `oracle-to-snowflake` (PL/SQL rewrites), `snowflake-query-advisor`,
  `snowflake-cost-investigator`, `de-project-setup`, and the `warehouse-explorer` and
  `pipeline-failure-triage` agents. They work inside a bank-data team; their outputs go through
  the same controls.
- `top30-agents`: `long-session-setup` for long unattended runs, `agent-graph-designer` to check
  a custom team's handoffs.

Sources (checked 2026-12-19): Claude Code docs on [hooks](https://code.claude.com/docs/en/hooks),
[settings](https://code.claude.com/docs/en/settings),
[managed settings](https://code.claude.com/docs/en/managed-settings) and the
[CLI](https://code.claude.com/docs/en/cli-reference); Federal Reserve
[SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm); NIST
[AI 600-1](https://doi.org/10.6028/NIST.AI.600-1).
