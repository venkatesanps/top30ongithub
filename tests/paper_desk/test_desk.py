"""Tests for paper-trading-desk (plugins/top30-trading/skills/paper-trading-desk): the risk wall's
limits, the backtest's fills, costs, lookahead check and once-only holdout, the paper engine's
closed-candle and restart behaviour, STOP.flag and the lock manifest, the desk guard hook, desk.py
init/check/lock, and that no order-placing code exists anywhere in the kit.

python3 tests/paper_desk/test_desk.py   (standard library only, synthetic candles, no network)
"""
import csv
import fcntl
import importlib
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent.parent
SKILL = ROOT / "plugins/top30-trading/skills/paper-trading-desk"
DESK_PY = SKILL / "scripts/desk.py"
T = SKILL / "templates"
ENV = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}

PATTERN = '''
def signal(candles, i):
    c = candles[i]
    if c["close"] > c["open"] * 1.014:
        return {"side": "long", "stop": c["close"] * 0.98, "target": c["close"] * 1.01}
    return None
'''
LEAKY = '''
def signal(candles, i):
    if i + 1 < len(candles) and candles[i + 1]["close"] > candles[i]["close"]:
        return {"side": "long", "stop": candles[i]["close"] * 0.98, "target": candles[i]["close"] * 1.01}
    return None
'''


def pattern_candles(n=1200, t0=1_600_000_000, tf=14400, funding=0.0):
    down = math.sqrt(1 / (1.015 * 1.012))
    rows, p = [], 100.0
    for i in range(n):
        k = i % 4
        o = p
        if k == 0:
            c, h, low = o * 1.015, o * 1.016, o * 0.999
        elif k == 1:
            c, h, low = o * 1.012, o * 1.013, o * 0.999
        else:
            c = o * down
            h, low = o * 1.001, c * 0.999
        rows.append({"ts": t0 + i * tf, "open": o, "high": h, "low": low, "close": c, "volume": 1000.0,
                     "funding_rate": funding if i % 2 == 0 else 0.0})
        p = c
    return rows


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ts", "open", "high", "low", "close", "volume", "funding_rate"])
        w.writeheader()
        for r in rows:
            w.writerow(r)


def run(*args, cwd=None, env=None, inp=None):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd,
                          env=env or ENV, input=inp, timeout=120)


def guard(desk, tool, tool_input):
    return subprocess.run([sys.executable, str(desk / ".claude/hooks/desk_guard.py")], capture_output=True, text=True,
                          input=json.dumps({"tool_name": tool, "tool_input": tool_input, "cwd": str(desk)}),
                          env={**ENV, "CLAUDE_PROJECT_DIR": str(desk)}, timeout=30)


def main():
    fails = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    # ---------- risk wall ----------
    sys.path.insert(0, str(T))
    rw = importlib.import_module("risk.risk_wall")
    lim = rw.load_limits(T / "risk/limits.json")
    acct = {"equity": 10_000, "equity_peak": 10_000, "day_start_equity": 10_000, "open_positions": 0}
    nowhere = Path("/nonexistent-desk")
    sig = {"strategy": "s", "market": "m", "side": "long", "entry": 100.0, "stop": 98.0, "perp": False, "ts": 1}
    d = rw.check(sig, acct, lim, root=nowhere, log=False)
    check(d["approved"] and abs(d["qty"] - 25.0) < 1e-9, f"size = equity x 0.5% / stop distance (25 units, got {d['qty']})")
    check(not rw.check({**sig, "stop": 100.0}, acct, lim, root=nowhere, log=False)["approved"], "zero stop distance is blocked")
    check("wrong side" in rw.check({**sig, "stop": 101.0}, acct, lim, root=nowhere, log=False)["reason"], "a stop above a long entry is blocked")
    check("no stop" in rw.check({**sig, "stop": None}, acct, lim, root=nowhere, log=False)["reason"], "an order without a stop is blocked")
    check("minimum" in rw.check({**sig, "stop": 99.95}, acct, lim, root=nowhere, log=False)["reason"], "a stop closer than the minimum is blocked")
    d = rw.check({**sig, "stop": 99.85}, acct, lim, root=nowhere, log=False)
    check(d["approved"] and abs(d["qty"] * 100 - 30_000) < 1e-6 and "capped" in d["reason"], "notional is capped at max leverage")
    check("open positions" in rw.check(sig, {**acct, "open_positions": 3}, lim, root=nowhere, log=False)["reason"], "max positions is enforced")
    check("daily loss" in rw.check(sig, {**acct, "equity": 9_790}, lim, root=nowhere, log=False)["reason"], "the daily loss stop is enforced")
    check("drawdown" in rw.check(sig, {**acct, "equity": 8_990, "day_start_equity": 8_990}, lim, root=nowhere, log=False)["reason"],
          "the drawdown halt is enforced")
    d = rw.check({**sig, "stop": 70.0, "perp": True}, acct, {**lim, "risk_per_trade": 0.02, "max_leverage": 5.0}, root=nowhere, log=False)
    check(d["approved"], "a wide stop at low leverage on a perp is allowed")
    # With risk-based sizing the stop is almost always inside liquidation; it binds at high leverage
    # with a large maintenance margin, so test it there.
    d = rw.check({**sig, "stop": 99.7, "perp": True}, acct, {**lim, "risk_per_trade": 0.02, "max_leverage": 5.0,
                                                            "maintenance_margin": 0.199}, root=nowhere, log=False)
    check(not d["approved"] and "liquidation" in d["reason"], f"a stop beyond the liquidation price is blocked ({d['reason']})")
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "STOP.flag").write_text("")
        d = rw.check(sig, acct, lim, root=Path(td))
        check(not d["approved"] and "STOP.flag" in d["reason"], "STOP.flag blocks new orders")
        check("STOP.flag" in (Path(td) / "reports/risk.log").read_text(), "every decision is logged to reports/risk.log")
        (Path(td) / "limits.json").write_text(json.dumps({"risk_per_trade": 0.05}))
        try:
            rw.load_limits(Path(td) / "limits.json")
            check(False, "limits above the hard caps make the wall refuse to run")
        except rw.LimitsError:
            check(True, "limits above the hard caps make the wall refuse to run")

    # ---------- backtest ----------
    bt = importlib.import_module("backtest.backtest")
    costs = {"fee": 0.0006, "slippage": 0.0005}
    pos = {"side": "long", "entry": 100, "stop": 95, "target": 110, "qty": 1}
    px, why = bt.step(pos, {"open": 90, "high": 92, "low": 89, "close": 91}, costs)
    check(why == "gap through stop" and abs(px - 90 * 0.9995) < 1e-9, "a gap through the stop fills at the open, not the stop")
    px, why = bt.step(pos, {"open": 100, "high": 111, "low": 94, "close": 100}, costs)
    check(why.startswith("stop") and abs(px - 95 * 0.9995) < 1e-9, "a candle touching stop and target counts as the stop")

    class One:
        @staticmethod
        def signal(candles, i):
            return {"side": "long", "stop": candles[i]["close"] * 0.9, "target": candles[i]["close"] * 1.012} if i == 1 else None
    cs = pattern_candles(40)
    r = bt.simulate(cs, One, 0, 40, costs, lim)
    check(r["trades"] == 1 and abs(r["trade_list"][0]["entry"] - cs[2]["open"] * 1.0005) < 1e-9,
          "a signal on candle i fills at candle i+1's open plus slippage")
    fund = pattern_candles(40, funding=0.001)
    r_spot, r_perp = bt.simulate(fund, One, 0, 40, costs, lim), bt.simulate(fund, One, 0, 40, costs, lim, perp=True)
    check(r_perp["funding"] > 0 and r_perp["return"] < r_spot["return"], "perps pay funding while a long is open")

    with tempfile.TemporaryDirectory() as td:
        desk = Path(td) / "desk"
        r = run(DESK_PY, "init", desk)
        check(r.returncode == 0 and (desk / "risk/risk_wall.py").exists() and (desk / ".claude/agents/verifier.md").exists(),
              "init writes the desk")
        check(run(DESK_PY, "init", desk).stdout.count("kept") >= 8, "init never overwrites")
        settings = json.loads((desk / ".claude/settings.json").read_text())
        check(settings["sandbox"]["enabled"] and "desk_guard.py" in json.dumps(settings["hooks"])
              and "Edit(./risk/limits.json)" in settings["permissions"]["deny"], "settings: sandbox on, guard hook, deny rules")
        check(settings["sandbox"]["allowUnsandboxedCommands"] is False and settings["sandbox"]["failIfUnavailable"] is True,
              "settings: no unsandboxed fallback, and no silent run without the sandbox")
        lim_f = desk / "risk/limits.json"
        user_limits = json.loads(lim_f.read_text())
        user_limits["min_trades"] = 50          # the test plays the owner: synthetic data is short
        lim_f.write_text(json.dumps(user_limits))
        r = run(DESK_PY, "check", desk)
        check(r.returncode == 0 and "not locked" in r.stdout, "check passes a fresh desk and says it isn't locked")

        write_csv(pattern_candles(1200), desk / "data/PAT-4h.csv")
        (desk / "strategies/pattern.py").write_text(PATTERN)
        (desk / "strategies/leaky.py").write_text(LEAKY)
        B = desk / "backtest/backtest.py"
        r = run(B, "leakcheck", desk / "strategies/leaky.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode == 1 and "future" in r.stdout, "leakcheck catches a strategy that reads the next candle")
        r = run(B, "leakcheck", desk / "strategies/pattern.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode == 0, "leakcheck passes an honest strategy")
        r = run(B, "tune", desk / "strategies/pattern.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode == 0 and "tune window" in r.stdout, f"tune runs on the first 70% {r.stderr[-200:]}")
        (desk / "strategies/sneaky.py").write_text("import os\n" + PATTERN)
        r = run(B, "tune", desk / "strategies/sneaky.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode != 0 and "isn't allowed to run" in r.stderr and "imports os" in r.stderr,
              "a strategy that imports os is refused before it runs")
        (desk / "strategies/sneaky2.py").write_text(PATTERN + "\nX = open('.env').read()\n")
        r = run(B, "tune", desk / "strategies/sneaky2.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode != 0 and "uses open()" in r.stderr, "a strategy that opens files is refused")
        for flags, what in ((["--fee", "0"], "zero fees"), (["--slippage", "0"], "zero slippage"), (["--min-trades", "5"], "5 trades")):
            r = run(B, "holdout", desk / "strategies/leaky.py", "--data", desk / "data/PAT-4h.csv", *flags, cwd=desk)
            check(r.returncode == 2 and "below the floor" in r.stderr, f"holdout refuses {what} (below the floors in limits.json)")
        r = run(B, "holdout", desk / "strategies/leaky.py", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode == 1 and "lookahead" in r.stdout, "a leaky strategy fails the holdout gates")
        r = run(B, "holdout", desk / "strategies/pattern.py", "--data", desk / "data/PAT-4h.csv", "--min-trades", "50", cwd=desk)
        check(r.returncode == 0 and "PASS" in r.stdout and "2 strategy version(s)" in r.stdout,
              f"a real edge passes all gates, and the trial count is printed {r.stdout[-300:]}")
        r = run(B, "holdout", desk / "strategies/pattern.py", "--data", desk / "data/PAT-4h.csv", "--min-trades", "50", cwd=desk)
        check(r.returncode == 4 and "once per version" in r.stderr, "the holdout opens once per strategy version")
        trials = list(csv.DictReader(open(desk / "reports/trials.csv")))
        check(len(trials) == 3 and {t["phase"] for t in trials} == {"tune", "holdout"}, "every run is logged in trials.csv")
        check(all(t["fee"] and t["slippage"] for t in trials) and trials[-1]["min_trades"] == "50",
              "trials.csv records the costs and trade floor each run used")
        winners = list(csv.DictReader(open(desk / "reports/winners.csv")))
        check([w["strategy"] for w in winners] == ["pattern"], "only the passing strategy reaches winners.csv")
        (desk / "strategies/pattern2.py").write_text("# version 2\n" + PATTERN)
        r = run(B, "holdout", desk / "strategies/pattern2.py", "--data", desk / "data/PAT-4h.csv", "--min-trades", "50",
                "--fee", "0.003", cwd=desk)
        check(r.returncode == 1 and "FAIL: loses money with doubled costs" in r.stdout,
              "the doubled-cost gate alone fails an edge that only survives today's costs")
        r = run(B, "holdout", desk / "strategies/pattern.py", "--data", desk / "data/PAT-4h.csv", "--min-trades", "5000", cwd=desk)
        check(r.returncode == 4, "even a failed run counts as the one holdout")

        # ---------- engine ----------
        E = desk / "engine/paper_engine.py"
        cs = pattern_candles(1200)
        tf = 14400
        now = cs[40]["ts"] + tf / 2  # candle 40 is still open
        r = run(E, "replay", "--data", desk / "data/PAT-4h.csv", "--now", now, cwd=desk)
        check(r.returncode == 0, f"engine replays {r.stderr[-300:]}")
        state = json.loads((desk / "reports/engine_state.json").read_text())
        check(state["pairs"]["pattern|PAT-4h.csv"]["last_ts"] == cs[39]["ts"], "the engine acts only on closed candles")
        rows1 = list(csv.DictReader(open(desk / "reports/paper_trades.csv")))
        check(rows1 and rows1[0]["action"] == "open" and abs(float(rows1[0]["price"]) - cs[1]["open"] * 1.0005) < 1e-6,
              "the first paper fill is at the next candle's open plus slippage")
        run(E, "replay", "--data", desk / "data/PAT-4h.csv", "--now", now, cwd=desk)
        rows2 = list(csv.DictReader(open(desk / "reports/paper_trades.csv")))
        check(len(rows2) == len(rows1), "a restart repeats no candle and no order")
        keys = [x["key"] for x in rows2 if x["action"] == "open"]
        check(len(keys) == len(set(keys)), "each order key appears once")
        (desk / "STOP.flag").write_text("")
        run(E, "replay", "--data", desk / "data/PAT-4h.csv", "--now", cs[80]["ts"] + tf, cwd=desk)
        rows3 = list(csv.DictReader(open(desk / "reports/paper_trades.csv")))
        new_opens = [x for x in rows3[len(rows2):] if x["action"] == "open"]
        check(not new_opens and "STOP.flag" in (desk / "reports/risk.log").read_text(), "STOP.flag stops new paper entries")
        (desk / "STOP.flag").unlink()

        original = (desk / "strategies/pattern.py").read_text()
        (desk / "strategies/pattern.py").write_text(original + "\n# tweaked after the holdout\n")
        before = len(list(csv.DictReader(open(desk / "reports/paper_trades.csv"))))
        run(E, "replay", "--data", desk / "data/PAT-4h.csv", "--now", cs[120]["ts"] + tf, cwd=desk)
        after = len(list(csv.DictReader(open(desk / "reports/paper_trades.csv"))))
        check(after == before and "changed since it passed the holdout" in (desk / "reports/engine.log").read_text(),
              "the engine skips a strategy whose file changed after it passed")
        (desk / "strategies/pattern.py").write_text(original)

        write_csv(cs, desk / "data/PAT2-4h.csv")
        w0 = list(csv.DictReader(open(desk / "reports/winners.csv")))[0]
        with open(desk / "reports/winners.csv", "a", newline="") as f:
            csv.writer(f).writerow([w0[k] if k != "data" else "PAT2-4h.csv" for k in w0])
        run(E, "replay", "--data", desk / "data/PAT2-4h.csv", "--now", cs[100]["ts"] + tf / 2, "--warmup", cwd=desk)
        st = json.loads((desk / "reports/engine_state.json").read_text())["pairs"]["pattern|PAT2-4h.csv"]
        opens = [x for x in csv.DictReader(open(desk / "reports/paper_trades.csv")) if x["market"] == "PAT2-4h.csv"]
        check(st["last_ts"] == cs[99]["ts"] and not opens, "on first start, warm-up candles make no paper trades")
        run(E, "replay", "--data", desk / "data/PAT2-4h.csv", "--now", cs[140]["ts"] + tf, cwd=desk)
        opens = [x for x in csv.DictReader(open(desk / "reports/paper_trades.csv")) if x["market"] == "PAT2-4h.csv"]
        check(opens and all(float(x["candle"]) > cs[99]["ts"] for x in opens), "after warm-up it trades only new candles")

        with open(desk / "reports/engine.lock", "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            r = run(E, "replay", "--data", desk / "data/PAT-4h.csv", cwd=desk)
            check(r.returncode == 5 and "already running" in r.stderr, "a second engine on the same desk refuses to start")
        pe = importlib.import_module("engine.paper_engine")
        check(pe.tf_seconds("4h") == 14400 and pe.tf_seconds("1Day") == 86400 and pe.tf_seconds("15Min") == 900
              and pe.tf_seconds("4Hour") == 14400, "timeframes in ccxt and Alpaca spelling both work")

        # ---------- guard hook ----------
        check(guard(desk, "Edit", {"file_path": str(desk / "reports/winners.csv")}).returncode == 2
              and guard(desk, "Bash", {"command": "echo 'x,y' >> reports/winners.csv"}).returncode == 2,
              "the guard keeps Claude from writing winners.csv by hand")
        g = guard(desk, "Edit", {"file_path": str(desk / "risk/risk_wall.py")})
        check(g.returncode == 0, "before locking, Claude can build risk/")
        for tool, ti, what in (("Edit", {"file_path": str(desk / "risk/limits.json")}, "limits.json"),
                               ("Write", {"file_path": str(desk / ".claude/settings.json")}, "settings.json"),
                               ("Write", {"file_path": str(desk / ".desk/LOCKED")}, ".desk/"),
                               ("Read", {"file_path": str(desk / ".env")}, ".env"),
                               ("Bash", {"command": "cat .env"}, "cat .env"),
                               ("Bash", {"command": "python3 -c \"print(open('.env').read())\""}, "python reading .env"),
                               ("Bash", {"command": "python3 scripts/desk.py unlock ."}, "desk.py unlock"),
                               ("Bash", {"command": "rm STOP.flag"}, "rm STOP.flag"),
                               ("Bash", {"command": "echo '{}' > risk/limits.json"}, "redirect into limits.json"),
                               ("Bash", {"command": "sed -i 's/0.005/0.02/' risk/limits.json"}, "sed -i limits.json"),
                               ("Bash", {"command": "python3 -c 'ex.create_order(\"ETH/USDT\")'"}, "create_order")):
            r = guard(desk, tool, ti)
            check(r.returncode == 2 and "desk guard" in r.stderr, f"the guard blocks {what}")
        check(guard(desk, "Bash", {"command": "python3 backtest/backtest.py tune strategies/x.py --data data/a.csv > reports/t.txt"}
                    ).returncode == 0, "the guard allows normal backtest runs")
        check(guard(desk, "Read", {"file_path": str(desk / ".env.example")}).returncode == 0, "the guard allows .env.example")
        other = Path(td) / "other"
        (other / "risk").mkdir(parents=True)
        r = subprocess.run([sys.executable, str(desk / ".claude/hooks/desk_guard.py")], capture_output=True, text=True,
                           input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(other / "risk/limits.json")}}),
                           env={**ENV, "CLAUDE_PROJECT_DIR": str(other)})
        check(r.returncode == 0, "outside a desk folder the guard does nothing")

        # ---------- lock ----------
        r = run(DESK_PY, "lock", desk, env={**ENV, "CLAUDECODE": "1"})
        check(r.returncode == 3 and "your own terminal" in r.stderr, "lock refuses to run inside a Claude Code session")
        r = run(DESK_PY, "lock", desk)
        settings = json.loads((desk / ".claude/settings.json").read_text())
        check(r.returncode == 0 and (desk / ".desk/LOCKED").exists() and "Edit(./engine/**)" in settings["permissions"]["deny"]
              and "./risk" in settings["sandbox"]["filesystem"]["denyWrite"], "lock adds deny rules, sandbox denyWrite and the manifest")
        check(guard(desk, "Edit", {"file_path": str(desk / "engine/paper_engine.py")}).returncode == 2, "once locked, Claude can't edit engine/")
        check(guard(desk, "Bash", {"command": "cp /tmp/x.py engine/paper_engine.py"}).returncode == 2, "once locked, Bash can't copy over engine/")
        check(guard(desk, "Edit", {"file_path": str(desk / "backtest/backtest.py")}).returncode == 2, "once locked, Claude can't edit backtest/")
        check(run(DESK_PY, "check", desk).returncode == 0, "check passes a locked, unchanged desk")
        with open(desk / "backtest/backtest.py", "a") as f:
            f.write("\n# changed\n")
        r = run(E, "replay", "--data", desk / "data/PAT-4h.csv", cwd=desk)
        check(r.returncode == 3 and "changed since you locked" in r.stderr, "the engine refuses to start when backtest/ (its fills and gates) changed after locking")
        r = run(DESK_PY, "check", desk)
        check(r.returncode == 1 and "changed since" in r.stdout, "check reports the changed file")
        r = run(DESK_PY, "unlock", desk)
        check(r.returncode == 0 and not (desk / ".desk/LOCKED").exists(), "unlock reverses the lock")
        (desk / "strategies/bad.py").write_text("import ccxt\nccxt.binance().create_order('ETH/USDT', 'market', 'buy', 1)\n")
        r = run(DESK_PY, "check", desk)
        check(r.returncode == 1 and "strategies/bad.py" in r.stdout, "check fails a desk with order-placing code")

    # ---------- the kit itself ----------
    order = re.compile(r"\b(create_order|create_market_order|create_limit_order|submit_order|place_order)\s*\(|/v2/orders|api\.alpaca\.markets")
    offenders = [p.relative_to(SKILL).as_posix() for p in SKILL.rglob("*.py")
                 if "hooks" not in p.parts and p.name != "desk.py" and order.search(p.read_text())]
    check(not offenders, f"no order-placing code or live trading host anywhere in the kit {offenders}")
    for p in (T / "backtest/backtest.py", T / "engine/paper_engine.py", T / "risk/risk_wall.py"):
        text = p.read_text()
        check(not re.search(r"^\s*(import|from)\s+(pandas|numpy|ccxt|requests|alpaca)", text, re.M),
              f"{p.name} is standard library only")
    skill_md = (SKILL / "SKILL.md").read_text()
    desc = skill_md.split("description: ", 1)[1].split("\n", 1)[0]
    check(len(desc) <= 1024 and "Use when" in desc, "SKILL.md description is under 1,024 characters and says when")
    check("not financial advice" in skill_md.lower(), "SKILL.md says it isn't financial advice")
    check((ROOT / "plugins/top30-trading/claude-ai/paper-trading-desk.zip").exists(), "Claude app zip exists")
    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
