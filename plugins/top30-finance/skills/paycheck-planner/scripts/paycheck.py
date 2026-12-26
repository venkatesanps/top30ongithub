#!/usr/bin/env python3
"""paycheck-planner: deterministic US federal paycheck math for one tax year, from a sourced limits file.

  paycheck.py plan --status single|mfj|hoh --wages 120000 [options]   the plan, in plain numbers
  paycheck.py limits [--year 2027]                                      every figure and its source
  paycheck.py check [--year 2027]                                       does every figure name a source?

plan computes federal income tax (ordinary brackets, long-term gains stacked on top, NIIT),
marginal and effective rates, per-paycheck 401(k) and HSA amounts, payroll-tax savings with the
Social Security wage base and Additional Medicare Tax applied, the Roth-only catch-up rule, the
Roth IRA amount allowed at your MAGI, 401(k) room left after another employer this year, and the
room left in the 0% capital-gains band. State taxes, credits, itemizing and AMT are not modelled.
Standard library only; nothing is sent anywhere. General information, not tax advice.
"""
import argparse
import json
import math
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
STATUSES = ("single", "mfj", "hoh")


def load(year):
    p = DATA / f"us-{year}.json"
    if not p.exists():
        sys.exit(f"no limits file for {year}: add data/us-{year}.json with a source for every figure")
    return json.loads(p.read_text())


def r2(x):
    return round(x + 0.0, 2)


# ---------- tax ----------

def ordinary_tax(L, status, taxable):
    rates, cuts = L["brackets"]["rates"], L["brackets"][status]
    tax, lo = 0.0, 0.0
    for rate, hi in zip(rates, cuts + [math.inf]):
        if taxable > lo:
            tax += (min(taxable, hi) - lo) * rate
        lo = hi
    return tax


def marginal_rate(L, status, taxable):
    rates, cuts = L["brackets"]["rates"], L["brackets"][status]
    for rate, hi in zip(rates, cuts + [math.inf]):
        if taxable < hi:
            return rate, (hi - taxable if hi != math.inf else None)
    return rates[-1], None


def federal_tax(L, status, agi, ltcg):
    """Income tax with long-term gains and qualified dividends stacked on top of ordinary income."""
    taxable = max(0.0, agi - L["standard_deduction"][status])
    gains = min(max(0.0, ltcg), taxable)
    ordinary = taxable - gains
    cg = L["capital_gains"]
    zero, fifteen = cg["zero_max"][status], cg["fifteen_max"][status]
    at0 = max(0.0, min(taxable, zero) - ordinary)
    at15 = max(0.0, min(taxable, fifteen) - max(ordinary, zero))
    at20 = gains - at0 - at15
    tax = ordinary_tax(L, status, ordinary) + 0.15 * at15 + 0.20 * at20
    return {"taxable": taxable, "ordinary_taxable": ordinary, "gains_0": at0, "gains_15": at15, "gains_20": at20,
            "tax": tax}


def niit(L, status, magi, investment_income):
    return L["niit"]["rate"] * max(0.0, min(investment_income, magi - L["niit"]["threshold"][status]))


def employee_payroll_tax(L, status, fica_wages, household_wages):
    """Social Security up to the wage base, Medicare on everything, Additional Medicare over the threshold."""
    p, am = L["payroll"], L["additional_medicare"]
    ss = p["ss_rate"] * min(fica_wages, p["ss_wage_base"])
    med = p["medicare_rate"] * fica_wages
    extra = am["rate"] * max(0.0, household_wages - am["threshold"][status])
    return ss + med + extra


# ---------- limits ----------

def k401_limit(L, age):
    k = L["k401"]
    catch = k["catch_up_60_63"] if 60 <= age <= 63 else k["catch_up_50"] if age >= 50 else 0
    return k["deferral"], catch


def hsa_limit(L, coverage, age):
    if coverage == "none":
        return 0
    return L["hsa"][coverage] + (L["hsa_catch_up_55"]["value"] if age >= 55 else 0)


def roth_ira_allowed(L, status, age, magi, compensation):
    ira = L["ira"]
    limit = ira["limit"] + (ira["catch_up_50"] if age >= 50 else 0)
    lo, hi = ira["roth_phaseout"][status]
    if magi <= lo:
        allowed = limit
    elif magi >= hi:
        allowed = 0
    else:
        rr = L["roth_ira_rounding"]
        allowed = math.ceil(limit * (hi - magi) / (hi - lo) / rr["round_up_to"]) * rr["round_up_to"]
        allowed = max(allowed, rr["minimum"])
    return min(allowed, max(0.0, compensation)), limit, (lo, hi)


# ---------- plan ----------

def amount(arg, cap):
    if arg in (None, "", "0"):
        return 0.0
    if str(arg).lower() == "max":
        return float(cap)
    v = float(arg)
    if v < 0:
        sys.exit("amounts can't be negative")
    return v


def plan(a):
    L = load(a.year)
    if a.status == "mfj" and a.spouse_wages is None:
        a.spouse_wages = 0.0
    spouse = a.spouse_wages or 0.0
    gross = a.wages + spouse + a.other_income + a.ltcg
    base, catch = k401_limit(L, a.age)
    room = max(0.0, base + catch - a.already_deferred)
    catch_up_assumed_pretax = catch > 0 and a.prior_year_fica_wages is None and not a.roth_401k
    roth_catch_up = catch > 0 and a.prior_year_fica_wages is not None and \
        a.prior_year_fica_wages > L["k401"]["roth_catch_up_wage_threshold"]
    pretax_cap = max(0.0, min(room, base - a.already_deferred if roth_catch_up else room)) if not a.roth_401k else 0.0
    k401 = amount(a.k401, room)
    if k401 > room:
        sys.exit(f"--k401 {k401:,.0f} is over the {room:,.0f} left this year (limit {base + catch:,.0f}"
                 f"{f', {a.already_deferred:,.0f} already deferred elsewhere' if a.already_deferred else ''})")
    k401_pretax = 0.0 if a.roth_401k else min(k401, pretax_cap)
    k401_roth = k401 - k401_pretax
    hsa_cap = max(0.0, hsa_limit(L, a.hsa_coverage, a.age) - a.employer_hsa)
    hsa = amount(a.hsa, hsa_cap)
    if hsa > hsa_cap:
        sys.exit(f"--hsa {hsa:,.0f} is over the {hsa_cap:,.0f} you can add (limit "
                 f"{hsa_limit(L, a.hsa_coverage, a.age):,.0f} minus employer {a.employer_hsa:,.0f})")
    periods = a.remaining_periods or a.pay_periods

    agi_before = gross
    agi_after = gross - k401_pretax - hsa
    t0, t1 = federal_tax(L, a.status, agi_before, a.ltcg), federal_tax(L, a.status, agi_after, a.ltcg)
    invest = a.ltcg + a.other_income
    n0 = niit(L, a.status, agi_before, invest)
    n1 = niit(L, a.status, agi_after, invest)
    household = a.wages + (spouse if a.status == "mfj" else 0)
    p0 = employee_payroll_tax(L, a.status, a.wages, household)
    p1 = employee_payroll_tax(L, a.status, a.wages - hsa, household - hsa)
    rate, headroom = marginal_rate(L, a.status, t1["ordinary_taxable"])
    roth, roth_limit, (lo, hi) = roth_ira_allowed(L, a.status, a.age, agi_after, a.wages + spouse)
    zero_room = max(0.0, L["capital_gains"]["zero_max"][a.status] - t1["taxable"])
    total_after = t1["tax"] + n1
    return {
        "year": L["year"], "status": a.status, "gross_income": r2(gross),
        "k401": {"limit": base + catch, "catch_up": catch, "already_deferred": a.already_deferred, "room": r2(room),
                 "chosen": r2(k401), "pretax": r2(k401_pretax), "roth": r2(k401_roth),
                 "per_paycheck": r2(k401 / periods) if periods else None, "roth_catch_up_required": roth_catch_up,
                 "catch_up_assumed_pretax": catch_up_assumed_pretax},
        "hsa": {"coverage": a.hsa_coverage, "limit": hsa_limit(L, a.hsa_coverage, a.age), "employer": a.employer_hsa,
                "chosen": r2(hsa), "per_paycheck": r2(hsa / periods) if periods else None},
        "before": {"agi": r2(agi_before), "taxable": r2(t0["taxable"]), "income_tax": r2(t0["tax"]), "niit": r2(n0),
                   "payroll_tax": r2(p0)},
        "after": {"agi": r2(agi_after), "taxable": r2(t1["taxable"]), "income_tax": r2(t1["tax"]), "niit": r2(n1),
                  "payroll_tax": r2(p1), "gains_at_0": r2(t1["gains_0"]), "gains_at_15": r2(t1["gains_15"]),
                  "gains_at_20": r2(t1["gains_20"])},
        "saved": {"income_tax": r2(t0["tax"] + n0 - t1["tax"] - n1), "payroll_tax": r2(p0 - p1),
                  "total": r2(t0["tax"] + n0 - t1["tax"] - n1 + p0 - p1)},
        "rates": {"marginal": rate, "to_next_bracket": r2(headroom) if headroom is not None else None,
                  "effective": r2(100 * total_after / gross) if gross else 0.0,
                  "effective_before": r2(100 * (t0["tax"] + n0) / gross) if gross else 0.0},
        "roth_ira": {"allowed": r2(roth), "full_limit": roth_limit, "phaseout": [lo, hi], "magi": r2(agi_after),
                     "per_month": r2(roth / 12)},
        "zero_rate_gains_room": r2(zero_room),
        "pay_periods": periods,
    }


def show(res):
    k, h, b, f, s, rt, ri = res["k401"], res["hsa"], res["before"], res["after"], res["saved"], res["rates"], res["roth_ira"]
    out = [f"{res['year']} federal plan, {res['status']}, gross income {res['gross_income']:,.2f}"]
    out.append(f"401(k): {k['chosen']:,.2f} of {k['room']:,.2f} room (limit {k['limit']:,}"
               + (f", {k['already_deferred']:,.0f} already deferred elsewhere" if k["already_deferred"] else "")
               + f") = {k['per_paycheck']:,.2f} a paycheck over {res['pay_periods']} pays; pre-tax {k['pretax']:,.2f}, "
               f"Roth {k['roth']:,.2f}")
    if k["roth_catch_up_required"]:
        out.append(f"  prior-year FICA wages over the threshold: the {k['catch_up']:,} catch-up must go in as Roth "
                   "(after tax), so it doesn't lower this year's income tax")
    if k["catch_up_assumed_pretax"] and k["chosen"] > k["limit"] - k["catch_up"]:
        out.append("  assumed the catch-up can be pre-tax: if last year's Social Security wages from this employer were "
                   "over the Roth catch-up threshold, it must be Roth; rerun with --prior-year-fica-wages")
    if h["coverage"] != "none":
        out.append(f"HSA ({h['coverage']}): {h['chosen']:,.2f} of {h['limit'] - h['employer']:,.2f} you can add (limit "
                   f"{h['limit']:,} minus employer {h['employer']:,.0f}) = {h['per_paycheck']:,.2f} a paycheck")
    out.append(f"income tax: {b['income_tax'] + b['niit']:,.2f} before, {f['income_tax'] + f['niit']:,.2f} after"
               + (f" (includes NIIT {f['niit']:,.2f})" if f["niit"] else ""))
    out.append(f"payroll tax (your share): {b['payroll_tax']:,.2f} before, {f['payroll_tax']:,.2f} after "
               "(only payroll HSA lowers it; 401(k) deferrals don't)")
    out.append(f"saved this year: income tax {s['income_tax']:,.2f} + payroll tax {s['payroll_tax']:,.2f} = {s['total']:,.2f}")
    nxt = f", {rt['to_next_bracket']:,.2f} of taxable income to the next bracket" if rt["to_next_bracket"] else ""
    out.append(f"marginal rate {rt['marginal']:.0%}{nxt}; effective federal income tax {rt['effective']:.2f}% of gross "
               f"({rt['effective_before']:.2f}% before these contributions)")
    out.append(f"Roth IRA: {ri['allowed']:,.0f} allowed at MAGI ~{ri['magi']:,.0f} (full {ri['full_limit']:,} below "
               f"{ri['phaseout'][0]:,}, none at {ri['phaseout'][1]:,}) = {ri['per_month']:,.2f} a month, outside payroll")
    if f["gains_at_0"] or f["gains_at_15"] or f["gains_at_20"]:
        out.append(f"long-term gains: {f['gains_at_0']:,.2f} at 0%, {f['gains_at_15']:,.2f} at 15%, {f['gains_at_20']:,.2f} at 20%")
    out.append(f"0% capital-gains room left: {res['zero_rate_gains_room']:,.2f} of taxable income")
    out.append("Not modelled: state tax, credits, itemizing, AMT, non-wage earned income. MAGI is approximated by AGI. Check your plan's match "
               "true-up before front-loading. General information, not tax advice.")
    return "\n".join(out)


def cmd_plan(a):
    res = plan(a)
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        print(show(res))


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in ("source",):
                yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, node


def cmd_check(a):
    L = load(a.year)
    errors = []
    for key, sec in L.items():
        if key in ("year", "note", "sources"):
            continue
        if not isinstance(sec, dict) or sec.get("source") not in L["sources"]:
            errors.append(f"{key}: no source, or a source not listed under sources")
    for sid, s in L["sources"].items():
        if not str(s.get("url", "")).startswith("https://"):
            errors.append(f"source {sid}: no https url")
    for st in STATUSES:
        cuts = L["brackets"][st]
        if cuts != sorted(cuts) or len(cuts) != len(L["brackets"]["rates"]) - 1:
            errors.append(f"brackets.{st}: breakpoints must rise and number one fewer than the rates")
    for e in errors:
        print("error", e)
    n = sum(1 for k, _ in walk({k: v for k, v in L.items() if k not in ("year", "note", "sources")}))
    print(f"{n} figures, {len(L['sources'])} sources, {len(errors)} errors")
    sys.exit(1 if errors else 0)


def cmd_limits(a):
    L = load(a.year)
    for key, sec in L.items():
        if key in ("year", "note", "sources"):
            continue
        src = L["sources"][sec["source"]]
        print(f"{key}  [{src['title']}]")
        for path, v in walk({k: v for k, v in sec.items() if k != "source"}):
            print(f"  {path}: {v:,}" if isinstance(v, (int, float)) else f"  {path}: {v}")
    print("\nsources:")
    for sid, s in L["sources"].items():
        print(f"  {sid}: {s['url']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--year", type=int, default=2027)
    p.add_argument("--status", choices=STATUSES, required=True)
    p.add_argument("--wages", type=float, required=True, help="your W-2 gross pay for the year")
    p.add_argument("--spouse-wages", type=float, help="mfj: spouse's W-2 gross pay")
    p.add_argument("--age", type=int, default=40, help="your age on Dec 31 of the year")
    p.add_argument("--other-income", type=float, default=0.0, help="interest and ordinary dividends (taxed as ordinary income; counted for NIIT)")
    p.add_argument("--ltcg", type=float, default=0.0, help="long-term capital gains plus qualified dividends")
    p.add_argument("--k401", help="401(k) deferral for the year: a dollar amount or 'max'")
    p.add_argument("--roth-401k", action="store_true", help="the 401(k) deferral is Roth (after tax)")
    p.add_argument("--already-deferred", type=float, default=0.0, help="401(k) deferrals at another employer this year")
    p.add_argument("--prior-year-fica-wages", type=float, help="last year's Social Security wages from this employer (Roth catch-up rule)")
    p.add_argument("--hsa-coverage", choices=["none", "self", "family"], default="none")
    p.add_argument("--hsa", help="your payroll HSA contribution for the year: a dollar amount or 'max'")
    p.add_argument("--employer-hsa", type=float, default=0.0)
    p.add_argument("--pay-periods", type=int, default=26)
    p.add_argument("--remaining-periods", type=int, help="pay periods left this year, if starting mid-year")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_plan)
    for name, fn in (("limits", cmd_limits), ("check", cmd_check)):
        s = sub.add_parser(name)
        s.add_argument("--year", type=int, default=2027)
        s.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
