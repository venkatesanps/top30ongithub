#!/usr/bin/env python3
"""cash-forecast: a 13-week cash forecast for a small business or household, done in code from
exported files, never from a bank login.

  cash.py template DIR                     write example CSVs to fill in (made-up data)
  cash.py forecast --opening 42000 --start 2027-01-04 --dir DIR [--weeks 13]
          [--late-days 30] [--overdue-lag 14] [--floor 10000] [--unused-days 60] [--json]

DIR holds any of these exports (only the columns named are read):
  invoices.csv   customer,amount,due[,paid]          money owed to you (paid=yes rows are skipped)
  bills.csv      vendor,amount,due[,movable]          money you owe (movable=yes can be moved)
  recurring.csv  name,amount,every,next[,direction][,last_used]
                 every: week, 2weeks, month, quarter, year; direction: in or out (default out)
  bank.csv       date,description,amount              past transactions (negative = out), only for
                                                       spotting price rises and double charges

It prints the week-by-week table (money in, money out, what's left) for a normal case and a bad
case where your biggest customer pays --late-days late, the tightest week, late payers, price
rises, double charges and subscriptions nobody has used, and three ways to fix the tightest week
with the amount next to each. It moves nothing and cancels nothing. Columns that look like account
numbers are refused, and long digit runs in descriptions are masked. Standard library only.
"""
import argparse
import calendar
import csv
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ACCOUNT_COL = re.compile(r"account|acct|routing|iban|card.?(no|num)|sort.?code|swift", re.I)
STEP = {"week": 7, "2weeks": 14, "biweekly": 14}


def die(msg):
    sys.exit(msg)


def d(s, where):
    try:
        return date.fromisoformat(str(s).strip()[:10])
    except ValueError:
        die(f"{where}: '{s}' isn't a date like 2027-01-15")


def money(s, where):
    try:
        return float(str(s).replace("$", "").replace(",", "").strip() or 0)
    except ValueError:
        die(f"{where}: '{s}' isn't an amount")


def mask(text):
    return re.sub(r"\d{8,}", lambda m: "*" * (len(m.group()) - 4) + m.group()[-4:], text)


def rows(path, need):
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:  # Excel adds a BOM
        r = csv.DictReader(f)
        cols = [c.strip() for c in (r.fieldnames or [])]
        bad = [c for c in cols if ACCOUNT_COL.search(c)]
        if bad:
            die(f"{path.name} has a column that looks like account details ({', '.join(bad)}). "
                "Remove it from the export; the forecast doesn't need it.")
        missing = [c for c in need if c not in cols]
        if missing:
            die(f"{path.name} needs columns {', '.join(need)} (missing {', '.join(missing)})")
        return [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in r]


def add_months(day, n):
    m = day.month - 1 + n
    y, m = day.year + m // 12, m % 12 + 1
    return date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def occurrences(first, every, end):
    every = every.lower().strip()
    out, cur, i = [], first, 0
    while cur <= end and i < 400:
        out.append(cur)
        i += 1
        if every in STEP:
            cur = first + timedelta(days=STEP[every] * i)
        elif every in ("month", "monthly"):
            cur = add_months(first, i)
        elif every in ("quarter", "quarterly"):
            cur = add_months(first, 3 * i)
        elif every in ("year", "yearly", "annual"):
            cur = add_months(first, 12 * i)
        else:
            die(f"recurring.csv: every='{every}' should be week, 2weeks, month, quarter or year")
    return out


def load(a):
    src = Path(a.dir)
    start = d(a.start, "--start")
    end = start + timedelta(days=7 * a.weeks - 1)
    flows, notes = [], []  # flow: (date, amount, kind, who, movable)
    invoices = []
    for i, r in enumerate(rows(src / "invoices.csv", ["customer", "amount", "due"]), 2):
        if r.get("paid", "").lower() in ("yes", "y", "true", "1", "paid"):
            continue
        due, amt = d(r["due"], f"invoices.csv line {i}"), money(r["amount"], f"invoices.csv line {i}")
        invoices.append({"customer": r["customer"], "amount": amt, "due": due, "overdue": due < start})
    for i, r in enumerate(rows(src / "bills.csv", ["vendor", "amount", "due"]), 2):
        due = d(r["due"], f"bills.csv line {i}")
        flows.append({"date": max(due, start), "amount": -abs(money(r["amount"], f"bills.csv line {i}")),
                      "kind": "bill", "who": r["vendor"], "movable": r.get("movable", "").lower() in ("yes", "y", "true", "1")})
    subs = []
    for i, r in enumerate(rows(src / "recurring.csv", ["name", "amount", "every", "next"]), 2):
        sign = 1 if r.get("direction", "out").lower() == "in" else -1
        amt = abs(money(r["amount"], f"recurring.csv line {i}"))
        first = d(r["next"], f"recurring.csv line {i}")
        for day in occurrences(first, r["every"], end):
            if day >= start:
                flows.append({"date": day, "amount": sign * amt, "kind": "recurring", "who": r["name"], "movable": False})
        if sign < 0 and r.get("last_used"):
            last = d(r["last_used"], f"recurring.csv line {i}")
            if (start - last).days > a.unused_days:
                subs.append({"name": r["name"], "amount": amt, "every": r["every"], "last_used": last})
    bank = []
    for i, r in enumerate(rows(src / "bank.csv", ["date", "description", "amount"]), 2):
        bank.append({"date": d(r["date"], f"bank.csv line {i}"), "who": mask(r["description"]),
                     "amount": money(r["amount"], f"bank.csv line {i}")})
    if not (invoices or flows):
        die(f"nothing to forecast: put invoices.csv, bills.csv or recurring.csv in {src} (cash.py template shows the format)")
    return start, end, flows, invoices, subs, bank, notes


def biggest_customer(invoices):
    tot = defaultdict(float)
    for inv in invoices:
        tot[inv["customer"]] += inv["amount"]
    return max(tot, key=tot.get) if tot else None


def table(a, start, flows, invoices, late_customer=None):
    weeks = [{"week": w + 1, "starts": start + timedelta(days=7 * w), "in": 0.0, "out": 0.0} for w in range(a.weeks)]
    all_flows = list(flows)
    for inv in invoices:
        when = start + timedelta(days=a.overdue_lag) if inv["overdue"] else inv["due"]
        if inv["customer"] == late_customer:
            when += timedelta(days=a.late_days)
        all_flows.append({"date": when, "amount": inv["amount"], "kind": "invoice", "who": inv["customer"], "movable": False})
    for f in all_flows:
        w = (f["date"] - start).days // 7
        if 0 <= w < a.weeks:
            weeks[w]["in" if f["amount"] > 0 else "out"] += abs(f["amount"])
    bal = a.opening
    for wk in weeks:
        bal += wk["in"] - wk["out"]
        wk["end"] = round(bal, 2)
        wk["in"], wk["out"] = round(wk["in"], 2), round(wk["out"], 2)
    return weeks, all_flows


def flags(bank, invoices, start):
    late = [{"customer": i["customer"], "amount": i["amount"], "due": i["due"].isoformat(),
             "days_late": (start - i["due"]).days} for i in invoices if i["overdue"]]
    by_vendor = defaultdict(list)
    for t in bank:
        if t["amount"] < 0:
            key = re.sub(r"[^a-z]+", " ", t["who"].lower()).strip()[:24]
            by_vendor[key].append(t)
    rises, doubles = [], []
    for key, ts in by_vendor.items():
        ts.sort(key=lambda t: t["date"])
        amts = [abs(t["amount"]) for t in ts]
        if len(amts) >= 3:
            before = statistics.median(amts[:-1])
            if before and amts[-1] > before * 1.05:
                rises.append({"vendor": ts[-1]["who"], "was": round(before, 2), "now": amts[-1],
                              "up_pct": round(100 * (amts[-1] / before - 1), 1), "since": ts[-1]["date"].isoformat()})
        for x, y in zip(ts, ts[1:]):
            if abs(x["amount"]) == abs(y["amount"]) and (y["date"] - x["date"]).days <= 3:
                doubles.append({"vendor": y["who"], "amount": abs(y["amount"]),
                                "dates": [x["date"].isoformat(), y["date"].isoformat()]})
    return late, rises, doubles


def fixes(a, start, weeks, all_flows, invoices, subs, tight):
    t_end = start + timedelta(days=7 * tight)
    out = []
    late_after = sum(i["amount"] for i in invoices if i["overdue"]
                     and start + timedelta(days=a.overdue_lag) >= t_end)
    overdue = sum(i["amount"] for i in invoices if i["overdue"])
    if overdue:
        out.append({"fix": "Chase the overdue invoices", "amount": round(overdue, 2),
                    "helps_tightest_week": round(late_after, 2),
                    "note": "helps that week only if they'd otherwise arrive after it"})
    movable = [f for f in all_flows if f["kind"] == "bill" and f["movable"] and f["date"] < t_end]
    if movable:
        amt = sum(-f["amount"] for f in movable)
        out.append({"fix": "Move the movable bills past week " + str(tight) + ": " +
                    ", ".join(sorted({f["who"] for f in movable})), "amount": round(amt, 2),
                    "helps_tightest_week": round(amt, 2), "note": "ask the vendor first"})
    if subs:
        names = {s["name"] for s in subs}
        before = sum(-f["amount"] for f in all_flows if f["kind"] == "recurring" and f["who"] in names
                     and f["date"] < t_end)
        per = {"week": 52, "2weeks": 26, "biweekly": 26, "month": 12, "monthly": 12, "quarter": 4, "quarterly": 4}
        yearly = sum(s["amount"] * per.get(s["every"].lower(), 1) for s in subs)
        out.append({"fix": "Cancel unused subscriptions: " + ", ".join(sorted(names)), "amount": round(yearly, 2),
                    "helps_tightest_week": round(before, 2),
                    "note": f"not used in {a.unused_days}+ days; saves {yearly:,.0f} a year"})
    out.sort(key=lambda f: -f["helps_tightest_week"])
    return out[:3]


def forecast(a):
    start, end, flows, invoices, subs, bank, _ = load(a)
    big = biggest_customer(invoices)
    normal, all_normal = table(a, start, flows, invoices)
    bad, _ = table(a, start, flows, invoices, late_customer=big)
    t_n = min(normal, key=lambda w: w["end"])
    t_b = min(bad, key=lambda w: w["end"])
    late, rises, doubles = flags(bank, invoices, start)
    fx = fixes(a, start, normal, all_normal, invoices, subs, t_n["week"])
    return {
        "start": start.isoformat(), "end": end.isoformat(), "opening": a.opening, "weeks": a.weeks,
        "floor": a.floor, "biggest_customer": big, "late_days": a.late_days,
        "normal": [{**w, "starts": w["starts"].isoformat()} for w in normal],
        "bad": [{**w, "starts": w["starts"].isoformat()} for w in bad],
        "tightest": {"normal": {"week": t_n["week"], "end": t_n["end"]}, "bad": {"week": t_b["week"], "end": t_b["end"]}},
        "late_payers": late, "price_rises": rises, "double_charges": doubles,
        "unused": [{**s, "last_used": s["last_used"].isoformat()} for s in subs], "fixes": fx,
        "assumptions": [
            f"Opening balance {a.opening:,.2f} on {start.isoformat()}, from you (check it against the bank).",
            "Invoices are paid on their due date; overdue ones arrive "
            f"{a.overdue_lag} days after the start.",
            f"Bad case: {big or 'no customer'} pays {a.late_days} days late on every open invoice.",
            "Overdue bills are paid in week 1. Recurring items repeat on their schedule.",
            "Only what's in the files is counted: no taxes, payroll or sales unless you listed them.",
        ],
    }


def show(r):
    out = [f"13-week cash, {r['start']} to {r['end']} (opening {r['opening']:,.0f})", "",
           f"{'week':>4}  {'starts':10}  {'in':>10}  {'out':>10}  {'left':>10}  {'left if ' + (r['biggest_customer'] or '-')[:14] + ' is late':>28}"]
    for n, b in zip(r["normal"], r["bad"]):
        mark = "  <- tightest" if n["week"] == r["tightest"]["normal"]["week"] else ""
        low = "  below floor" if r["floor"] and n["end"] < r["floor"] else ""
        out.append(f"{n['week']:>4}  {n['starts']:10}  {n['in']:>10,.0f}  {n['out']:>10,.0f}  {n['end']:>10,.0f}  "
                   f"{b['end']:>28,.0f}{mark}{low}")
    tn, tb = r["tightest"]["normal"], r["tightest"]["bad"]
    out += ["", f"Tightest week: {tn['week']}, {tn['end']:,.0f} left "
                f"(bad case: week {tb['week']}, {tb['end']:,.0f})"]
    if tb["end"] < 0 or tn["end"] < 0:
        out.append("  The balance goes below zero in the forecast.")
    if r["fixes"]:
        out.append("\nWays to fix the tightest week (you decide; nothing is moved or cancelled):")
        for f in r["fixes"]:
            out.append(f"  - {f['fix']}: +{f['helps_tightest_week']:,.0f} by week {tn['week']} ({f['note']})")
    if r["late_payers"]:
        out.append("\nLate payers: " + "; ".join(f"{x['customer']} {x['amount']:,.0f}, {x['days_late']} days late"
                                                for x in r["late_payers"]))
    if r["price_rises"]:
        out.append("Price rises: " + "; ".join(f"{x['vendor']} up {x['up_pct']}% ({x['was']:,.2f} -> {x['now']:,.2f})"
                                               for x in r["price_rises"]))
    if r["double_charges"]:
        out.append("Possible double charges: " + "; ".join(f"{x['vendor']} {x['amount']:,.2f} on {' and '.join(x['dates'])}"
                                                           for x in r["double_charges"]))
    if r["unused"]:
        out.append("Not used lately: " + "; ".join(f"{x['name']} {x['amount']:,.2f}/{x['every']} (last used {x['last_used']})"
                                                   for x in r["unused"]))
    out.append("\nAssumptions (check these with your accountant):")
    out += [f"  - {x}" for x in r["assumptions"]]
    out.append("General information, not financial advice.")
    return "\n".join(out)


TEMPLATES = {
    "invoices.csv": "customer,amount,due,paid\nNorthwind,12000,2027-01-20,\nContoso,8000,2026-12-15,\nContoso,9500,2027-02-10,\n",
    "bills.csv": "vendor,amount,due,movable\nLandlord,6500,2027-01-05,no\nLaptop order,4000,2027-02-24,yes\n",
    "recurring.csv": "name,amount,every,next,direction,last_used\nPayroll,9000,2weeks,2027-01-08,out,\n"
                     "Card sales,5200,week,2027-01-08,in,\nDesign tool,90,month,2027-01-12,out,2026-09-30\n",
    "bank.csv": "date,description,amount\n2026-10-03,Hosting Co,-200\n2026-11-03,Hosting Co,-200\n2026-12-03,Hosting Co,-236\n"
                "2026-12-10,Office supplies,-48.20\n2026-12-11,Office supplies,-48.20\n",
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("template")
    t.add_argument("dir")
    f = sub.add_parser("forecast")
    f.add_argument("--dir", default=".")
    f.add_argument("--opening", type=float, required=True)
    f.add_argument("--start", default=date.today().isoformat())
    f.add_argument("--weeks", type=int, default=13)
    f.add_argument("--late-days", type=int, default=30)
    f.add_argument("--overdue-lag", type=int, default=14)
    f.add_argument("--floor", type=float, default=0.0)
    f.add_argument("--unused-days", type=int, default=60)
    f.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "template":
        p = Path(a.dir)
        p.mkdir(parents=True, exist_ok=True)
        for name, text in TEMPLATES.items():
            if (p / name).exists():
                print(f"kept {name} (already there)")
            else:
                (p / name).write_text(text)
                print(f"wrote {p / name} (made-up example rows: replace them)")
        return 0
    if not 1 <= a.weeks <= 52:
        die("--weeks is 1 to 52")
    r = forecast(a)
    print(json.dumps(r, indent=1) if a.json else show(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
