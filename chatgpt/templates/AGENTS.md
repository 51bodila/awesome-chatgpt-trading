# AGENTS.md: trading research project template

<!--
Copy this file into the root of your own strategy-research project as AGENTS.md and edit the brackets.
Codex reads AGENTS.md automatically before it starts work in that folder.
Template from awesome-chatgpt-trading by @51bodila: https://github.com/51bodila/awesome-chatgpt-trading
Skills, custom agents and MCP setup for Codex: https://github.com/51bodila/awesome-chatgpt-trading/blob/main/chatgpt/mcp-skills-agents.md
-->

## Project
- Goal: [e.g. research a monthly trend-following strategy on 10 liquid ETFs]
- Markets: [US ETFs / NSE stocks / BTC & ETH perps]
- Stage: [research | paper | live-small]
- Owner's experience: [beginner / intermediate / advanced]

## Research rules (non-negotiable)
1. Signals use only information available at the time. Trades execute on the **next bar**.
2. Every trade pays costs: [10] bps equities, [20] bps crypto, plus borrow/funding where relevant.
3. Fundamentals/events are used from their **publication** date.
4. Universes are point-in-time, or survivorship bias is stated explicitly.
5. Keep an untouched hold-out: data after [YYYY-MM-DD] is not used for any decision until the final test.
6. Report net and gross results, full sample and hold-out, t-stat, max drawdown, turnover.
7. Record every variant tried in `research/log.md`.
8. Prefer simple, round parameters; show a parameter-sensitivity table before claiming an edge.

## Safety rules
- Never place live orders unless the environment variable `[TRADING_LIVE]=1` is set **and** I confirm in chat.
- Never write secrets into files or commands. Read keys from environment variables only.
- Max single order notional: [$500]. Max daily loss before stop: [2%].
- Ask before calling any broker or exchange tool.
- Every order goes through one function that enforces the paper-only switch, the size cap and the daily-loss kill switch. Never bypass it.
- Never run long unattended jobs (for example persistent mode) in this project while live keys are set.

## Conventions
- Data cache: `data/` (parquet). Code: `src/`. Research notes: `research/`. Results: `results/`.
- Python [3.11+], pandas, numpy; tests with pytest. Run tests before claiming something works.

## How to help me
- Plan first, then wait for my OK on anything bigger than a small change.
- Run code and show real output; never invent numbers.
- When a result looks too good, assume a bug and look for it.
- Argue the other side before I commit to a strategy.
- If I push back, judge my point on its merits. If your reasoning still holds, defend it.
- If something blocks you, try another way inside the task, finish the rest, then tell me exactly what is still blocked and why. Never report a blocked step as done.
- On long runs, send me one short line on what you're doing about every 60 seconds.
