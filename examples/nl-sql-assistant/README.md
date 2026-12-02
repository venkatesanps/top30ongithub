# Natural-language SQL assistant (Claude + SQLite or Snowflake, read-only)

Ask a database a question in plain English. Claude writes one SQL query through tool calling,
three independent locks make sure it can only read, the rows come back as a table, and Claude
explains them without ever seeing personal values.

It's the "weekend project" from the LLM-projects post (Python, Streamlit, SQLite, an LLM API),
built the way Superpowers (item **5**) works: brainstorm, design, plan, tests first. The design
and plan are in [PLAN.md](PLAN.md).

```bash
pip install sqlglot anthropic streamlit          # + snowflake-connector-python for Snowflake
export ANTHROPIC_API_KEY=...

cd examples/nl-sql-assistant
python3 cli.py --sqlite sample/shop.db "Show top 5 products by revenue"   # creates the sample DB on first run
streamlit run app.py                                                      # the web version
```

```text
SQL (1 attempt):
  SELECT p.product_name, SUM(s.amount) AS revenue FROM sales AS s JOIN products AS p
  ON p.product_id = s.product_id GROUP BY p.product_name ORDER BY revenue DESC LIMIT 5
```

## Snowflake

```bash
python3 cli.py --snowflake my_conn --role ANALYST_RO --database ANALYTICS --sf-schema MART \
  "Revenue by month for 2026, highest first"
```

The connection comes from `~/.snowflake/connections.toml`. A role is required, and admin roles
(`ACCOUNTADMIN`, `SYSADMIN`, `SECURITYADMIN`, `ORGADMIN`, `USERADMIN`) are refused. Give the
role reads only:

```sql
CREATE ROLE IF NOT EXISTS ANALYST_RO;
GRANT USAGE ON WAREHOUSE REPORTING_WH TO ROLE ANALYST_RO;
GRANT USAGE ON DATABASE ANALYTICS TO ROLE ANALYST_RO;
GRANT USAGE ON SCHEMA ANALYTICS.MART TO ROLE ANALYST_RO;
GRANT SELECT ON ALL TABLES IN SCHEMA ANALYTICS.MART TO ROLE ANALYST_RO;
GRANT SELECT ON FUTURE TABLES IN SCHEMA ANALYTICS.MART TO ROLE ANALYST_RO;
```

The assistant runs `USE SECONDARY ROLES NONE` right after `USE ROLE`. Users default to all their
secondary roles, and secondary roles authorize SQL too, so without it a user who also holds a write
role could write through this session. For a service user, also set `DEFAULT_SECONDARY_ROLES = ()`,
and don't grant privileges directly to the user.

Before each query it runs `EXPLAIN USING JSON` and refuses anything whose scan estimate
(`bytesAssigned`) is over `--max-scan-gb` (default 10; 0 turns the check off; the app has the same
setting in its sidebar). The refusal goes back
to Claude, which usually retries with a date filter. The estimate is an upper bound: pruning at run
time can make the real scan smaller. If the plan can't be read, the query isn't run.

At work, run Claude through Amazon Bedrock so traffic stays in your AWS account:
`--provider bedrock --model <your Bedrock Claude model id>`. Point it at a dev or masked copy
first, never production, and check with your firm before using it on work data.

## Merchant services (domain pack)

Ask card-acquiring questions (sales volume, approval rate, chargeback rate, effective rate, card
not present, funding) against an invented demo database: 8 companies, 64 locations, three months of
authorizations, settled sales and refunds, chargebacks and funding.

```bash
python3 cli.py --domain merchant_services "Chargeback rate by company for November 2026"   # builds merchant.db
python3 cli.py --domain merchant_services --schema   # what is sent: schema, descriptions, definitions
python3 cli.py --domain merchant_services --eval     # 9 questions scored against known-good SQL (calls Claude)
```

Without definitions, a model asked for "chargeback rate" or "sales volume" writes a plausible,
wrong query. The pack (`domains/merchant_services/domain.json`) is sent with the schema, cached,
and holds:

- **Descriptions** of every table and column (hierarchy: org, company, business unit, location).
- **Metric definitions**: sales volume excludes refunds; approval rate comes from authorizations,
  because declines never settle; chargeback rate counts chargebacks over sales; effective rate
  uses settled sales only, because conveyed (Amex direct) sales carry no processor fees; card not
  present means ECOMMERCE and KEYED.
- **Rules**: "merchant" means company; funding is company-level, so never join it to locations;
  half-open month ranges.
- **A worked example.** `{table}` placeholders become the real names, so one pack works on SQLite
  and on Snowflake.

`evals.json` pairs each question with gold SQL and the "naive" SQL a model writes without the
definitions. The tests check every naive query gives a different answer on the demo data, so a pass
means the definitions were followed. Nine questions are a smoke test: `--eval` prints a 95%
interval to make that plain.

On Snowflake, `domains/merchant_services/snowflake_setup.sql` creates an X-Small Gen1 warehouse
(60 s auto-suspend), the tables with COMMENTs, the CSV load (`make_sample.py --csv out/`) and a
read-only role with SELECT on named tables only. The role gets no access to the owner contact table
(names, tax IDs, bank accounts); the assistant notes the table is missing and carries on. **The
script and the Snowflake path have not been run against a live account**: they're checked
statically and with a fake connection. Then:

```bash
python3 cli.py --domain merchant_services --snowflake my_conn --role NLSQL_MERCHANT_RO \
  --warehouse NLSQL_MERCHANT_WH --database MERCHANT_DEMO --sf-schema MART "Approval rate by card brand, November 2026"
```

Add a pack for your own subject area: a folder under `domains/` with a `domain.json` (and
optionally `evals.json`), then `--domain <folder>`. The app has a pack picker in its sidebar.

## What it sends to the model

| Sent | Never sent |
|---|---|
| Your question | Values from columns flagged sensitive (name, email, phone, SSN, address, birth date, card or account number, salary, IP...) |
| Table and column names, types and descriptions (Snowflake COMMENTs with personal data masked, or a domain pack's), plus the pack's metric definitions, rules and examples. `--schema` prints exactly this | Personal data found inside other values (emails, phone numbers, SSNs, card numbers are masked) |
| Errors from a refused or failed query, for a retry | Rows at all with `--explain facts`, or anything after the SQL with `--explain none` |
| For the explanation: computed totals and up to 20 rows, masked | |

Flags come from column names; adjust them with `--sensitive TABLE.COLUMN` and
`--not-sensitive TABLE.COLUMN`. You still see the real rows locally. A local audit log
(`~/.nl-sql-assistant/audit.jsonl`) keeps each question, SQL, row count and outcome, never rows.

## The three read-only locks

The post's safety check, `sql.strip().upper().startswith("SELECT")`, lets
`SELECT 1; DROP TABLE sales` through and blocks a perfectly good `WITH ... SELECT`. Here, any
one of these locks stops a write on its own:

| Lock | Where | What it does |
|---|---|---|
| Parser guard | `nlsql/guard.py` | sqlglot parses the SQL. One statement only; every node must be a read (no DML, DDL, CALL, COPY, PUT, GRANT, USE, SET, PRAGMA, ATTACH, anywhere, including CTEs); no side-effect functions (`SYSTEM$...`, `load_extension`, `writefile`); only tables in the schema; a row limit added or capped. |
| Read-only session | `nlsql/db.py` | SQLite: opened `mode=ro`, `PRAGMA query_only=ON`, and an authorizer that denies anything but reads, plus a query timeout. Snowflake: named non-admin role, statement timeout, query tag. |
| Least privilege | Snowflake grants above | The role can't write even if the first two were bypassed. Secondary roles are switched off, so only this role's grants count. |

When the guard or the database refuses a query, the reason goes back to Claude for up to two
corrected attempts.

## Your own SQL

`--sql "SELECT ..."` (or "Run your own SQL" in the app) runs a query you wrote through the same
guard and read-only session, with no model call.

## Tests

`python3 tests/nl_sql/test_nl_sql.py`: 80 checks, no network or API key (a fake Claude client).
They cover 30+ refused statements, writes blocked by the database even with the guard bypassed,
schema flags, masking, self-correction, the audit log, and that no personal value reaches the
model.

`python3 tests/nl_sql_merchant/test_merchant.py`: 115 checks for the merchant pack. Every example,
gold and naive query passes the guard as SQLite and as Snowflake and runs on the demo data; gold
SQL scores 9/9 and naive 0/9 through a fake client; rounded answers pass but rounding too coarse to
tell gold from naive fails; no contact value reaches the model; Snowflake COMMENTs are masked; the
Snowflake session turns secondary roles off; the scan check refuses before running, fails closed
on an unreadable plan, and feeds back so a narrower retry runs; and the setup script grants no
writes, no future or direct-to-user grants, and nothing on the contact table.
