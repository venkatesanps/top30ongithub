#!/usr/bin/env python3
"""data/fetch_data.py: download public candles into data/*.csv. You run this; it calls the internet.

  fetch_data.py ccxt --exchange binance --symbol ETH/USDT --timeframe 4h --since 2021-01-01 -o data/ETH-4h.csv
  fetch_data.py ccxt --exchange binanceusdm --symbol ETH/USDT:USDT --timeframe 4h --since 2021-01-01 --perp -o data/ETHP-4h.csv
  fetch_data.py alpaca --symbol SPY --timeframe 1Day --since 2018-01-01 -o data/SPY-1d.csv
  fetch_data.py alpaca --symbol BTC/USD --crypto --timeframe 4Hour --since 2021-01-01 -o data/BTC-4h.csv

ccxt (pip install ccxt) reads public market data: no account or key. --perp adds the exchange's
funding-rate history as a funding_rate column on the candle each payment falls in, so the
backtest can charge it. Exchanges keep candles, not past order books, so order-book ideas can't
be backtested from this data.

alpaca reads Alpaca's market-data API with the keys of a free account from the environment
(APCA_API_KEY_ID, APCA_API_SECRET_KEY); stock bars use the free IEX feed. Only the data host is
called. Nothing here places, changes or cancels orders, on Alpaca or anywhere else.

Output: ts,open,high,low,close,volume,funding_rate   (ts in epoch seconds, UTC)
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ALPACA_DATA = "https://data.alpaca.markets"


def since_ms(s):
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def ccxt_candles(exchange, symbol, timeframe, since, perp=False, limit=None):
    import ccxt  # lazy: only needed when you fetch
    ex = getattr(ccxt, exchange)({"enableRateLimit": True})
    tf_ms = ex.parse_timeframe(timeframe) * 1000
    rows, cursor = [], since
    while True:
        batch = ex.fetch_ohlcv(symbol, timeframe, since=cursor, limit=1000)
        if not batch:
            break
        rows += [b for b in batch if not rows or b[0] > rows[-1][0]]
        if len(batch) < 2 or (limit and len(rows) >= limit):
            break
        cursor = batch[-1][0] + tf_ms
        if cursor > ex.milliseconds():
            break
    funding = {}
    if perp and ex.has.get("fetchFundingRateHistory"):
        cursor = since
        while True:
            hist = ex.fetch_funding_rate_history(symbol, since=cursor, limit=1000)
            if not hist:
                break
            for h in hist:
                slot = h["timestamp"] - (h["timestamp"] % tf_ms)
                funding[slot] = funding.get(slot, 0.0) + float(h["fundingRate"])
            nxt = hist[-1]["timestamp"] + 1
            if nxt <= cursor or len(hist) < 2:
                break
            cursor = nxt
    return [{"ts": r[0] / 1000, "open": r[1], "high": r[2], "low": r[3], "close": r[4], "volume": r[5],
             "funding_rate": funding.get(r[0] - (r[0] % tf_ms), 0.0)} for r in rows]


def alpaca_candles(symbol, timeframe, since, crypto=False):
    key, secret = os.environ.get("APCA_API_KEY_ID"), os.environ.get("APCA_API_SECRET_KEY")
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret} if key and secret else {}
    if crypto:
        path, params = "/v1beta3/crypto/us/bars", {"symbols": symbol}
    else:
        path, params = f"/v2/stocks/{urllib.parse.quote(symbol)}/bars", {"feed": "iex", "adjustment": "all"}
        if not headers:
            raise SystemExit("stock bars need a free Alpaca account's data keys in APCA_API_KEY_ID / APCA_API_SECRET_KEY")
    params.update({"timeframe": timeframe, "start": dt.datetime.fromtimestamp(since / 1000, dt.timezone.utc).isoformat(),
                   "limit": 10000})
    out, token = [], None
    while True:
        q = dict(params, **({"page_token": token} if token else {}))
        req = urllib.request.Request(f"{ALPACA_DATA}{path}?{urllib.parse.urlencode(q)}", headers=headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        bars = d["bars"].get(symbol, []) if crypto else (d.get("bars") or [])
        for b in bars:
            out.append({"ts": dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp(), "open": b["o"],
                        "high": b["h"], "low": b["l"], "close": b["c"], "volume": b["v"], "funding_rate": 0.0})
        token = d.get("next_page_token")
        if not token:
            break
        time.sleep(0.3)
    return out


def recent(source, symbol, timeframe, exchange="binance", perp=False, days=120):
    """Recent candles for the live engine, oldest first."""
    since = int((time.time() - days * 86400) * 1000)
    if source == "ccxt":
        return ccxt_candles(exchange, symbol, timeframe, since, perp)
    return alpaca_candles(symbol, timeframe, since, crypto="/" in symbol)


def write(rows, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ts", "open", "high", "low", "close", "volume", "funding_rate"])
        w.writeheader()
        for r in rows:
            w.writerow({**r, "ts": int(r["ts"])})
    print(f"wrote {len(rows)} candles to {out}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", choices=["ccxt", "alpaca"])
    ap.add_argument("--exchange", default="binance")
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--timeframe", required=True)
    ap.add_argument("--since", required=True, help="YYYY-MM-DD")
    ap.add_argument("--perp", action="store_true")
    ap.add_argument("--crypto", action="store_true", help="alpaca: crypto bars")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    rows = (ccxt_candles(a.exchange, a.symbol, a.timeframe, since_ms(a.since), a.perp) if a.source == "ccxt"
            else alpaca_candles(a.symbol, a.timeframe, since_ms(a.since), a.crypto))
    write(rows, a.out)


if __name__ == "__main__":
    sys.exit(main())
