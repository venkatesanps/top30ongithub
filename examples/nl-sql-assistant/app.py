"""Streamlit front end for the NL->SQL assistant.

    pip install streamlit sqlglot anthropic          # + snowflake-connector-python for Snowflake
    export ANTHROPIC_API_KEY=...                       # or pick Bedrock in the sidebar
    streamlit run examples/nl-sql-assistant/app.py
"""
import copy
import os
import sys
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "sample"))

from nlsql import db, schema, domain as domains  # noqa: E402
from nlsql.assistant import Assistant  # noqa: E402
from nlsql.llm import ClaudeSQL, DEFAULT_MODEL  # noqa: E402

st.set_page_config(page_title="Ask your data", layout="wide")
st.title("Ask your data")
st.caption("Plain English in, read-only SQL out. Every query is parsed and checked before it runs, "
           "on a read-only connection.")

packs = sorted(d.name for d in domains.DOMAINS.iterdir() if (d / "domain.json").exists())

with st.sidebar:
    st.header("Business definitions")
    pack = st.selectbox("Domain pack", ["(none)"] + packs,
                        help="Metric definitions, rules and examples sent with the schema, e.g. merchant_services.")
    dom = domains.load(pack) if pack != "(none)" else None
    st.header("Database")
    kind = st.radio("Source", ["SQLite", "Snowflake"], horizontal=True)
    if kind == "SQLite":
        default_db = dom.folder / dom.sample_db if dom and dom.sample_db else HERE / "sample" / "shop.db"
        path = st.text_input("SQLite file", str(default_db))
        conn_args = ("sqlite", path)
    else:
        conn_name = st.text_input("Connection (connections.toml)", "")
        role = st.text_input("Read-only role", "")
        database = st.text_input("Database", "")
        sf_schema = st.text_input("Schema", "")
        warehouse = st.text_input("Warehouse (optional)", "")
        scan_gb = st.number_input("Max scan (GB, EXPLAIN estimate; 0 = no check)", 0.0, 10000.0, 10.0, step=1.0)
        conn_args = ("snowflake", conn_name, role, database, sf_schema, warehouse or None, scan_gb)
    st.header("Model")
    provider = st.radio("Provider", ["anthropic", "bedrock"], horizontal=True,
                        help="Bedrock keeps traffic in your AWS account (AWS credentials, Bedrock model id).")
    model = st.text_input("Model", DEFAULT_MODEL if provider == "anthropic" else os.environ.get("NLSQL_BEDROCK_MODEL", ""))
    explain = st.radio("Explanation", ["sample", "facts", "none"],
                       help="sample: facts + up to 20 rows, personal values masked. facts: no rows. none: no second call.")
    max_rows = st.number_input("Max rows", 10, 10000, 1000, step=100)


@st.cache_resource(show_spinner="Reading the schema...")
def connect(args):
    if args[0] == "sqlite":
        p = Path(args[1]).expanduser()
        if not p.exists() and p.name == "shop.db":
            import make_sample
            make_sample.build(p)
        elif not p.exists() and dom and p.name == dom.sample_db:
            import importlib.util
            spec = importlib.util.spec_from_file_location("domain_sample", dom.folder / "make_sample.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.build(p)
        r = db.SQLiteRunner(p)
        return r, schema.describe_sqlite(r)
    _, conn_name, role, database, sf_schema, warehouse, scan_gb = args
    r = db.SnowflakeRunner(connection_name=conn_name or None, role=role, warehouse=warehouse,
                           max_scan_bytes=int(scan_gb * 1e9) or None)
    return r, schema.describe_snowflake(r, database, sf_schema)


try:
    runner, sch = connect(conn_args)
    sch = copy.deepcopy(sch)  # the cached schema stays plain; the pack is applied per run
    context = ""
    if dom:
        missing = dom.missing_tables(sch)
        if missing:
            st.warning(f"The {dom.name} pack describes tables this connection can't see: {', '.join(missing)}")
        dom.apply(sch)
        context = dom.context_text(sch)
except Exception as e:  # show the reason, don't crash the page
    st.error(f"Can't connect: {e}")
    st.stop()

with st.expander(f"Schema sent to the model ({len(sch.tables)} tables, {len(sch.sensitive)} sensitive columns)"):
    st.code(sch.text(), language="sql")
    st.caption("Names, types and descriptions only. Values from [sensitive] columns are never sent.")
if context:
    with st.expander(f"Business definitions sent with it ({dom.title or dom.name})"):
        st.code(context, language="text")


def render(res):
    st.code(res.sql or "-", language="sql")
    if res.intent:
        st.caption(res.intent)
    for w in res.warnings:
        st.warning(w)
    if not res.ok:
        st.error("Refused or failed: " + "; ".join(res.problems))
        return
    st.dataframe([dict(zip(res.columns, r)) for r in res.rows], width="stretch")
    st.info(res.explanation)
    st.caption(f"{res.attempts} attempt(s), {res.seconds:.1f}s")


audit = Path("~/.nl-sql-assistant/audit.jsonl").expanduser()
q = st.text_input("Question", placeholder=(dom.examples[0]["question"] if dom and dom.examples
                                          else "Show top 5 products by revenue"))
if st.button("Ask", type="primary", disabled=not q):
    try:
        llm = ClaudeSQL(model=model, provider=provider)
    except Exception as e:
        st.error(f"Model not available: {e}")
        st.stop()
    with st.spinner("Writing and checking SQL..."):
        res = Assistant(runner, sch, llm, explain=explain, max_rows=int(max_rows), audit_path=audit, context=context).ask(q)
    render(res)

with st.expander("Run your own SQL (no model call)"):
    starter = (dom.render(dom.examples[0]["sql"], sch) if dom and dom.examples
               else "SELECT category, COUNT(*) AS products FROM products GROUP BY category")
    own = st.text_area("SQL", starter)
    if st.button("Check and run"):
        render(Assistant(runner, sch, llm=None, max_rows=int(max_rows), audit_path=audit).run_sql(own))
