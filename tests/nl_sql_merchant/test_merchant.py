"""Tests for the merchant services domain pack of examples/nl-sql-assistant: demo data, business
definitions, evals (gold vs naive SQL), the Snowflake hardening and the setup script.

python3 tests/nl_sql_merchant/test_merchant.py   (needs sqlglot; no network, no API key, no Snowflake)
"""
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
APP = ROOT / "examples/nl-sql-assistant"
PACK = APP / "domains/merchant_services"
sys.path.insert(0, str(APP))
sys.path.insert(0, str(ROOT / "tests/nl_sql"))

from nlsql import guard, db, schema, domain, evals, assistant  # noqa: E402
from nlsql.llm import ClaudeSQL  # noqa: E402
from test_nl_sql import FakeClient  # noqa: E402

import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("merchant_sample", PACK / "make_sample.py")
make_sample = importlib.util.module_from_spec(_spec)  # by path: the shop sample is also named make_sample
_spec.loader.exec_module(make_sample)

PERSONAL = re.compile(r"@example\.com|TAX-\d|ACCT-\d|555-01\d\d")


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    tmp = Path(tempfile.mkdtemp())
    dbp = tmp / "merchant.db"

    # ---------- demo data ----------
    counts = make_sample.build(dbp)
    check(counts == make_sample.build(tmp / "again.db"), "sample is deterministic")
    check(counts["fct_settled_transaction"] > 50000 and counts["fct_chargeback"] > 50 and counts["dim_company_contact"] == 8,
          f"sample has realistic volume {counts}")
    con = sqlite3.connect(dbp)
    check(con.execute("SELECT COUNT(DISTINCT settlement_type) FROM fct_settled_transaction").fetchone()[0] == 2,
          "settled and conveyed rows both present")
    check(con.execute("SELECT COUNT(*) FROM fct_settled_transaction WHERE settlement_type = 'CONVEYED' "
                      "AND processor_fee > 0").fetchone()[0] == 0, "conveyed rows carry no processor fee")
    check(con.execute("SELECT COUNT(*) FROM fct_settled_transaction s JOIN fct_authorization a ON a.auth_id = s.auth_id "
                      "WHERE a.is_approved = 0").fetchone()[0] == 0, "declined authorizations never settle")
    emails = [r[0] for r in con.execute("SELECT owner_email FROM dim_company_contact")]
    check(all(e.endswith("@example.com") for e in emails), "contact data is invented (example.com)")
    con.close()
    csv_counts = make_sample.write_csv(tmp / "csv")
    check(csv_counts == counts and (tmp / "csv/fct_funding.csv").read_text().startswith("funding_id,"),
          "CSV export matches the SQLite build")

    # ---------- domain pack ----------
    dom = domain.load("merchant_services")
    check(dom.sample_db == "merchant.db" and dom.table_names() == set(make_sample.TABLES), "pack describes every demo table")
    try:
        domain.load("no_such_pack")
        check(False, "unknown pack is an error")
    except FileNotFoundError as e:
        check("merchant_services" in str(e), "unknown pack error lists the packs it has")

    r = db.SQLiteRunner(dbp)
    sch = dom.apply(schema.describe_sqlite(r))
    want = {f"dim_company_contact.{c}" for c in ("owner_name", "owner_email", "owner_phone", "tax_id", "bank_account_number")}
    check(want <= sch.sensitive, f"personal columns flagged {sorted(sch.sensitive)}")
    check(not {s for s in sch.sensitive if not s.startswith("dim_company_contact.")}, "no business columns flagged")
    txt = sch.text()
    check("-- One row per settled sale or refund" in txt and "SALE or REFUND" in txt, "schema text carries descriptions")
    ctx = dom.context_text(sch)
    check("Chargeback rate" in ctx and "Effective rate" in ctx and "fct_settled_transaction" in ctx and "{" not in ctx,
          "business definitions render with real table names")
    check(not PERSONAL.search(ctx + txt), "definitions and schema hold no personal values")
    check(dom.missing_tables(sch) == [], "no tables missing on the demo DB")

    # ---------- every SQL in the pack is guarded and runs ----------
    cases = json.loads((PACK / "evals.json").read_text())
    check(len(cases) >= 8 and all({"question", "gold", "naive", "why"} <= set(c) for c in cases), f"{len(cases)} eval cases")
    sqls = [("example", e["sql"]) for e in dom.examples] + [(c["id"], c[k]) for c in cases for k in ("gold", "naive")]
    sf = schema.Schema("snowflake")
    sf.tables = {f"merchant_demo.mart.{t}": cols for t, cols in sch.tables.items()}
    for name, raw in sqls:
        lite = dom.render(raw, sch)
        v = guard.validate(lite, "sqlite", sch.known_tables(), 1000)
        ran = False
        if v.ok:
            try:
                r.run(v.sql, 1000)
                ran = True
            except Exception as e:
                print("   ", e)
        check(v.ok and ran, f"{name}: passes the guard and runs on SQLite {v.problems}")
        vs = guard.validate(dom.render(raw, sf), "snowflake", sf.known_tables(), 1000)
        check(vs.ok, f"{name}: passes the guard as Snowflake with qualified names {vs.problems}")

    # ---------- gold vs naive ----------
    for c in cases:
        g = r.run(dom.render(c["gold"], sch), 1000)[1]
        n = r.run(dom.render(c["naive"], sch), 1000)[1]
        check(not evals.compare(g, n, c.get("ordered", False))[0], f"{c['id']}: naive answer differs from gold")
        gaps = [abs(a - b) / abs(a) for gr, nr in zip(g, n) for a, b in zip(gr, nr)
                if evals._num(a) and evals._num(b) and a]
        check(not gaps or max(gaps) > evals.MIN_PRECISION,
              f"{c['id']}: naive stays wrong even rounded as coarsely as compare allows")

    # ---------- compare() ----------
    check(evals.compare([("A", 0.25), ("B", 0.5)], [("B", 50.0, "x"), ("A", 25.0, "y")])[0],
          "compare: order-free, extra columns ok, percentages ok")
    check(not evals.compare([("A", 1), ("B", 2)], [("B", 1), ("A", 2)], ordered=True)[0], "compare: ordered cases check order")
    check(not evals.compare([(1,)], [(1,), (2,)])[0], "compare: row count matters")
    check(not evals.compare([(1.0,)], [(1.01,)])[0] and evals.compare([(1.0,)], [(1.0000000001,)])[0],
          "compare: numbers within 1e-6")
    check(evals.compare([(1970981.08,)], [(1970981,)])[0] and evals.compare([(89.170813,)], [(89.17,)])[0],
          "compare: rounded money passes")
    check(evals.compare([(0.0284924,)], [(0.0285,)])[0] and evals.compare([(0.0284924,)], [(2.85,)])[0],
          "compare: rounded fraction and rounded percent pass")
    check(not evals.compare([(0.0284924,)], [(0.03,)])[0] and not evals.compare([(0.2925,)], [(0.3,)])[0],
          "compare: rounding too coarse to tell answers apart fails")
    lo, hi = evals.wilson(9, 9)
    check(hi == 1.0 and lo < 0.75, f"wilson interval is wide on 9 cases ({lo:.2f})")

    # ---------- evals.run with a fake model ----------
    def scored(field):
        fake = FakeClient([dom.render(c[field], sch) for c in cases])
        a = assistant.Assistant(r, sch, ClaudeSQL(client=fake, model="m"), explain="none", context=ctx)
        return evals.run(a, cases, dom), fake.messages.requests

    rep, reqs = scored("gold")
    check(rep["passed"] == rep["total"] == len(cases), f"gold SQL scores {rep['passed']}/{rep['total']}")
    rep_n, _ = scored("naive")
    check(rep_n["passed"] == 0, f"naive SQL scores {rep_n['passed']}/{rep_n['total']}")
    report = evals.format_report(rep_n)
    check("FAIL" in report and "tests:" in report and "smoke test" in report, "report explains failures")
    sent = json.dumps(reqs, default=str)
    check("Business definitions" in reqs[0]["system"][1]["text"] and "cache_control" in reqs[0]["system"][1],
          "definitions sent in the cached schema block")
    check(not PERSONAL.search(sent), "no personal value reaches the model")

    # ---------- CLI ----------
    cli = [sys.executable, str(APP / "cli.py")]
    p = subprocess.run(cli + ["--domain", "merchant_services", "--sqlite", str(tmp / "cli" / "merchant.db"), "--schema"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check(p.returncode == 0 and "Business definitions" in p.stdout and "[sensitive]" in p.stdout,
          f"cli --domain --schema builds the demo DB and prints definitions {p.stderr[-200:]}")
    sql = dom.render(dom.examples[0]["sql"], sch)
    p = subprocess.run(cli + ["--domain", "merchant_services", "--sqlite", str(dbp), "--sql", sql, "--json",
                              "--audit", str(tmp / "a.jsonl")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = json.loads(p.stdout) if p.returncode == 0 else {}
    check(out.get("ok") and len(out.get("rows", [])) == 8, f"cli --sql runs the worked example {p.stderr[-200:]}")
    p = subprocess.run(cli + ["--domain", "merchant_services", "--sqlite", str(dbp), "--sql",
                              "DELETE FROM fct_funding", "--audit", str(tmp / "a.jsonl")],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check(p.returncode != 0 and "not a read" in p.stderr.lower(), "cli refuses writes on the merchant DB")
    narrow = tmp / "narrow.db"
    shutil.copy(dbp, narrow)
    sqlite3.connect(narrow).execute("DROP TABLE dim_company_contact").connection.commit()
    p = subprocess.run(cli + ["--domain", "merchant_services", "--sqlite", str(narrow), "--schema"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check(p.returncode == 0 and "can't see: dim_company_contact" in p.stderr and "owner_name" not in p.stdout,
          "a role without the contact table still works (note, not error)")

    # ---------- Snowflake runner: secondary roles and the EXPLAIN scan check ----------
    class Cur:
        def __init__(self, conn):
            self.conn, self.description, self.rows = conn, None, []

        def execute(self, sql, *a):
            self.conn.log.append(sql)
            if sql.startswith("EXPLAIN USING JSON"):
                self.description, self.rows = [("content",)], [(self.conn.plan(sql),)]
            elif sql.startswith(("SELECT", "WITH")):
                self.description, self.rows = [("N",)], [(1,)]

        def fetchmany(self, n):
            return self.rows[:n]

        def close(self):
            pass

    class Conn:
        def __init__(self, plan=lambda sql: json.dumps({"GlobalStats": {"bytesAssigned": 1000}, "Operations": []})):
            self.log, self.plan = [], plan

        def cursor(self):
            return Cur(self)

    c = Conn()
    db.SnowflakeRunner(conn=c, role="NLSQL_MERCHANT_RO")
    check(c.log[:2] == ["USE ROLE NLSQL_MERCHANT_RO", "USE SECONDARY ROLES NONE"], f"secondary roles off right after USE ROLE {c.log[:2]}")
    c = Conn()
    db.SnowflakeRunner(conn=c, role="R").run("SELECT 1")
    check(not any(s.startswith("EXPLAIN") for s in c.log), "no EXPLAIN when no scan limit is set")
    c = Conn()
    cols, rows = db.SnowflakeRunner(conn=c, role="R", max_scan_bytes=10_000).run("SELECT 1")
    check(rows == [(1,)] and c.log[-2] == "EXPLAIN USING JSON SELECT 1", "under the limit: EXPLAIN, then the query")
    big = lambda sql: json.dumps({"GlobalStats": {"partitionsTotal": 900, "partitionsAssigned": 900,
                                                   "bytesAssigned": 25_000_000_000}, "Operations": []})
    c = Conn(big)
    try:
        db.SnowflakeRunner(conn=c, role="R", max_scan_bytes=10_000_000_000).run("SELECT 1")
        check(False, "over the limit is refused")
    except db.ScanLimitError as e:
        check("25.00 GB" in str(e) and c.log[-1].startswith("EXPLAIN"), f"over the limit: refused before running ({e})")
    c = Conn(lambda sql: "not json")
    try:
        db.SnowflakeRunner(conn=c, role="R", max_scan_bytes=1).run("SELECT 1")
        check(False, "unreadable plan is refused")
    except db.ScanLimitError:
        check(c.log[-1].startswith("EXPLAIN"), "unreadable plan: fails closed, query not run")
    check(issubclass(db.ScanLimitError, db.QueryError), "scan refusal goes back to the model as feedback")

    # the assistant retries with a narrower query after a scan refusal
    narrow_plan = lambda sql: json.dumps({"GlobalStats": {"bytesAssigned": 5 if "settle_date" in sql else 10**12}})
    c = Conn(narrow_plan)
    sfr = db.SnowflakeRunner(conn=c, role="R", max_scan_bytes=10**9)
    t = "merchant_demo.mart.fct_settled_transaction"
    fake = FakeClient([f"SELECT SUM(amount) FROM {t}",
                       f"SELECT SUM(amount) FROM {t} WHERE settle_date >= '2026-11-01' AND settle_date < '2026-12-01'"])
    res = assistant.Assistant(sfr, sf, ClaudeSQL(client=fake, model="m"), explain="none").ask("November sales")
    fb = fake.messages.requests[1]["messages"][0]["content"]
    check(res.ok and res.attempts == 2 and "GB" in fb, "scan refusal feeds back and the narrower retry runs")

    # Snowflake COMMENTs are free text that goes to the model: masked like row values
    class InfoCur(Cur):
        def execute(self, sql, *a):
            self.conn.log.append(sql)
            if "INFORMATION_SCHEMA.COLUMNS" in sql:
                self.description = [("TABLE_NAME",), ("COLUMN_NAME",), ("DATA_TYPE",), ("COMMENT",)]
                self.rows = [("FCT_FUNDING", "NET_DEPOSIT", "NUMBER", "Ask jane.doe@corp.example or 214-555-0182"),
                             ("FCT_FUNDING", "COMPANY_ID", "TEXT", None)]
            elif "INFORMATION_SCHEMA.TABLES" in sql:
                self.description, self.rows = [("TABLE_NAME",), ("COMMENT",)], [("FCT_FUNDING", "Owner: 123-45-6789")]

    class InfoConn(Conn):
        def cursor(self):
            return InfoCur(self)

    ssch = schema.describe_snowflake(db.SnowflakeRunner(conn=InfoConn(), role="R"), "MERCHANT_DEMO", "MART")
    stext = ssch.text()
    check("[masked]" in stext and "jane.doe" not in stext and "214-555" not in stext and "123-45-6789" not in stext,
          "Snowflake COMMENTs are masked before they reach the schema text")

    # ---------- snowflake_setup.sql (static: never run here) ----------
    setup = (PACK / "snowflake_setup.sql").read_text()
    code = "\n".join(l for l in setup.splitlines() if not l.lstrip().startswith("--"))
    check("NOT RUN" in setup.split("\n\n")[0], "setup script says it hasn't been run live")
    check("RESOURCE_CONSTRAINT = STANDARD_GEN_1" in code and "WAREHOUSE_SIZE = XSMALL" in code and "AUTO_SUSPEND = 60" in code,
          "warehouse: X-Small, Gen1, 60 s auto-suspend")
    check(not re.search(r"ALL PRIVILEGES|FUTURE|OWNERSHIP|INSERT|UPDATE|DELETE|TO USER", code, re.I),
          "role gets no write, ownership, future or direct-to-user grants")
    check(not re.search(r"GRANT\s+SELECT\s+ON\s+TABLE\s+\S*DIM_COMPANY_CONTACT", code, re.I), "no grant on the contact table")
    granted = set(re.findall(r"GRANT SELECT ON TABLE MERCHANT_DEMO\.MART\.(\w+)", code))
    check(granted == {t.upper() for t in make_sample.TABLES} - {"DIM_COMPANY_CONTACT"}, f"SELECT on the other tables {sorted(granted)}")
    check("DEFAULT_SECONDARY_ROLES = ()" in setup and "USE SECONDARY ROLES NONE" in setup, "setup explains secondary roles")
    for t, cols in make_sample.TABLES.items():
        m = re.search(rf"CREATE OR REPLACE TABLE {t.upper()} \((.*?)\n\)", code, re.S)
        got = [l.split()[0].lower() for l in m.group(1).strip().splitlines()] if m else []
        check(got == [c for c, _ in cols], f"DDL for {t} matches make_sample")
        check(f"COPY INTO {t.upper()} FROM @NLSQL_STAGE/{t}.csv.gz" in code, f"COPY INTO {t}")

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
