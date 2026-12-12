# Live trading (real money): off by default

We never tested this with real money. Start on paper for 30 days first (`--paper --send`), and keep the paper journal.
This is research software, not financial advice. A model verdict can be wrong, and you can lose money.

## What `--live` does

`openai-tradingagents AAPL --live` reads `reports/AAPL-latest.order.json` (the same file `--paper` uses), builds the
same bracket orders as paper (limit entry, take profit, stop loss; half the shares at Target 1, the rest at Target 2),
runs the local checks only and prints the orders. It sends nothing. The local checks are: the research is not a
`--dry-run`, says GO or GO SMALLER and is younger than `OTA_LIVE_MAX_AGE_MIN`; the symbol is a stock, not crypto; no
KILL file; the endpoint allow-list; the orders match the validated plan within the 20% position cap (without your existing
position, which is read from the account only with `--send`); buy side only; the notional cap `OTA_LIVE_MAX_NOTIONAL` with today's journal; the
`OTA_LIVE_MAX_ORDERS_PER_DAY` cap; and the same research was not sent before. The enable flag `OTA_ENABLE_LIVE`, the
live keys, the account, the market clock, the price and the typed confirmation are checked only with `--send`.

`openai-tradingagents AAPL --live --send` runs the same local checks, then the remaining gates below, then asks you to
type the order. Only then does it post to `https://api.alpaca.markets/v2/orders`. The AI never types the order: the orders are
built in Python from the validated plan and must match it field by field.

Live brackets use `time_in_force: gtc`, so the stop does not expire at the close. Paper keeps `day`.

## Every gate (all must pass)

1. Both flags: `--live --send`. Without `--send` it only prints.
2. `OTA_ENABLE_LIVE=yes` in `.env`.
3. Separate live keys `ALPACA_LIVE_KEY` and `ALPACA_LIVE_SECRET`. The paper keys (`ALPACA_KEY`, `ALPACA_SECRET`) are
   never used, and live is refused if a live key equals a paper key.
4. Endpoint allow-list: orders go only to `api.alpaca.markets`. Read-only market data comes from `data.alpaca.markets`
   (GET only). Paper stays on `paper-api.alpaca.markets` and refuses any other host.
5. Notional cap: `OTA_LIVE_MAX_NOTIONAL` (default 1000 USD) covers all legs of the trade plus every live order already
   sent today (from the journal).
6. `OTA_LIVE_MAX_ORDERS_PER_DAY` (default 3). Each bracket leg counts as one order, so one trade with two targets
   uses two.
7. Daily loss stop: Alpaca account `equity` against `last_equity` (yesterday's close). Refused at a loss of
   `GD_MAX_DAILY_LOSS_PCT` (default 2, the same limit `rules.py` uses) or more.
8. Account: refused if trading or the account is blocked, or if equity is under 25,000 USD with 3 or more day trades
   (pattern day trader rule).
9. KILL file: a file named `KILL` (or the name in `GD_KILL_SWITCH`) in the desk folder or the current folder blocks
   new orders. It is checked before the preview and again right before every POST.
10. Verdict: GO or GO SMALLER, not a `--dry-run`, and younger than `OTA_LIVE_MAX_AGE_MIN` (default 30 minutes).
11. Same position cap and plan match as paper: the 20% position cap (with the existing position and open orders), one
    open order per symbol and side, entry, stop and targets exactly as validated.
12. Market: open, with more than 15 minutes to the close (Alpaca clock). The asset must be tradable and active.
13. Price sanity: the last trade must sit between the stop and the entry plus 0.5%.
14. Buy side only. Live never opens a short position.
15. Typed confirmation: you type exactly `BUY 7 AAPL` (side, total shares, symbol). Anything else cancels. Without a
    terminal (no TTY, for example a scheduled job) live is refused.

## Journal

Every live action is appended to `reports/live-journal.csv` (never rewritten): an `intent` row before each POST and a
`sent`, `rejected` or `cancelled` row after. Each leg has a fixed `client_order_id` made from the symbol, the research
time and the leg, so the same research cannot be sent twice. If the program stops between the POST and the answer, the
open intent blocks new orders until the next run asks Alpaca for that `client_order_id` and records the answer. If
leg 2 is rejected after leg 1 was sent, leg 1 is cancelled and the cancel is journaled.

## How to get Alpaca live keys

1. Open a live brokerage account at alpaca.markets (identity check, then fund it). Paper accounts do not need this.
2. In the Alpaca dashboard switch from the Paper account to the Live account.
3. Generate API keys there. Live and paper keys are different pairs; keep them apart.
4. Put them in `.env` as `ALPACA_LIVE_KEY` and `ALPACA_LIVE_SECRET`. Never commit `.env`.

## How to stop

- Create the KILL file: `touch KILL` in the desk folder (Windows: `type nul > KILL`). New orders are blocked at once.
- Remove `OTA_ENABLE_LIVE=yes` from `.env`.
- Orders already at Alpaca are not touched by the KILL file. Cancel them, or close the position, in the Alpaca
  dashboard, and revoke the live keys there if needed.

## Other routes to live orders

- Vibe-Trading (HKUDS/Vibe-Trading, MIT) can place live orders itself under a user mandate with a kill switch. Its
  brokers with live trading include Alpaca, Binance, OKX, eToro, Futu, MT5, Robinhood and Tiger. Read its docs and set
  its own limits; our gates do not apply there.
- Alpaca's official MCP server (alpacahq/alpaca-mcp-server, MIT) lets Codex place orders in chat. It trades paper by
  default (`ALPACA_PAPER_TRADE=true`); `ALPACA_PAPER_TRADE=false` switches it to live with no gates from this desk.
  You confirm each order in Codex yourself.

We never tested any of these with real money. Start on paper for 30 days. Not financial advice.
