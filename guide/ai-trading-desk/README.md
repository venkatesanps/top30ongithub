# An AI trading desk in Claude Code, checked (December 2026)

Built from an eight-page "AI Trading Desk" series (an independent guide, December 2026) on
turning Claude Code into a round-the-clock paper trader: a Lead session, research and verifier
subagents, a plain-code backtest, risk wall and engine, and a nightly schedule. Rewritten here in
my own words, with each claim checked, and built as a working kit:
[`paper-trading-desk`](../../plugins/top30-trading/skills/paper-trading-desk/).

**Not financial advice. Paper results are not a promise of real ones.**

**Verdict:** the design is right where it matters most. The model researches and checks, plain
code sizes and places every order, and nothing changes without the owner. The model it names,
Claude Opus 5.6, is real (released December 21, 2026). But four of its safety claims are weaker
than they read, and its backtest leaves out costs and fills that decide whether an edge is real.
See [Checks and corrections](#checks-and-corrections).

## How to use this

| Step | Time | What |
|---|---|---|
| 1 | 15 min | Read the eight parts below |
| 2 | 10 min | Read [Checks and corrections](#checks-and-corrections) before building anything |
| 3 | 30 min | `desk.py init` a desk and run the example strategy through `leakcheck`, `tune` and `holdout` on candles you fetch |
| 4 | a month | Paper-trade any winner and compare it with its backtest before trusting it |

## The eight parts

1. **Architecture.** One Claude Code folder. Three model roles (Lead, research, verifier) and three
   code parts (backtest, risk wall, engine). Every step leaves a file in `reports/`.
2. **Lead agent.** The only session you talk to. It reads CLAUDE.md first, gives each task to one
   owner, sends back any result without numbers, and writes one short brief.
3. **Market scanner.** Every few hours the research subagent reads fresh candles and funding, writes
   one sourced note per angle, labels each market trending, ranging or choppy, and adds ideas.
4. **Strategy lab.** Each idea becomes one exact rule: entry, exit, stop and size. Anything that
   can't be said in one sentence is dropped and logged.
5. **Backtest gates.** Tune on the first 70% of history, test once on the last 30%: profit after
   costs, better than holding, 100+ trades, drawdown inside the limit. Every attempt is logged.
6. **Risk wall.** Plain code between every signal and every order: size from the stop distance,
   max open positions, a daily loss stop, a drawdown halt, and a STOP.flag file that pauses
   everything.
7. **Execution loop.** A plain Python engine waits for each candle to close, runs the winners,
   sends every signal through the risk wall and records paper fills with fees.
8. **Night shift.** A schedule scans, reviews paper results against backtests, re-verifies, and
   writes a morning brief with at most three suggested changes, each waiting for your yes.

## Checks and corrections

| The guide says | Checked against | Verdict |
|---|---|---|
| Claude Opus 5.6 runs the Lead and subagents | [Anthropic, Dec 21 2026](https://www.anthropic.com/news/claude-opus-5-6) | True. The kit's subagents use the `opus` alias, so they follow future upgrades |
| Deny rules in `.claude/settings.json` mean no session can read `.env` or edit the risk wall | [Claude Code permissions](https://code.claude.com/docs/en/permissions.md), [sandboxing](https://code.claude.com/docs/en/sandboxing) | Overstated. Read and Edit deny rules cover Claude's file tools, not every program Bash runs. The sandbox adds OS limits on Bash, but Anthropic says it isn't a security boundary either, and by default Claude can ask to rerun a blocked command outside it. The kit turns that off (`allowUnsandboxedCommands: false`, `failIfUnavailable: true`), adds a guard hook and a lock with a manifest the engine checks, and relies on the one wall that holds: no live keys on the machine |
| Protect `risk/` | (design) | Not enough on its own: an edited engine could skip the risk wall, and the engine's fills live in the backtest code. The kit locks `engine/` and `backtest/` too, pins each winning strategy by hash, and refuses strategy files that import modules or open files |
| Real money waits until you type "go live" | (design) | A phrase in chat isn't a control. Going live should need something only you can do outside Claude: placing a trade-only exchange key with withdrawals off. The kit has no order-placing code at all |
| Costs are fees and slippage | [Binance funding FAQ](https://www.binance.com/en/support/faq/360033525031), [OKX funding](https://www.okx.com/en-us/help/perps-funding-fee-mechanism) | Incomplete for perps: holders pay or receive funding, every 8 hours on most venues. The kit charges it from a `funding_rate` column |
| Records paper fills with fees | (design) | The guide doesn't say at what price a fill happens, and it decides results. A signal known at a candle's close can only fill at the next candle's open: the kit fills there with slippage, fills a gap through the stop at the open, and treats a candle that touches both stop and target as the stop |
| Scan order-book depth and news | [Kraken historical data](https://docs.kraken.com/exchange/guides/general/historical-data) | Exchanges' public depth endpoints return the current book, not history, and candles carry no news. Ideas built on those can't pass a backtest honestly: forward-test only |
| Test once on the untouched 30% | (design) | Right per strategy, but the night shift tests new ideas against the same 30% all the time, and some will pass by luck. The kit prints how many versions have used the window; the paper month is the real unseen test |
| Risk 0.5% a trade | (design) | A target, not a cap: a gap past the stop loses more. On perps the stop must sit inside the liquidation price; the kit blocks one that doesn't |
| Nightly scans cost plan usage | (design) | True, and four jobs a day plus subagents adds up. State the count before scheduling |

## What the kit adds beyond the guide

- `backtest.py leakcheck`: recomputes each signal with every later candle changed. Any change means
  the strategy reads the future.
- The holdout opens once per strategy version (by file hash). A second run is refused, and a failed
  run still counts.
- A doubled-cost gate and an optional second-market gate.
- The engine keys each order on strategy, market and candle time, keeps its state on disk, and so
  never repeats an order after a restart; on first start the fetched history is warm-up, not paper trades.
- Holdout refuses costs or a trade floor below the owner's floors in `risk/limits.json`, and logs the
  costs each run used.
- `desk.py lock` and `unlock` refuse to run inside a Claude Code session; `desk.py check` fails a desk
  with order-placing code, a changed engine, or a live endpoint in `.env`.

## Self-check

<details><summary>1. Your risk wall is protected by a deny rule. Can Claude still change it?</summary>

Possibly, by running a script in Bash, because deny rules cover Claude's file tools. The sandbox's
write-deny limits Bash and every program it starts, though it isn't a security boundary; the
engine's manifest check refuses to run a changed wall; and without live keys on the machine,
nothing real can go wrong anyway.
</details>

<details><summary>2. A strategy shows 300% on the backtest. What do you check first?</summary>

Lookahead (does any signal use a later candle?), costs (fees, slippage and funding), the fill price
(next open, not this close), the trade count, and how many versions were tried on that window.
</details>

<details><summary>3. The night shift has tested 200 ideas on the same 30%. Ten passed. What now?</summary>

Expect about that many by luck at a 5% bar. Paper-trade them and keep only those whose paper
results match their backtests over a month.
</details>

<details><summary>4. A funding-fade idea looks great on spot candles. Is it tested?</summary>

No. Funding exists only on perps, and the backtest must use perp candles with the funding history
charged; spot candles leave out the very cost the idea depends on.
</details>

## Credits

Structure and examples from the eight-page "AI Trading Desk" series. The facts come from the
sources linked above. No images from the series are kept in this repo.
