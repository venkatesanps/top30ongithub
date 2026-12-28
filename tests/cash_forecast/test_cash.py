#!/usr/bin/env python3
"""cash-forecast: the 13-week table matches a hand calculation, the bad case moves only the biggest
customer, the flags and fixes come out right, and account-number columns are refused."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/top30-finance/skills/cash-forecast"
sys.path.insert(0, str(SKILL / "scripts"))
import cash  # noqa: E402

FAIL = []


def ok(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL", msg)


def run(*args):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        try:
            code = cash.main(list(args))
        except SystemExit as e:
            code = e.code
    return code, buf.getvalue()


tmp = Path(tempfile.mkdtemp(prefix="cash-test-"))
try:
    data = tmp / "d"
    run("template", str(data))
    for f in ("invoices.csv", "bills.csv", "recurring.csv", "bank.csv"):
        ok((data / f).is_file(), f"template wrote {f}")
    code, out = run("forecast", "--dir", str(data), "--opening", "20000", "--start", "2027-01-04", "--json")
    r = json.loads(out)
    n, b = r["normal"], r["bad"]
    ok(len(n) == 13 and n[0]["starts"] == "2027-01-04" and n[12]["starts"] == "2027-03-29", "13 weeks from the start")
    # week 1: card sales 5,200 in; rent 6,500 + payroll 9,000 out
    ok(n[0]["in"] == 5200 and n[0]["out"] == 15500 and n[0]["end"] == 9700, f"week 1 by hand: {n[0]}")
    # week 3: card sales + Northwind 12,000 (due Jan 20) + Contoso overdue 8,000 (14 days after start)
    ok(n[2]["in"] == 25200 and n[2]["end"] == 31010, f"week 3 by hand: {n[2]}")
    ok(r["biggest_customer"] == "Contoso", "biggest customer by open invoices (8,000 + 9,500)")
    ok(b[2]["end"] == n[2]["end"] - 8000, "bad case: Contoso's overdue invoice moves 30 days later")
    ok(b[5]["end"] == n[5]["end"] - 17500, "bad case: both Contoso invoices late by week 6")
    ok(b[9]["end"] == n[9]["end"], "bad case catches up once the late money lands")
    ok(n[-1]["end"] == round(20000 + sum(w["in"] - w["out"] for w in n), 2), "the running balance adds up")
    ok(r["tightest"]["normal"] == {"week": 1, "end": 9700.0}, f"tightest week {r['tightest']}")
    ok(r["late_payers"] == [{"customer": "Contoso", "amount": 8000.0, "due": "2026-12-15", "days_late": 20}],
       f"late payers {r['late_payers']}")
    ok(r["price_rises"] and r["price_rises"][0]["up_pct"] == 18.0, f"hosting up 18%: {r['price_rises']}")
    ok(r["double_charges"] and r["double_charges"][0]["amount"] == 48.2, "double charge within 3 days")
    ok([u["name"] for u in r["unused"]] == ["Design tool"], "unused subscription")
    fx = {f["fix"].split(":")[0]: f for f in r["fixes"]}
    ok(fx["Chase the overdue invoices"]["helps_tightest_week"] == 8000, f"chase fix {fx}")
    ok(fx["Cancel unused subscriptions"]["amount"] == 1080 and "1,080 a year" in fx["Cancel unused subscriptions"]["note"],
       "unused tool saves 90 x 12 a year")

    # a later tight week makes a movable bill a fix
    (data / "bills.csv").write_text("vendor,amount,due,movable\nLandlord,6500,2027-01-05,no\n"
                                    "Laptop order,4000,2027-02-24,yes\nTax,60000,2027-03-02,no\n")
    code, out = run("forecast", "--dir", str(data), "--opening", "20000", "--start", "2027-01-04", "--json")
    r = json.loads(out)
    ok(r["tightest"]["normal"]["week"] == 9, f"the tax bill makes week 9 the tightest {r['tightest']}")
    ok(any(f["fix"].startswith("Move the movable bills") and f["helps_tightest_week"] == 4000 for f in r["fixes"]),
       f"moving the laptop order helps week 9 by 4,000: {r['fixes']}")
    code, text = run("forecast", "--dir", str(data), "--opening", "20000", "--start", "2027-01-04", "--floor", "10000")
    ok("below floor" in text and "below zero" in text and "not financial advice" in text, "plain output warns and disclaims")

    # privacy and input checks
    (data / "bank.csv").write_text("date,description,amount,account_number\n2026-12-01,x,-1,123456789\n")
    code, _ = run("forecast", "--dir", str(data), "--opening", "1", "--start", "2027-01-04")
    ok(code not in (0, None), "an account-number column is refused")
    ok(cash.mask("CARD 4111111111111111 PAYMENT") == "CARD ************1111 PAYMENT", "long digit runs masked")
    empty = tmp / "empty"
    empty.mkdir()
    code, _ = run("forecast", "--dir", str(empty), "--opening", "1")
    ok(code not in (0, None), "nothing to forecast is an error, not an empty table")
    ok(cash.occurrences(cash.date(2027, 1, 31), "month", cash.date(2027, 4, 30))[1] == cash.date(2027, 2, 28),
       "monthly on the 31st falls on the last day of shorter months")

    md = (SKILL / "SKILL.md").read_text()
    desc = md.split("description:", 1)[1].split("\n", 1)[0]
    ok(len(desc) <= 1024 and "Use when" in desc and "not financial advice" in md, "description and disclaimer")
    src = (SKILL / "scripts/cash.py").read_text()
    for banned in ("import requests", "urllib", "socket", "subprocess"):
        ok(banned not in src, f"no network or process code: {banned}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"cash_forecast: {len(FAIL)} failures")
sys.exit(1 if FAIL else 0)
