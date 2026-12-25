#!/usr/bin/env python3
"""engine/paper_engine.py: runs the winning strategies on closed candles and fills orders on paper.

No model and no real orders: there is no order-placing code in this desk, only simulated fills.

  paper_engine.py replay --data data/ETH-4h.csv [--now EPOCH] [--perp]   run over saved candles
  paper_engine.py live --source ccxt --exchange binance --symbol ETH/USDT --timeframe 4h --label ETH-4h.csv [--perp]
                                                                    poll public candles, act on each close

Each strategy in reports/winners.csv whose data column matches the candles' label runs on every
CLOSED candle (a candle whose time plus the timeframe has passed), but only if its file still has
the hash it passed the holdout with: a changed strategy is skipped and logged. In live mode,
candles before the first start are warm-up only, so history never lands in the paper record.
One engine process per desk (reports/engine.lock). A signal becomes a pending
order that fills at the next candle's open, through risk/risk_wall.py, with the same fills,
fees and funding as the backtest. Fills go to reports/paper_trades.csv, state to
reports/engine_state.json, so a restart never repeats a candle or an order. STOP.flag stops new
entries; open positions still exit on their stops. When the desk is locked (.desk/LOCKED), the
engine refuses to start if risk/, engine/ or backtest/ no longer match .desk/manifest.json.
"""
import argparse
import csv
import fcntl
import hashlib
import re
import json
import sys
import time
from pathlib import Path

DESK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DESK))
from backtest.backtest import entry_fill, load_candles, load_strategy, pnl, sha, step, utc_day  # noqa: E402
from risk import risk_wall  # noqa: E402

TF = {"m": 60, "min": 60, "h": 3600, "hour": 3600, "d": 86400, "day": 86400, "w": 604800, "week": 604800}
LOCKED_DIRS = ("risk", "engine", "backtest")
FIELDS = ["time", "candle", "strategy", "market", "action", "side", "qty", "price", "fee", "funding", "pnl", "reason", "key"]


def tf_seconds(tf):
    """'4h', '15m', '1d' (ccxt) or '4Hour', '15Min', '1Day' (Alpaca) -> seconds."""
    m = re.fullmatch(r"(\d+)\s*([a-z]+)", tf.strip().lower())
    if not m or m.group(2) not in TF:
        raise ValueError(f"unknown timeframe {tf!r}: use e.g. 4h, 15m, 1d or 4Hour, 15Min, 1Day")
    return int(m.group(1)) * TF[m.group(2)]


def manifest_problems(root):
    if not (root / ".desk" / "LOCKED").exists():
        return []
    mf = root / ".desk" / "manifest.json"
    if not mf.exists():
        return ["desk is locked but .desk/manifest.json is missing"]
    want = json.loads(mf.read_text())
    have = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in LOCKED_DIRS for p in sorted((root / d).rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}
    out = [f"{k} changed since you locked the desk" for k in want if have.get(k) != want[k]]
    out += [f"{k} was added since you locked the desk" for k in have if k not in want]
    return out


class Engine:
    def __init__(self, root, costs, perp=False, equity0=10_000.0):
        self.root, self.costs, self.perp = Path(root), costs, perp
        self.reports = self.root / "reports"
        self.reports.mkdir(parents=True, exist_ok=True)
        self.state_f = self.reports / "engine_state.json"
        self.limits = risk_wall.load_limits(self.root / "risk" / "limits.json")
        s = json.loads(self.state_f.read_text()) if self.state_f.exists() else {}
        self.cash = s.get("cash", equity0)
        self.peak = s.get("peak", equity0)
        self.day, self.day_start = s.get("day"), s.get("day_start", equity0)
        self.pairs = s.get("pairs", {})
        self.keys = set(s.get("keys", []))
        self.marks = s.get("marks", {})

    def log(self, msg):
        with open(self.reports / "engine.log", "a") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")

    def record(self, row):
        p = self.reports / "paper_trades.csv"
        new = not p.exists()
        with open(p, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in FIELDS})

    def equity(self):
        return self.cash + sum(pnl(st["pos"], self.marks.get(pid, st["pos"]["entry"]))
                               for pid, st in self.pairs.items() if st.get("pos"))

    def save(self):
        self.state_f.write_text(json.dumps({"cash": self.cash, "peak": self.peak, "day": self.day,
                                            "day_start": self.day_start, "pairs": self.pairs,
                                            "keys": sorted(self.keys)[-5000:], "marks": self.marks}, indent=1))

    def winners(self, label):
        p = self.reports / "winners.csv"
        rows = list(csv.DictReader(open(p, newline=""))) if p.exists() else []
        return [r for r in rows if r["data"] == label]

    def run_once(self, candles, label, now, tf, warmup=False):
        """Process every closed candle not seen before, for every winner on this market.

        warmup=True: a strategy seen for the first time starts after the newest closed candle, so
        the history fetched at start-up is context, not paper trades."""
        closed = [c for c in candles if c["ts"] + tf <= now]
        winners = self.winners(label)
        if not winners:
            self.log(f"no winners for {label} in reports/winners.csv: nothing to run")
        for w in winners:
            path = self.root / w["file"] if not Path(w["file"]).is_absolute() else Path(w["file"])
            if not path.exists() or sha(path) != w["strategy_sha"]:
                self.log(f"{w['strategy']}: {w['file']} changed since it passed the holdout (or is missing): skipped. "
                         "A changed strategy is a new strategy; test it again.")
                continue
            strat = load_strategy(path)
            pid = f"{w['strategy']}|{label}"
            st = self.pairs.setdefault(pid, {"last_ts": None, "pos": None, "pending": None})
            if warmup and st["last_ts"] is None and closed:
                st["last_ts"] = closed[-1]["ts"]
                self.marks[pid] = closed[-1]["close"]
                self.log(f"{pid}: first start, {len(closed)} closed candles treated as warm-up; trading from the next close")
                continue
            for i, c in enumerate(closed):
                if st["last_ts"] is not None and c["ts"] <= st["last_ts"]:
                    continue
                self._candle(strat, w, label, pid, st, closed, i, c)
                st["last_ts"] = c["ts"]
                self.marks[pid] = c["close"]
                self.peak = max(self.peak, self.equity())
        self.save()

    def _candle(self, strat, w, label, pid, st, closed, i, c):
        if utc_day(c["ts"]) != self.day:
            self.day, self.day_start = utc_day(c["ts"]), self.equity()
        base = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "candle": c["ts"], "strategy": w["strategy"],
                "market": label}
        if st["pending"]:
            pend, st["pending"] = st["pending"], None
            fill = entry_fill(pend["side"], c["open"], self.costs)
            if (pend["side"] == "long" and fill <= pend["stop"]) or (pend["side"] == "short" and fill >= pend["stop"]):
                self.log(f"{pid}: cancelled {pend['key']}, gapped past the stop before entry")
            else:
                acct = {"equity": self.equity(), "equity_peak": self.peak, "day_start_equity": self.day_start,
                        "open_positions": sum(1 for s in self.pairs.values() if s.get("pos"))}
                d = risk_wall.check({**pend, "entry": fill, "perp": self.perp}, acct, self.limits, root=self.root)
                if not d["approved"]:
                    self.log(f"{pid}: risk wall blocked {pend['key']}: {d['reason']}")
                else:
                    fee = fill * d["qty"] * self.costs["fee"]
                    self.cash -= fee
                    st["pos"] = {"side": pend["side"], "entry": fill, "stop": pend["stop"], "target": pend.get("target"),
                                 "qty": d["qty"], "key": pend["key"], "fees": fee, "funding": 0.0}
                    self.record({**base, "action": "open", "side": pend["side"], "qty": f"{d['qty']:.8f}",
                                 "price": f"{fill:.8f}", "fee": f"{fee:.6f}", "reason": d["reason"], "key": pend["key"]})
                    px, why = step(st["pos"], c, self.costs, check_open=False)
                    if px is not None:
                        self._close(st, px, why, base)
        elif st["pos"]:
            px, why = step(st["pos"], c, self.costs)
            if px is not None:
                self._close(st, px, why, base)
        if st["pos"] and self.perp and c["funding_rate"]:
            sign = 1 if st["pos"]["side"] == "long" else -1
            paid = sign * c["funding_rate"] * st["pos"]["qty"] * c["close"]
            st["pos"]["funding"] += paid
            self.cash -= paid
        if not st["pos"] and not st["pending"]:
            s = strat.signal(closed[:i + 1], i)
            if s:
                key = f"{w['strategy']}|{label}|{int(c['ts'])}"
                if key in self.keys:
                    return
                self.keys.add(key)
                st["pending"] = {"strategy": w["strategy"], "market": label, "side": s["side"], "stop": s["stop"],
                                 "target": s.get("target"), "ts": c["ts"], "key": key}

    def _close(self, st, px, why, base):
        pos = st["pos"]
        fee = px * pos["qty"] * self.costs["fee"]
        gross = pnl(pos, px)
        self.cash += gross - fee
        self.record({**base, "action": "close", "side": pos["side"], "qty": f"{pos['qty']:.8f}", "price": f"{px:.8f}",
                     "fee": f"{fee:.6f}", "funding": f"{pos['funding']:.6f}",
                     "pnl": f"{gross - fee - pos['fees'] - pos['funding']:.6f}", "reason": why, "key": pos["key"]})
        st["pos"] = None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["replay", "live"])
    ap.add_argument("--data", help="replay: candles CSV")
    ap.add_argument("--now", type=float, help="replay: treat this epoch time as now (default: after the last candle)")
    ap.add_argument("--warmup", action="store_true", help="replay: treat candles before the first run as history (live always does)")
    ap.add_argument("--timeframe", default="4h")
    ap.add_argument("--perp", action="store_true")
    ap.add_argument("--fee", type=float, default=0.0006)
    ap.add_argument("--slippage", type=float, default=0.0005)
    ap.add_argument("--source", choices=["ccxt", "alpaca"], help="live: public data adapter in data/fetch_data.py")
    ap.add_argument("--exchange", default="binance")
    ap.add_argument("--symbol")
    ap.add_argument("--label", help="live: the data name the winners were tested on, e.g. ETH-4h.csv")
    ap.add_argument("--root", default=str(DESK), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = Path(a.root)
    (root / "reports").mkdir(parents=True, exist_ok=True)
    lock_f = open(root / "reports" / "engine.lock", "w")
    try:
        fcntl.flock(lock_f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another engine is already running for this desk (reports/engine.lock): one process per desk, or they "
              "would overwrite each other's state", file=sys.stderr)
        return 5
    problems = manifest_problems(root)
    if problems:
        print("refusing to start: " + "; ".join(problems) + ". Review the change, then relock with desk.py lock.",
              file=sys.stderr)
        return 3
    eng = Engine(root, {"fee": a.fee, "slippage": a.slippage}, a.perp)
    tf = tf_seconds(a.timeframe)
    if a.mode == "replay":
        candles = load_candles(a.data)
        now = a.now if a.now is not None else candles[-1]["ts"] + tf
        eng.run_once(candles, Path(a.data).name, now, tf, warmup=a.warmup)
        print(f"replayed {Path(a.data).name}: equity {eng.equity():.2f}; fills in reports/paper_trades.csv")
        return 0
    if not (a.source and a.symbol and a.label):
        ap.error("live needs --source, --symbol and --label")
    from data.fetch_data import recent  # lazy: needs ccxt or network, never used by tests
    eng.log(f"live start {a.source} {a.symbol} {a.timeframe} as {a.label}")
    while True:
        try:
            if (root / "STOP.flag").exists():
                eng.log("STOP.flag present: managing exits only")
            candles = recent(a.source, a.symbol, a.timeframe, exchange=a.exchange, perp=a.perp)
            eng.run_once(candles, a.label, time.time(), tf, warmup=True)
            wait = tf - (time.time() % tf) + 5
        except Exception as e:  # noqa: BLE001 - keep running, log, retry
            eng.log(f"error: {type(e).__name__}: {e}; retrying in 60s")
            wait = 60
        time.sleep(wait)


if __name__ == "__main__":
    sys.exit(main())
