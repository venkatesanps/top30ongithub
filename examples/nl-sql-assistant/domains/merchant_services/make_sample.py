#!/usr/bin/env python3
"""Synthetic merchant services (card acquiring) data for the NL->SQL assistant.

Everything here is invented: company and location names, contacts (example.com emails, 555
phone numbers), tax IDs and bank accounts. IDs carry a prefix (LOC-, CO-, TXN-...) so no value
looks like a card or account number. The same seed always gives the same data, so the evals in
evals.json have fixed answers.

    python3 make_sample.py merchant.db            # SQLite file for the local demo and the tests
    python3 make_sample.py --csv out/             # one CSV per table, to load into Snowflake

Covers 2026-09-01 to 2026-11-30. Simplifications: conveyed sales (brands that fund the merchant
directly) carry no acquirer fees; refunds carry no fees; one funding row per company per day.
"""
import argparse
import csv
import datetime as dt
import random
import sqlite3
from pathlib import Path

SEED = 20261130
START, DAYS = dt.date(2026, 9, 1), 91

TABLES = {
    "dim_merchant_hierarchy": [
        ("location_id", "TEXT"), ("location_name", "TEXT"), ("business_unit_id", "TEXT"), ("business_unit_name", "TEXT"),
        ("company_id", "TEXT"), ("company_name", "TEXT"), ("org_id", "TEXT"), ("org_name", "TEXT"), ("mcc", "TEXT"),
        ("mcc_description", "TEXT"), ("city", "TEXT"), ("state", "TEXT"), ("status", "TEXT"), ("risk_tier", "TEXT"),
        ("pricing_plan", "TEXT"), ("open_date", "DATE")],
    "dim_company_contact": [
        ("company_id", "TEXT"), ("owner_name", "TEXT"), ("owner_email", "TEXT"), ("owner_phone", "TEXT"),
        ("tax_id", "TEXT"), ("bank_account_number", "TEXT")],
    "fct_authorization": [
        ("auth_id", "TEXT"), ("auth_date", "DATE"), ("location_id", "TEXT"), ("card_brand", "TEXT"), ("card_type", "TEXT"),
        ("entry_mode", "TEXT"), ("amount", "REAL"), ("is_approved", "INTEGER"), ("decline_reason", "TEXT")],
    "fct_settled_transaction": [
        ("txn_id", "TEXT"), ("auth_id", "TEXT"), ("location_id", "TEXT"), ("settle_date", "DATE"), ("txn_type", "TEXT"),
        ("card_brand", "TEXT"), ("card_type", "TEXT"), ("entry_mode", "TEXT"), ("amount", "REAL"), ("settlement_type", "TEXT"),
        ("interchange_fee", "REAL"), ("network_fee", "REAL"), ("processor_fee", "REAL"), ("downgrade_reason", "TEXT")],
    "fct_chargeback": [
        ("chargeback_id", "TEXT"), ("txn_id", "TEXT"), ("location_id", "TEXT"), ("received_date", "DATE"),
        ("reason_category", "TEXT"), ("amount", "REAL"), ("status", "TEXT")],
    "fct_funding": [
        ("funding_id", "TEXT"), ("company_id", "TEXT"), ("funding_date", "DATE"), ("settled_sales", "REAL"), ("refunds", "REAL"),
        ("chargebacks", "REAL"), ("fees", "REAL"), ("reserve_hold", "REAL"), ("net_deposit", "REAL")],
}

ORGS = [("ORG-1", "Harbor Retail Group"), ("ORG-2", "Juniper Hospitality"), ("ORG-3", "Quill Online Holdings")]
COMPANIES = [  # company_id, name, org, mcc, mcc description, risk tier, pricing plan, online share, conveys amex
    ("CO-01", "Bluefin Grocers", "ORG-1", "5411", "Grocery stores", "LOW", "INTERCHANGE_PLUS", 0.05, False),
    ("CO-02", "Copper Kettle Cafes", "ORG-2", "5814", "Fast food restaurants", "LOW", "FLAT", 0.10, False),
    ("CO-03", "Driftwood Outfitters", "ORG-1", "5651", "Family clothing stores", "MEDIUM", "TIERED", 0.35, True),
    ("CO-04", "Elm Street Pharmacy", "ORG-1", "5912", "Drug stores and pharmacies", "LOW", "INTERCHANGE_PLUS", 0.08, False),
    ("CO-05", "Fernway Hotels", "ORG-2", "7011", "Hotels and lodging", "MEDIUM", "INTERCHANGE_PLUS", 0.45, True),
    ("CO-06", "Glowbox Electronics", "ORG-3", "5732", "Electronics stores", "HIGH", "TIERED", 0.80, True),
    ("CO-07", "Hollow Pine Books", "ORG-3", "5942", "Book stores", "MEDIUM", "FLAT", 0.70, False),
    ("CO-08", "Ironleaf Fitness", "ORG-2", "7997", "Clubs and memberships", "HIGH", "TIERED", 0.60, False),
]
CITIES = [("Dallas", "TX"), ("Austin", "TX"), ("Houston", "TX"), ("Denver", "CO"), ("Phoenix", "AZ"), ("Atlanta", "GA"),
          ("Chicago", "IL"), ("Columbus", "OH"), ("Seattle", "WA"), ("Raleigh", "NC")]
BRANDS = [("VISA", 0.55), ("MASTERCARD", 0.28), ("AMEX", 0.10), ("DISCOVER", 0.07)]
CARD_TYPES = [("CREDIT", 0.55), ("DEBIT", 0.40), ("PREPAID", 0.05)]
DECLINES = [("INSUFFICIENT_FUNDS", 0.40), ("DO_NOT_HONOR", 0.25), ("SUSPECTED_FRAUD", 0.12), ("EXPIRED_CARD", 0.10),
            ("INVALID_CVV", 0.13)]
CB_REASONS = [("FRAUD", 0.45), ("CONSUMER_DISPUTE", 0.30), ("PROCESSING_ERROR", 0.15), ("AUTHORIZATION", 0.10)]
INTERCHANGE = {"CREDIT": 0.0175, "DEBIT": 0.0080, "PREPAID": 0.0110}
MARKUP = {"INTERCHANGE_PLUS": 0.0025, "TIERED": 0.0060, "FLAT": 0.0045}
TICKET = {"5411": 58, "5814": 14, "5651": 72, "5912": 31, "7011": 240, "5732": 310, "5942": 26, "7997": 55}
FIRST = ["Avery", "Jordan", "Riley", "Morgan", "Casey", "Quinn", "Rowan", "Skyler"]
LAST = ["Lindqvist", "Okafor", "Marchetti", "Tanaka", "Delacroix", "Brennan", "Vasquez", "Holloway"]


def pick(rng, weighted):
    r, acc = rng.random(), 0.0
    for v, w in weighted:
        acc += w
        if r < acc:
            return v
    return weighted[-1][0]


def generate(seed=SEED):
    rng = random.Random(seed)
    data = {t: [] for t in TABLES}
    orgs = dict(ORGS)
    locations = []
    for ci, (co, name, org, mcc, mccd, risk, plan, online, amex_conveyed) in enumerate(COMPANIES):
        f, l = FIRST[ci], LAST[ci]
        data["dim_company_contact"].append((co, f"{f} {l}", f"{f.lower()}.{l.lower()}@example.com",
                                            f"555-01{ci:02d}", f"TAX-{9100 + ci * 37}", f"ACCT-{40000 + ci * 1013}"))
        for b in range(2):
            bu = f"{co}-BU{b + 1}"
            bu_name = f"{name} {'East' if b == 0 else 'West'}"
            for k in range(3 + (ci + b) % 3):
                n = len(locations) + 1
                city, state = CITIES[(ci * 3 + b * 5 + k) % len(CITIES)]
                loc = f"LOC-{n:03d}"
                ecom = k == 0 and online >= 0.5
                status = "CLOSED" if n % 17 == 0 else "ACTIVE"
                opened = START - dt.timedelta(days=200 + 37 * n)
                row = (loc, f"{name} {'Online' if ecom else city} #{k + 1}", bu, bu_name, co, name, org, orgs[org], mcc, mccd,
                       city, state, status, risk, plan, opened.isoformat())
                data["dim_merchant_hierarchy"].append(row)
                locations.append({"loc": loc, "co": co, "mcc": mcc, "plan": plan, "online": 0.97 if ecom else online * 0.4,
                                  "risk": risk, "amex_conveyed": amex_conveyed, "closed": status == "CLOSED"})
    auth_n = txn_n = cb_n = 0
    funding = {}
    for d in range(DAYS):
        day = START + dt.timedelta(days=d)
        for L in locations:
            if L["closed"] and d > 30:
                continue
            volume = rng.randint(4, 12) + (6 if day.weekday() >= 4 else 0)
            for _ in range(volume):
                auth_n += 1
                brand, ctype = pick(rng, BRANDS), pick(rng, CARD_TYPES)
                cnp = rng.random() < L["online"]
                mode = (pick(rng, [("ECOMMERCE", 0.85), ("KEYED", 0.15)]) if cnp else
                        pick(rng, [("CHIP", 0.45), ("CONTACTLESS", 0.45), ("SWIPED", 0.10)]))
                amount = round(max(1.0, rng.gauss(TICKET[L["mcc"]], TICKET[L["mcc"]] * 0.35)), 2)
                decline_p = 0.04 + (0.05 if cnp else 0) + (0.04 if L["risk"] == "HIGH" else 0) + (0.03 if ctype == "PREPAID" else 0)
                approved = rng.random() >= decline_p
                aid = f"AUTH-{auth_n:07d}"
                data["fct_authorization"].append((aid, day.isoformat(), L["loc"], brand, ctype, mode, amount,
                                                  1 if approved else 0, None if approved else pick(rng, DECLINES)))
                if not approved:
                    continue
                settle = day + dt.timedelta(days=1 if day.weekday() < 4 else 7 - day.weekday())
                if settle >= START + dt.timedelta(days=DAYS):
                    continue
                conveyed = brand == "AMEX" and L["amex_conveyed"]
                if conveyed:
                    ic = nf = pf = 0.0
                    downgrade = None
                else:
                    downgrade = None
                    rate = INTERCHANGE[ctype] + (0.0030 if cnp else 0)
                    if mode == "KEYED" or (ctype == "CREDIT" and rng.random() < 0.04):
                        downgrade = "KEYED_ENTRY" if mode == "KEYED" else "LATE_SETTLEMENT"
                        rate += 0.0060
                    ic = round(amount * rate + 0.10, 2)
                    nf = round(amount * 0.0014, 2)
                    pf = round(amount * MARKUP[L["plan"]] + 0.05, 2)
                txn_n += 1
                tid = f"TXN-{txn_n:07d}"
                stype = "CONVEYED" if conveyed else "SETTLED"
                data["fct_settled_transaction"].append((tid, aid, L["loc"], settle.isoformat(), "SALE", brand, ctype, mode, amount,
                                                        stype, ic, nf, pf, downgrade))
                key = (L["co"], settle.isoformat())
                f = funding.setdefault(key, [0.0, 0.0, 0.0, 0.0])
                if not conveyed:
                    f[0] += amount
                    f[3] += ic + nf + pf
                if rng.random() < 0.035:  # refund a few days later
                    rday = settle + dt.timedelta(days=rng.randint(2, 20))
                    if rday < START + dt.timedelta(days=DAYS):
                        txn_n += 1
                        ramt = amount if rng.random() < 0.7 else round(amount * rng.uniform(0.2, 0.8), 2)
                        data["fct_settled_transaction"].append((f"TXN-{txn_n:07d}", aid, L["loc"], rday.isoformat(), "REFUND",
                                                                brand, ctype, mode, ramt, stype, 0.0, 0.0, 0.0, None))
                        if not conveyed:
                            funding.setdefault((L["co"], rday.isoformat()), [0.0, 0.0, 0.0, 0.0])[1] += ramt
                cb_p = 0.002 + (0.006 if cnp else 0) + (0.004 if L["risk"] == "HIGH" else 0)
                if rng.random() < cb_p:
                    cday = settle + dt.timedelta(days=rng.randint(10, 60))
                    if cday < START + dt.timedelta(days=DAYS):
                        cb_n += 1
                        reason = pick(rng, CB_REASONS)
                        status = "OPEN" if (START + dt.timedelta(days=DAYS) - cday).days < 20 else pick(rng, [("WON", 0.4), ("LOST", 0.6)])
                        data["fct_chargeback"].append((f"CB-{cb_n:05d}", tid, L["loc"], cday.isoformat(), reason, amount, status))
                        if not conveyed:
                            funding.setdefault((L["co"], cday.isoformat()), [0.0, 0.0, 0.0, 0.0])[2] += amount
    for i, ((co, day), (sales, refunds, cbs, fees)) in enumerate(sorted(funding.items()), 1):
        risk = next(c[5] for c in COMPANIES if c[0] == co)
        reserve = round(sales * (0.05 if risk == "HIGH" else 0.0), 2)
        sales, refunds, cbs, fees = round(sales, 2), round(refunds, 2), round(cbs, 2), round(fees, 2)
        data["fct_funding"].append((f"FUND-{i:05d}", co, day, sales, refunds, cbs, fees, reserve,
                                    round(sales - refunds - cbs - fees - reserve, 2)))
    return data


def build(path, seed=SEED):
    path = Path(path)
    if path.exists():
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = generate(seed)
    con = sqlite3.connect(path)
    for t, cols in TABLES.items():
        con.execute(f"CREATE TABLE {t} ({', '.join(f'{c} {ty}' for c, ty in cols)})")
        con.executemany(f"INSERT INTO {t} VALUES ({', '.join('?' * len(cols))})", data[t])
    con.commit()
    con.close()
    return {t: len(rows) for t, rows in data.items()}


def write_csv(outdir, seed=SEED):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    data = generate(seed)
    for t, cols in TABLES.items():
        with (out / f"{t}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow([c for c, _ in cols])
            w.writerows(data[t])
    return {t: len(rows) for t, rows in data.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", nargs="?", default="merchant.db")
    ap.add_argument("--csv", metavar="DIR", help="write one CSV per table instead of a SQLite file")
    a = ap.parse_args()
    counts = write_csv(a.csv) if a.csv else build(a.db)
    print(", ".join(f"{t}: {n:,}" for t, n in counts.items()))
