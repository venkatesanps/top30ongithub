# Paper-trading desk

Read this first in every session. This folder researches, tests and paper-trades strategies.
Not financial advice; paper results are not a promise of real ones.

## Markets
- <market, venue and timeframe, e.g. "ETH/USDT perpetual on Binance, 4h candles">
- Data files: data/<name>.csv (fetched by you with data/fetch_data.py)

## Who does what
| Part | Kind | Job |
|---|---|---|
| Lead (this session) | model | Plans, hands each task to one owner, writes reports/brief.md. Never trades. |
| research (.claude/agents/research.md) | model | Sourced ideas into reports/ideas.csv; rule cards into strategies/. |
| verifier (.claude/agents/verifier.md) | model | Re-runs every test from scratch; looks for lookahead, missing costs, too few trades. |
| backtest/backtest.py | code | Numbers. Tune on the first 70%, holdout once on the last 30%. |
| risk/risk_wall.py | code | Sizes every order or blocks it. Limits in risk/limits.json (yours). |
| engine/paper_engine.py | code | Runs winners on closed candles, fills on paper only. |

## Rules
- Paper only. This desk contains no order-placing code, and none may be added. Real trading is
  a separate project you set up yourself, outside this folder.
- Every number needs a source: a file in reports/, a command and its output, or a link with a date.
  Unproven claims are written NOT VERIFIED.
- One idea, one rule: entry, exit, stop and size in one sentence, or it's dropped and logged.
- A strategy file reads candles[0..i] only. `backtest.py leakcheck` must pass.
- The holdout window is opened once per strategy version (`backtest.py holdout`). Every run is in
  reports/trials.csv. Never edit a strategy after its holdout run and call it the same strategy.
- Costs: fees and slippage always; funding on perps (fetch with --perp).
- Order-book and news ideas can't be backtested from candle data: mark them forward-test only.
- At most 3 suggested changes a day, each tested on paper first, each waiting for the owner's yes.
- Handoffs are one line: MARKET | STRATEGY | EVIDENCE | NEXT STEP. No evidence, no approval.

## Protected (the desk guard blocks Claude; you change these yourself)
- risk/limits.json, .desk/, .claude/settings.json, .claude/hooks/, deleting STOP.flag, .env
- After `desk.py lock` (run in your own terminal): risk/ and engine/ as well
