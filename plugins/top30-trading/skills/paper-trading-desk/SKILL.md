---
name: paper-trading-desk
description: Set up a paper-only trading desk in Claude Code where the model researches and checks and plain code trades - a risk wall that sizes every order from the stop distance and blocks anything outside fixed limits (daily loss stop, drawdown halt, max positions, leverage cap, STOP.flag), a standard-library backtest that fills at the next candle's open with fees, slippage and perp funding, catches strategies that read future candles, and opens the 30% holdout once per strategy version, a paper engine that acts only on closed candles and never repeats an order after a restart, public-data adapters for ccxt and Alpaca, research and verifier subagents, and a guard hook, sandbox settings and a lock that keep Claude from changing the limits, backtest or engine. There is no order-placing code. Not financial advice. Use when the user wants an AI trading bot, autonomous or 24/7 trader, backtests of strategy ideas, a risk wall, or a paper-trading loop with Claude Code.
---

# Paper-trading desk

Claude researches and checks; plain Python sizes, tests and paper-trades; the user approves.
`scripts/desk.py` writes the desk folder and checks it stays safe. Standard library only, and
nothing in the kit calls the network except `data/fetch_data.py`, which the user runs.

**Not financial advice. Paper results are not a promise of real ones.** The desk has no
order-placing code, on paper accounts or real ones, and the guard blocks adding it. Going live
is a separate project the user sets up themselves; don't build it here.

```bash
D=plugins/top30-trading/skills/paper-trading-desk/scripts/desk.py   # or wherever it's installed
```

## 1. Create the desk

```bash
python3 $D init ~/trading-desk
```

It never overwrites a file. Check the output lists `.claude/settings.json` (sandbox on, deny
rules for keys, limits and settings, the desk guard hook) and `.desk/DESK`, the marker that turns
the guard on for this folder only. Then ask the user for their markets, venue and timeframe and
fill the Markets section of the desk's CLAUDE.md. Limits live in `risk/limits.json`: the user
edits that file, not Claude.

## 2. Get candles (the user runs this)

Fetching calls an exchange or Alpaca, so give the user the command instead of running it:

```bash
pip install ccxt
python3 data/fetch_data.py ccxt --exchange binanceusdm --symbol ETH/USDT:USDT --timeframe 4h --since 2021-01-01 --perp -o data/ETHP-4h.csv
python3 data/fetch_data.py alpaca --symbol SPY --timeframe 1Day --since 2018-01-01 -o data/SPY-1d.csv
```

Confirm the file has years of candles (`wc -l data/*.csv`); fewer than a few hundred is refused.
Both adapters are written to the ccxt and Alpaca market-data docs but haven't been run against the
real services by this kit's tests: check the first file's dates and prices against a chart.
`--perp` adds funding payments so the backtest can charge them. Candles hold no order-book or
news history, so ideas built on those are forward-test only.

## 3. Turn ideas into strategy files

The research subagent (`.claude/agents/research.md`) writes `strategies/<id>.py` with
`signal(candles, i)` that reads `candles[0..i]` only, and a rule card in the docstring. Then:

```bash
python3 backtest/backtest.py leakcheck strategies/<id>.py --data data/ETHP-4h.csv
```

Expect "no lookahead found". It recomputes signals with every later candle changed; any change
means the strategy reads the future and must be fixed before anything else. A strategy may import
only `math` and `statistics` and may not open files or use `exec`, `eval` or dunder attributes:
it runs inside the engine on the user's machine, so anything else is refused before it runs.

## 4. Tune, then test once

```bash
python3 backtest/backtest.py tune strategies/<id>.py --data data/ETHP-4h.csv --perp
python3 backtest/backtest.py holdout strategies/<id>.py --data data/ETHP-4h.csv --perp --also data/BTCP-4h.csv
```

`tune` uses the first 70% as often as needed. `holdout` runs the last 30% once per strategy
version (a failed run counts) and refuses fees, slippage or a trade floor below the floors in
`risk/limits.json` (`min_fee`, `min_slippage`, `min_trades`; the user sets `min_fee` to 0 only for
commission-free stocks). It checks that it makes money after costs, beats buy and hold, has 100+ trades, stays
inside the drawdown limit, and still makes money with doubled costs (and on the `--also` market).
Report the PASS or FAIL line exactly, and the trial count it prints: the more versions tested on
one window, the more pass by luck. Only PASS reaches `reports/winners.csv`. The verifier subagent
re-runs these from scratch before you report them.

## 5. Paper-trade the winners

```bash
python3 engine/paper_engine.py replay --data data/ETHP-4h.csv --perp      # dry run on saved candles
python3 engine/paper_engine.py live --source ccxt --exchange binanceusdm --symbol ETH/USDT:USDT --timeframe 4h --label ETHP-4h.csv --perp
```

The user starts `live` on their own always-on machine (a systemd service or `tmux`). Check
`reports/paper_trades.csv` (fills), `reports/risk.log` (every block and why) and
`reports/engine.log` (errors, retries, skipped strategies). The engine runs a winner only while its
file still has the hash it passed with, treats the candles fetched at first start as warm-up (so
history never enters the paper record), and allows one process per desk. `touch STOP.flag` stops
new entries; only the user deletes
it. Run the paper phase for at least a month and compare it with the backtest before trusting a
strategy.

## 6. Lock it

Once risk/, engine/ and backtest/ are reviewed, the user runs this in their own terminal (it refuses inside
a Claude Code session):

```bash
python3 $D lock ~/trading-desk && python3 $D check ~/trading-desk
```

Expect "0 errors". Locking adds deny rules and sandbox write-denies for risk/, engine/ and
backtest/ (the engine imports its fills from there) and records their hashes; the engine then
refuses to start if any of them changes. `unlock` reverses it.

## 7. Night shift (optional)

Schedule the scan, the 02:00 review, the 03:30 verify and the 07:30 brief as scheduled tasks or
`claude -p` cron jobs on the same machine. Each run uses plan usage, so state the count (4 jobs a
day) and get the user's yes. Verify every scheduled job writes a dated file in reports/ and the
brief lists at most three suggested changes, each waiting for the user.

## What protects what

None of the first four layers is a security boundary; Anthropic says the same of Bash sandboxing.
Together they make a mistake hard to make silently. The last layer is the one that holds.

| Layer | Stops | Doesn't stop |
|---|---|---|
| Deny rules in `.claude/settings.json` | Claude's file tools editing limits, settings, hooks, `.desk/`; reading `.env` | A script run in Bash |
| Desk guard hook | Edits, key reads, hand edits to `winners.csv`/`trials.csv`, `desk.py lock/unlock`, deleting STOP.flag, order calls, by tool input text | Commands built to dodge text matching; `backtest.py` itself writes winners |
| Sandbox (`enabled`, `denyWrite`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true`) | Bash and every program it starts writing protected paths; reruns outside the sandbox; silently running without it | Claude's built-in Edit tool (deny rules cover it); hooks and MCP servers |
| Strategy check and hash pin | A strategy that imports, opens files or `exec`s; a strategy changed after it passed | Logic you approved that's simply wrong |
| Manifest check in the engine | Running with a changed risk wall, backtest or engine | Changes made before you lock |
| No live keys on the machine | Real orders, whatever goes wrong above | Nothing: this is the wall |

## When it fails

| Failure | Fix |
|---|---|
| `isn't a desk (no .desk/DESK)` | Run `desk.py init DIR` first |
| `limits: ... outside (0, cap]` | The user fixes `risk/limits.json`; the wall refuses limits above its hard caps |
| `signal at candle N changed when only later candles changed` | The strategy reads the future: index only up to `i` |
| `isn't allowed to run: imports ...` | Rewrite the strategy with only `math`/`statistics` and the candles it's given |
| `holdout refused: ... below the floor` | Use real costs; the floors in `risk/limits.json` are the user's to change |
| `changed since it passed the holdout` (engine.log) | A changed strategy is a new one: tune and holdout it as a new version |
| `another engine is already running` | One engine per desk; stop the other (`systemctl stop`) first |
| `already used the holdout window` | That version had its one test. A new idea is a new file, logged as another trial |
| `only N trades (need 100)` | Longer history or a faster timeframe; don't lower `--min-trades` to pass |
| `refusing to start: ... changed since you locked` | Review the diff, then the user runs `desk.py unlock`, fixes, and `desk.py lock` |
| `must be run by you in your own terminal` | Lock and unlock are the user's; Claude doesn't run them |
| The guard blocks a normal command | It matches text; ask the user to run it, or rephrase without touching protected paths |
| Paper results trail the backtest | Compare fees, funding and fills per trade (verifier); a gap bigger than the backtest's spread means the edge isn't there |
