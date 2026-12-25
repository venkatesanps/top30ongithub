#!/usr/bin/env python3
"""risk/risk_wall.py: plain-code limits between every signal and every paper order.

No model and no network. The engine asks; this file decides the size or blocks the order.
Limits come from risk/limits.json (yours to edit, never Claude's). Any limit above the hard
caps below makes the wall refuse to run, so a bad edit fails closed instead of trading big.

  check(signal, account, limits)  -> {"approved": bool, "qty": float, "reason": str, ...}

signal:  {"strategy", "market", "side": "long"|"short", "entry", "stop", "perp": bool, "ts"}
account: {"equity", "equity_peak", "day_start_equity", "open_positions"}
"""
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "risk_per_trade": 0.005,     # 0.5% of equity lost if the stop is hit (gaps can lose more)
    "max_positions": 3,
    "daily_loss_stop": 0.02,     # no new trades once equity is 2% below the UTC day's start
    "max_drawdown": 0.10,        # no new trades once equity is 10% below its peak
    "max_leverage": 3.0,         # notional / equity cap
    "maintenance_margin": 0.005, # perps: blocks a stop beyond liquidation (rarely binds with risk sizing)
    "min_stop_frac": 0.001,      # a stop closer than 0.1% would size a huge position: blocked
    # backtest floors: holdout refuses cheaper costs or fewer trades than these
    "min_trades": 100,
    "min_fee": 0.0006,           # per side; set 0 for commission-free stocks, never below your venue's fee
    "min_slippage": 0.0005,
}
HARD_CAPS = {"risk_per_trade": 0.02, "max_positions": 10, "daily_loss_stop": 0.05, "max_drawdown": 0.25,
             "max_leverage": 5.0}


class LimitsError(ValueError):
    pass


def load_limits(path=None):
    """Defaults overlaid with risk/limits.json. Refuses limits above the hard caps."""
    path = Path(path) if path else ROOT / "risk" / "limits.json"
    limits = dict(DEFAULTS)
    if path.exists():
        data = json.loads(path.read_text())
        unknown = set(data) - set(DEFAULTS) - {"_note"}
        if unknown:
            raise LimitsError(f"unknown limit(s) in {path.name}: {', '.join(sorted(unknown))}")
        limits.update({k: v for k, v in data.items() if k in DEFAULTS})
    for k, cap in HARD_CAPS.items():
        if not isinstance(limits[k], (int, float)) or limits[k] <= 0 or limits[k] > cap:
            raise LimitsError(f"{k}={limits[k]!r} is outside (0, {cap}]: the risk wall won't run with it")
    for k in ("min_trades", "min_fee", "min_slippage"):
        if not isinstance(limits[k], (int, float)) or limits[k] < 0:
            raise LimitsError(f"{k}={limits[k]!r} must be a number >= 0")
    if limits["min_trades"] < 30:
        raise LimitsError(f"min_trades={limits['min_trades']} is too few to tell skill from luck (30 at least)")
    return limits


def _block(reason, signal):
    return {"approved": False, "qty": 0.0, "reason": reason, "signal": signal}


def check(signal, account, limits, root=ROOT, log=True):
    d = _decide(signal, account, limits, Path(root))
    if log:
        rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **{k: v for k, v in d.items() if k != "signal"},
               "strategy": signal.get("strategy"), "market": signal.get("market"), "side": signal.get("side"),
               "entry": signal.get("entry"), "stop": signal.get("stop"), "candle": signal.get("ts")}
        p = Path(root) / "reports" / "risk.log"
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a") as f:
            f.write(json.dumps(rec) + "\n")
    return d


def _decide(signal, account, limits, root):
    if (root / "STOP.flag").exists():
        return _block("STOP.flag is present: no new orders until you delete it", signal)
    side, entry, stop = signal.get("side"), signal.get("entry"), signal.get("stop")
    if side not in ("long", "short"):
        return _block(f"unknown side {side!r}", signal)
    if not isinstance(entry, (int, float)) or entry <= 0:
        return _block("no valid entry price", signal)
    if stop is None:
        return _block("no stop attached: every order needs one", signal)
    distance = (entry - stop) if side == "long" else (stop - entry)
    if distance <= 0:
        return _block("stop is on the wrong side of the entry (zero or negative distance)", signal)
    if distance / entry < limits["min_stop_frac"]:
        return _block(f"stop is {distance / entry:.3%} away, under the {limits['min_stop_frac']:.2%} minimum", signal)
    equity = account["equity"]
    if equity <= 0:
        return _block("no equity", signal)
    if account.get("open_positions", 0) >= limits["max_positions"]:
        return _block(f"already {account['open_positions']} open positions (max {limits['max_positions']})", signal)
    day_start = account.get("day_start_equity") or equity
    day_loss = (day_start - equity) / day_start
    if day_loss >= limits["daily_loss_stop"]:
        return _block(f"daily loss {day_loss:.2%} hit the {limits['daily_loss_stop']:.2%} stop for this UTC day", signal)
    peak = max(account.get("equity_peak") or equity, equity)
    dd = (peak - equity) / peak
    if dd >= limits["max_drawdown"]:
        return _block(f"drawdown {dd:.2%} hit the {limits['max_drawdown']:.2%} halt", signal)
    qty = equity * limits["risk_per_trade"] / distance
    notes = []
    cap = equity * limits["max_leverage"]
    if qty * entry > cap:
        qty = cap / entry
        notes.append(f"capped at {limits['max_leverage']}x leverage")
    lev = qty * entry / equity
    if signal.get("perp") and lev > 1:
        liq_frac = 1 / lev - limits["maintenance_margin"]
        if distance / entry >= liq_frac:
            return _block(f"stop is {distance / entry:.2%} away but liquidation is about {liq_frac:.2%} away at "
                          f"{lev:.1f}x: the stop would never fire", signal)
    return {"approved": True, "qty": qty, "reason": "; ".join(notes) or "within limits", "risk": qty * distance,
            "leverage": round(lev, 3), "signal": signal}


if __name__ == "__main__":
    print(json.dumps(load_limits(), indent=1))
