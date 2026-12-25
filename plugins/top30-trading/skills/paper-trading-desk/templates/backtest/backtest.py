#!/usr/bin/env python3
"""backtest/backtest.py: plain-Python backtest with four gates. No model, no network, no pandas.

  backtest.py tune STRATEGY.py --data data/X.csv [--perp]       first 70% only, as often as you like
  backtest.py holdout STRATEGY.py --data data/X.csv [--perp]    last 30%, once per strategy version
  backtest.py leakcheck STRATEGY.py --data data/X.csv           does the signal peek at future candles?

A strategy file defines signal(candles, i) and returns None or {"side": "long"|"short",
"stop": price, "target": price or None}. It may read candles[0..i] only; i is the candle that
just closed. Orders fill at the NEXT candle's open plus slippage, a gap through the stop fills
at the open, a candle that touches both stop and target counts as the stop, fees are paid on
both sides, and perps pay or receive funding from a funding_rate column. Sizing goes through
risk/risk_wall.py, the same wall the paper engine uses.

Candles CSV: ts,open,high,low,close,volume[,funding_rate]  (ts in epoch seconds, ms or ISO-8601)
Every run is logged in reports/trials.csv; holdout passes go to reports/winners.csv.
"""
import argparse
import ast
import csv
import datetime as dt
import hashlib
import importlib.util
import sys
import time
from pathlib import Path

DESK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DESK))
from risk import risk_wall  # noqa: E402

TUNE_SHARE = 0.70
NO_ROOT = Path("/nonexistent-desk-root")  # backtests ignore STOP.flag


def parse_ts(v):
    v = str(v).strip()
    try:
        x = float(v)
        return x / 1000 if x > 1e11 else x
    except ValueError:
        d = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp()


def load_candles(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            c = {"ts": parse_ts(r["ts"])}
            for k in ("open", "high", "low", "close", "volume"):
                c[k] = float(r[k])
            c["funding_rate"] = float(r.get("funding_rate") or 0)
            rows.append(c)
    rows.sort(key=lambda c: c["ts"])
    for a, b in zip(rows, rows[1:]):
        if a["ts"] == b["ts"]:
            raise ValueError(f"duplicate candle at {a['ts']} in {path}")
    return rows


ALLOWED_IMPORTS = {"math", "statistics"}
FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr",
                   "delattr", "input", "breakpoint", "memoryview"}


def strategy_problems(path):
    """A strategy is arithmetic on candles: no file, network, process or introspection access."""
    try:
        tree = ast.parse(Path(path).read_text(), filename=str(path))
    except SyntaxError as e:
        return [f"syntax error: {e}"]
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [f"imports {a.name}" for a in node.names if a.name.split(".")[0] not in ALLOWED_IMPORTS]
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                out.append(f"imports from {node.module}")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            out.append(f"uses {node.id}()")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            out.append(f"touches {node.attr}")
    return sorted(set(out))


def load_strategy(path):
    problems = strategy_problems(path)
    if problems:
        raise SystemExit(f"{Path(path).name} isn't allowed to run: {'; '.join(problems)}. A strategy may import only "
                         f"{', '.join(sorted(ALLOWED_IMPORTS))} and work on the candles it is given.")
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location(f"strategy_{hashlib.sha1(str(path).encode()).hexdigest()[:8]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "signal", None)):
        raise SystemExit(f"{path.name} has no signal(candles, i) function")
    return mod


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


# ---------- fills and positions (shared with engine/paper_engine.py) ----------

def entry_fill(side, open_price, costs):
    return open_price * (1 + costs["slippage"]) if side == "long" else open_price * (1 - costs["slippage"])


def step(pos, c, costs, check_open=True):
    """Exit price and reason if this candle closes the position, else (None, None)."""
    stop, target, slip = pos["stop"], pos.get("target"), costs["slippage"]
    o, h, low = c["open"], c["high"], c["low"]
    if pos["side"] == "long":
        if check_open and o <= stop:
            return o * (1 - slip), "gap through stop"
        if check_open and target and o >= target:
            return o * (1 - slip), "gap through target"
        if low <= stop:
            return stop * (1 - slip), "stop" + (" (target touched in the same candle)" if target and h >= target else "")
        if target and h >= target:
            return target, "target"
    else:
        if check_open and o >= stop:
            return o * (1 + slip), "gap through stop"
        if check_open and target and o <= target:
            return o * (1 + slip), "gap through target"
        if h >= stop:
            return stop * (1 + slip), "stop" + (" (target touched in the same candle)" if target and low <= target else "")
        if target and low <= target:
            return target, "target"
    return None, None


def pnl(pos, price):
    return pos["qty"] * ((price - pos["entry"]) if pos["side"] == "long" else (pos["entry"] - price))


def utc_day(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(ts))


# ---------- simulation ----------

def simulate(candles, strat, start, end, costs, limits, perp=False, equity0=10_000.0, signal_fn=None):
    signal_fn = signal_fn or strat.signal
    cash, peak, day, day_start = equity0, equity0, None, equity0
    pos, pending, trades, curve = None, None, [], []
    for i in range(start, end):
        c = candles[i]
        if utc_day(c["ts"]) != day:
            day = utc_day(c["ts"])
            day_start = cash + (pnl(pos, c["open"]) if pos else 0)
        if pending:  # signal from the previous close fills at this open
            fill = entry_fill(pending["side"], c["open"], costs)
            if (pending["side"] == "long" and fill <= pending["stop"]) or (pending["side"] == "short" and fill >= pending["stop"]):
                trades.append({"skipped": True, "reason": "gapped past the stop before entry", "ts": c["ts"]})
            else:
                eq = cash
                d = risk_wall.check({**pending, "entry": fill, "perp": perp},
                                    {"equity": eq, "equity_peak": peak, "day_start_equity": day_start, "open_positions": 0},
                                    limits, root=NO_ROOT, log=False)
                if d["approved"]:
                    pos = {**pending, "entry": fill, "qty": d["qty"], "opened": c["ts"]}
                    cash -= fill * d["qty"] * costs["fee"]
                    px, why = step(pos, c, costs, check_open=False)
                    if px is not None:
                        cash, pos = close(pos, px, why, c, cash, costs, trades), None
            pending = None
        elif pos:
            px, why = step(pos, c, costs)
            if px is not None:
                cash, pos = close(pos, px, why, c, cash, costs, trades), None
        if pos and perp and c["funding_rate"]:
            sign = 1 if pos["side"] == "long" else -1
            pos["funding"] = pos.get("funding", 0) + sign * c["funding_rate"] * pos["qty"] * c["close"]
            cash -= sign * c["funding_rate"] * pos["qty"] * c["close"]
        eq = cash + (pnl(pos, c["close"]) if pos else 0)
        peak = max(peak, eq)
        curve.append(eq)
        if pos is None and i < end - 1:
            s = signal_fn(candles, i)
            if s:
                pending = {"strategy": getattr(strat, "__name__", "s"), "market": "", "side": s["side"],
                           "stop": s["stop"], "target": s.get("target"), "ts": c["ts"]}
    if pos:
        c = candles[end - 1]
        cash = close(pos, c["close"] * (1 - costs["slippage"] if pos["side"] == "long" else 1 + costs["slippage"]),
                     "end of window", c, cash, costs, trades)
        curve[-1] = cash
    done = [t for t in trades if not t.get("skipped")]
    max_dd, hi = 0.0, curve[0] if curve else equity0
    for e in curve:
        hi = max(hi, e)
        max_dd = max(max_dd, (hi - e) / hi)
    first, last = candles[start]["open"], candles[end - 1]["close"]
    return {"return": cash / equity0 - 1, "trades": len(done), "wins": sum(t["pnl"] > 0 for t in done),
            "max_drawdown": max_dd, "buy_hold": last / first - 1, "fees": sum(t["fees"] for t in done),
            "funding": sum(t["funding"] for t in done), "skipped": len(trades) - len(done), "trade_list": done}


def close(pos, px, why, c, cash, costs, trades):
    fee = px * pos["qty"] * costs["fee"]
    gross = pnl(pos, px)
    trades.append({"side": pos["side"], "entry": pos["entry"], "exit": px, "qty": pos["qty"], "reason": why,
                   "opened": pos["opened"], "closed": c["ts"], "pnl": gross - fee - pos["entry"] * pos["qty"] * costs["fee"]
                   - pos.get("funding", 0), "fees": fee + pos["entry"] * pos["qty"] * costs["fee"],
                   "funding": pos.get("funding", 0)})
    return cash + gross - fee


# ---------- leak check ----------

def leakcheck(candles, strat, start, end, samples=40):
    """Recompute each sampled signal with every later candle changed; any difference is a peek at the future."""
    idx = sorted({start + (end - 1 - start) * k // max(1, samples - 1) for k in range(samples)})
    for i in idx:
        try:
            a = strat.signal(candles, i)
        except Exception as e:  # noqa: BLE001
            return f"signal raised {type(e).__name__} at candle {i}: {e}"
        changed = candles[:i + 1] + [{**c, "open": c["open"] * 1.37, "high": c["high"] * 1.41, "low": c["low"] * 0.63,
                                       "close": c["close"] * 0.71, "volume": c["volume"] * 3}
                                      for c in reversed(candles[i + 1:])]
        try:
            b = strat.signal(changed, i)
        except Exception as e:  # noqa: BLE001
            return f"signal raised {type(e).__name__} at candle {i} when later candles changed: {e}"
        if a != b:
            return f"signal at candle {i} changed when only later candles changed: it reads future data"
    return None


# ---------- logging ----------

TRIAL_FIELDS = ["time", "phase", "strategy", "strategy_sha", "data", "data_sha", "window", "return", "buy_hold",
                "trades", "max_drawdown", "fee", "slippage", "min_trades", "result", "reason"]


def log_trial(root, row):
    p = root / "reports" / "trials.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TRIAL_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in TRIAL_FIELDS})


def read_trials(root):
    p = root / "reports" / "trials.csv"
    return list(csv.DictReader(open(p, newline=""))) if p.exists() else []


def fmt(r):
    return (f"return {r['return']:+.2%} (buy and hold {r['buy_hold']:+.2%}), {r['trades']} trades, "
            f"{r['wins']} wins, max drawdown {r['max_drawdown']:.2%}, fees {r['fees']:.2f}, funding {r['funding']:+.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=["tune", "holdout", "leakcheck"])
    ap.add_argument("strategy")
    ap.add_argument("--data", required=True)
    ap.add_argument("--perp", action="store_true", help="perpetual futures: charge funding from funding_rate")
    ap.add_argument("--fee", type=float, help="per side, as a fraction (default: min_fee in risk/limits.json)")
    ap.add_argument("--slippage", type=float, help="per fill, as a fraction (default: min_slippage in risk/limits.json)")
    ap.add_argument("--min-trades", type=int, help="holdout (default: min_trades in risk/limits.json)")
    ap.add_argument("--also", help="holdout: a second market's candles; the strategy must also make money there")
    ap.add_argument("--root", default=str(DESK), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = Path(a.root)
    limits = risk_wall.load_limits(root / "risk" / "limits.json")
    a.fee = limits["min_fee"] if a.fee is None else a.fee
    a.slippage = limits["min_slippage"] if a.slippage is None else a.slippage
    a.min_trades = limits["min_trades"] if a.min_trades is None else a.min_trades
    if a.phase == "holdout":
        floors = {"fee": ("min_fee", a.fee), "slippage": ("min_slippage", a.slippage),
                  "min-trades": ("min_trades", a.min_trades)}
        low = [f"--{flag} {val} is below the floor {limits[key]}" for flag, (key, val) in floors.items() if val < limits[key]]
        if low:
            print("holdout refused: " + "; ".join(low) + ". The floors are yours to set in risk/limits.json.", file=sys.stderr)
            return 2
    candles = load_candles(a.data)
    if len(candles) < 200:
        raise SystemExit(f"{a.data} has {len(candles)} candles; a fair test needs years of data, hundreds of candles at least")
    strat = load_strategy(a.strategy)
    split = int(len(candles) * TUNE_SHARE)
    costs = {"fee": a.fee, "slippage": a.slippage}
    base = {"strategy": Path(a.strategy).stem, "strategy_sha": sha(a.strategy), "data": Path(a.data).name,
            "data_sha": sha(a.data), "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "fee": a.fee, "slippage": a.slippage,
            "min_trades": a.min_trades}

    if a.phase == "leakcheck":
        leak = leakcheck(candles, strat, 1, len(candles))
        print(leak or "no lookahead found: signals don't change when later candles do")
        return 1 if leak else 0

    if a.phase == "tune":
        r = simulate(candles, strat, 1, split, costs, limits, a.perp)
        print(f"tune window (first {TUNE_SHARE:.0%}, candles 1-{split - 1}): {fmt(r)}")
        log_trial(root, {**base, "phase": "tune", "window": f"1-{split - 1}", "return": f"{r['return']:.4f}",
                         "buy_hold": f"{r['buy_hold']:.4f}", "trades": r["trades"], "max_drawdown": f"{r['max_drawdown']:.4f}",
                         "result": "logged"})
        return 0

    trials = read_trials(root)
    if any(t["phase"] == "holdout" and t["strategy_sha"] == base["strategy_sha"] and t["data_sha"] == base["data_sha"]
           for t in trials):
        print(f"{base['strategy']} (version {base['strategy_sha']}) already used the holdout window of {base['data']}. "
              "It's opened once per version: tuning after seeing it would turn it into training data.", file=sys.stderr)
        return 4
    leak = leakcheck(candles, strat, split, len(candles))
    r = simulate(candles, strat, split, len(candles), costs, limits, a.perp)
    r2 = simulate(candles, strat, split, len(candles), {k: v * 2 for k, v in costs.items()}, limits, a.perp)
    fails = []
    if leak:
        fails.append(f"lookahead: {leak}")
    if r["return"] <= 0:
        fails.append("loses money after costs")
    if r["return"] <= r["buy_hold"]:
        fails.append("doesn't beat buy and hold")
    if r["trades"] < a.min_trades:
        fails.append(f"only {r['trades']} trades (need {a.min_trades})")
    if r["max_drawdown"] > limits["max_drawdown"]:
        fails.append(f"max drawdown {r['max_drawdown']:.2%} is over the {limits['max_drawdown']:.0%} limit")
    if r2["return"] <= 0:
        fails.append(f"loses money with doubled costs ({r2['return']:+.2%})")
    if a.also:
        other = load_candles(a.also)
        o = simulate(other, strat, int(len(other) * TUNE_SHARE), len(other), costs, limits, a.perp)
        if o["return"] <= 0:
            fails.append(f"loses money on the second market {Path(a.also).name} ({o['return']:+.2%})")
    verdict = "FAIL" if fails else "PASS"
    print(f"holdout window (last {1 - TUNE_SHARE:.0%}, candles {split}-{len(candles) - 1}): {fmt(r)}")
    print(f"with doubled costs: return {r2['return']:+.2%}")
    print(f"{verdict}" + (": " + "; ".join(fails) if fails else ": all four gates passed"))
    log_trial(root, {**base, "phase": "holdout", "window": f"{split}-{len(candles) - 1}", "return": f"{r['return']:.4f}",
                     "buy_hold": f"{r['buy_hold']:.4f}", "trades": r["trades"], "max_drawdown": f"{r['max_drawdown']:.4f}",
                     "result": verdict, "reason": "; ".join(fails)})
    tried = len({t["strategy_sha"] for t in read_trials(root) if t["phase"] == "holdout" and t["data_sha"] == base["data_sha"]})
    print(f"{tried} strategy version(s) have now been tested on this holdout window. The more you test, the more pass by "
          f"luck (about 1 in 20 at a 5% bar): trust the paper month, not this one number.")
    if not fails:
        p = root / "reports" / "winners.csv"
        new = not p.exists()
        with open(p, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["strategy", "file", "strategy_sha", "data", "perp", "return", "trades", "max_drawdown", "fee",
                            "slippage", "date"])
            w.writerow([base["strategy"], str(Path(a.strategy)), base["strategy_sha"], base["data"], int(a.perp),
                        f"{r['return']:.4f}", r["trades"], f"{r['max_drawdown']:.4f}", a.fee, a.slippage, base["time"][:10]])
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
