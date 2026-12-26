#!/usr/bin/env python3
"""paycheck-planner: the 2027 figures match IRS sources, and the calculator reproduces hand-checked examples."""
import contextlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/top30-finance/skills/paycheck-planner"
SCRIPT = SKILL / "scripts/paycheck.py"
sys.path.insert(0, str(SCRIPT.parent))
import paycheck  # noqa: E402

FAIL = []


def ok(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL", msg)


def plan(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        paycheck.main(["plan", "--json", *args])
    return json.loads(buf.getvalue())


def near(a, b, tol=0.01):
    return abs(a - b) <= tol


# ---------- figures against the IRS documents ----------
L = paycheck.load(2027)
ok(L["standard_deduction"] == {"source": "rp-2026-35", "single": 16600, "mfj": 33200, "hoh": 24925}, "standard deduction")
ok(L["brackets"]["single"] == [12800, 52025, 109125, 208325, 264550, 661375], "single brackets")
ok(L["brackets"]["mfj"] == [25600, 104050, 218250, 416650, 529100, 793650], "mfj brackets")
ok(L["brackets"]["hoh"] == [18250, 69650, 109100, 208300, 264550, 661350], "hoh brackets")
ok(L["capital_gains"]["zero_max"] == {"single": 51050, "mfj": 102100, "hoh": 68350}, "0% gains tops")
ok(L["capital_gains"]["fifteen_max"] == {"single": 563200, "mfj": 633600, "hoh": 598400}, "15% gains tops")
ok((L["k401"]["deferral"], L["k401"]["catch_up_50"], L["k401"]["catch_up_60_63"]) == (25500, 8500, 11750), "401k limits")
ok(L["k401"]["roth_catch_up_wage_threshold"] == 155000, "Roth catch-up threshold")
ok((L["ira"]["limit"], L["ira"]["catch_up_50"]) == (7500, 1100), "IRA limits")
ok(L["ira"]["roth_phaseout"] == {"single": [158000, 173000], "hoh": [158000, 173000], "mfj": [250000, 260000]}, "Roth phase-out")
ok((L["hsa"]["self"], L["hsa"]["family"], L["hsa_catch_up_55"]["value"]) == (4500, 9000, 1000), "HSA limits")
ok(L["payroll"]["ss_wage_base"] == 192300, "wage base")
r = subprocess.run([sys.executable, "-B", str(SCRIPT), "check"], capture_output=True, text=True)
ok(r.returncode == 0 and "0 errors" in r.stdout, f"check: {r.stdout}{r.stderr}")
for sid, s in L["sources"].items():
    ok(s["url"].startswith("https://"), f"source {sid} url")

# ---------- playbook worked examples ----------
d = plan("--status", "single", "--wages", "100000", "--k401", "10000", "--hsa-coverage", "self", "--hsa", "max")
ok(d["before"]["taxable"] == 83400 and near(d["before"]["income_tax"], 12889.50), "100k single tax")
ok(near(d["rates"]["effective_before"], 12.89), "100k single effective rate")
ok(near(d["saved"]["income_tax"], 3190.00) and near(d["saved"]["payroll_tax"], 344.25), f"100k savings {d['saved']}")
ok(near(d["hsa"]["per_paycheck"], 173.08), "HSA self per paycheck")
ok(d["rates"]["marginal"] == 0.22, "100k marginal 22%")

d = plan("--status", "mfj", "--wages", "180000", "--k401", "max", "--hsa-coverage", "family", "--hsa", "max")
ok(d["before"]["taxable"] == 146800 and near(d["before"]["income_tax"], 21379), "180k mfj tax")
ok(near(d["saved"]["income_tax"], 7590) and near(d["saved"]["payroll_tax"], 688.50), f"180k savings {d['saved']}")
ok(near(d["k401"]["per_paycheck"], 980.77) and near(d["hsa"]["per_paycheck"], 346.15), "per paycheck mfj")

ok(near(plan("--status", "mfj", "--wages", "100000")["before"]["income_tax"], 7504), "MFJ 100k = 7,504")
ok(near(plan("--status", "mfj", "--wages", "95000")["zero_rate_gains_room"], 40300), "0% room at 95k mfj")

# ---------- corrections the guide makes ----------
# HSA above the wage base: no Social Security saved, Medicare + Additional Medicare only
d = plan("--status", "single", "--wages", "250000", "--hsa-coverage", "family", "--hsa", "9000")
ok(near(d["saved"]["payroll_tax"], 130.50 + 81.00), f"HSA payroll saving above wage base {d['saved']}")
d = plan("--status", "single", "--wages", "150000", "--hsa-coverage", "self", "--hsa", "4500")
ok(near(d["saved"]["payroll_tax"], 4500 * 0.0765), "HSA payroll saving below wage base")
# 401(k) never lowers payroll tax
d = plan("--status", "single", "--wages", "100000", "--k401", "20000")
ok(d["saved"]["payroll_tax"] == 0, "401k does not lower FICA")
# marginal, not a cliff: one dollar over the 12% line costs 22 cents
a = plan("--status", "single", "--wages", str(16600 + 52025))["before"]["income_tax"]
b = plan("--status", "single", "--wages", str(16600 + 52025 + 1))["before"]["income_tax"]
ok(near(b - a, 0.22), "no cliff at bracket line")
# Roth IRA phase-out with rounding
ok(plan("--status", "single", "--wages", "165500")["roth_ira"]["allowed"] == 3750, "Roth IRA mid phase-out")
ok(plan("--status", "single", "--wages", "172990")["roth_ira"]["allowed"] == 200, "Roth IRA $200 minimum")
ok(plan("--status", "single", "--wages", "180000")["roth_ira"]["allowed"] == 0, "Roth IRA above phase-out")
ok(plan("--status", "single", "--wages", "100000", "--age", "55")["roth_ira"]["full_limit"] == 8600, "IRA 50+ limit")
# Roth catch-up for high earners
d = plan("--status", "single", "--wages", "200000", "--age", "52", "--k401", "max", "--prior-year-fica-wages", "190000")
ok(d["k401"]["roth_catch_up_required"] and d["k401"]["pretax"] == 25500 and d["k401"]["roth"] == 8500, "Roth catch-up split")
d = plan("--status", "single", "--wages", "150000", "--age", "52", "--k401", "max", "--prior-year-fica-wages", "140000")
ok(not d["k401"]["roth_catch_up_required"] and d["k401"]["pretax"] == 34000, "catch-up pre-tax below threshold")
ok(plan("--status", "single", "--wages", "100000", "--age", "61", "--k401", "max")["k401"]["limit"] == 37250, "60-63 super catch-up")
ok(plan("--status", "single", "--wages", "100000", "--age", "64", "--k401", "max")["k401"]["limit"] == 34000, "64 back to 50+ catch-up")
d = plan("--status", "single", "--wages", "150000", "--age", "52", "--k401", "max")
ok(d["k401"]["catch_up_assumed_pretax"], "catch-up flagged as assumed pre-tax when prior-year wages unknown")
r = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", "--status", "single", "--wages", "150000", "--age", "52",
                    "--k401", "max"], capture_output=True, text=True)
ok("--prior-year-fica-wages" in r.stdout, "plain output tells the user to supply prior-year wages")
ok(not plan("--status", "single", "--wages", "150000", "--age", "40", "--k401", "max")["k401"]["catch_up_assumed_pretax"],
   "no catch-up note under 50")
# two employers in one year
d = plan("--status", "single", "--wages", "120000", "--k401", "max", "--already-deferred", "15000", "--remaining-periods", "12")
ok(d["k401"]["room"] == 10500 and near(d["k401"]["per_paycheck"], 875.0), "two-employer room")
# capital gains stack on top
d = plan("--status", "mfj", "--wages", "100000", "--ltcg", "150000")
ok(near(d["after"]["gains_at_0"], 35300) and near(d["after"]["gains_at_15"], 114700), "gains stacking")
ok(near(d["after"]["income_tax"], 7504 + 0.15 * 114700), "gains tax")
d = plan("--status", "single", "--wages", "150000", "--ltcg", "100000")
ok(near(d["after"]["niit"], 0.038 * 50000), "NIIT over threshold")
d = plan("--status", "single", "--wages", "190000", "--other-income", "30000")
ok(near(d["after"]["niit"], 0.038 * 20000), "interest and dividends count for NIIT")
# guards
r = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", "--status", "single", "--wages", "100000", "--k401", "30000"],
                   capture_output=True, text=True)
ok(r.returncode != 0 and "over" in r.stderr, "over-limit 401k refused")
r = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", "--status", "single", "--wages", "100000",
                    "--hsa-coverage", "self", "--hsa", "4000", "--employer-hsa", "1000"], capture_output=True, text=True)
ok(r.returncode != 0, "HSA over limit after employer money refused")
r = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", "--status", "single", "--wages", "100000"],
                   capture_output=True, text=True)
ok("not tax advice" in r.stdout and "state tax" in r.stdout, "plain output carries the limits note")

# ---------- skill text ----------
md = (SKILL / "SKILL.md").read_text()
fm = re.match(r"---\n(.*?)\n---\n", md, re.S).group(1)
desc = re.search(r"^description:\s*(.+)$", fm, re.M).group(1)
ok(len(desc) <= 1024 and "Use when" in desc, "description length and Use when")
for phrase in ("not tax advice", "wage base", "Roth catch-up", "When it fails", "no network"):
    ok(phrase.lower() in md.lower(), f"SKILL.md mentions {phrase}")
src = SCRIPT.read_text()
for banned in ("import requests", "urllib", "socket", "http.client"):
    ok(banned not in src, f"calculator has no network code: {banned}")

print(f"paycheck_planner: {len(FAIL)} failures")
sys.exit(1 if FAIL else 0)
