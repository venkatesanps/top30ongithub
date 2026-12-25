"""Example rule card, as a strategy file.

Type:   trend
Rule:   long when the 20-candle EMA crosses above the 50-candle EMA; stop 2 ATR below the close;
        target 3 ATR above (exit early only at the stop or target).
Why it might work: trends persist for a while after a crossover in trending markets.
Other side: traders fading the move, and anyone stopped out short; in choppy markets the
        crossover whipsaws and this loses small amounts often.
Data:   candles only (no future candles: everything uses candles[0..i]).

signal(candles, i) -> None or {"side", "stop", "target"}
"""


def ema(values, n):
    k, out = 2 / (n + 1), []
    for v in values:
        out.append(v if not out else out[-1] + k * (v - out[-1]))
    return out


def atr(candles, n):
    trs = [c["high"] - c["low"] if j == 0 else max(c["high"] - c["low"], abs(c["high"] - candles[j - 1]["close"]),
                                                    abs(c["low"] - candles[j - 1]["close"]))
           for j, c in enumerate(candles)]
    return sum(trs[-n:]) / min(n, len(trs))


def signal(candles, i):
    if i < 60:
        return None
    hist = candles[max(0, i - 200):i + 1]  # history up to and including the candle that just closed
    closes = [c["close"] for c in hist]
    fast, slow = ema(closes, 20), ema(closes, 50)
    if fast[-2] <= slow[-2] and fast[-1] > slow[-1]:
        a, close = atr(hist, 14), closes[-1]
        return {"side": "long", "stop": close - 2 * a, "target": close + 3 * a}
    return None
