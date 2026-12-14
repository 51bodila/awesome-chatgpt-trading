<sub>[ChatGPT for trading](README.md)</sub>

# 🧩 MCP servers, skills & agents for trading

Codex gets its reach from three things: **MCP servers** (live data and broker connections), **skills** (packaged know-how, like the six in this repo) and **custom agents** (specialist reviewers it can hand work to). This page shows how to set up each one, with the exact file paths and formats from the official Codex docs. For a large catalogue of trading MCP servers, each tagged by what it can do with your money, see **[quants.md/mcps](https://quants.md/mcps/)** and **[quants.md/brokers](https://quants.md/brokers/)**.

**Money tags:** 🟢 Read-only · 🟡 Paper first · 🔴 Can trade live

> [!IMPORTANT]
> Build the [guardrails](guardrails.md) **before** you add anything tagged 🔴.

---

## 🔌 MCP servers in Codex

Codex stores MCP configuration in `config.toml`. By default that is `~/.codex/config.toml`, but you can also scope MCP servers to one project with `.codex/config.toml` in the project folder (trusted projects only). Each server gets its own `[mcp_servers.<server-name>]` table. The example from the Codex docs:

```toml
# ~/.codex/config.toml  (or .codex/config.toml in your project)
[mcp_servers.context7]
command = "npx"
args = ["-y", "@upstash/context7-mcp"]
```

You can also add a server from the terminal, which writes the same config for you:

```bash
codex mcp add context7 -- npx -y @upstash/context7-mcp
codex mcp list        # see what is configured
```

Inside a Codex session, `/mcp` shows the active servers. Use the same pattern for any data server below: take the launch command from the server's own README, and keep API keys in environment variables, never in the config file you commit.

Source: [Codex docs: Model Context Protocol](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## 📡 Data (start here: all read-only)

| Tool | What you get | Tag |
|---|---|---|
| [Alpha Vantage MCP](https://quants.md/mcps/alpha-vantage-mcp/) | Stocks, options with Greeks, fundamentals, FX, crypto, indicators, macro; free key | 🟢 |
| [Financial Datasets MCP](https://quants.md/mcps/financial-datasets-mcp-server/) | Prices, statements and filings for 30k+ tickers | 🟢 |
| [Massive (ex-Polygon) MCP](https://quants.md/mcps/mcp-massive/) | Stocks, options, FX, crypto, futures, news | 🟢 |
| [yahoo-finance-mcp](https://quants.md/mcps/yahoo-finance-mcp/) | Free Yahoo data: prices, statements, options, news | 🟢 |
| [FRED MCP](https://quants.md/mcps/fred-mcp-server/) | 800k+ macro series for regime and rates research | 🟢 |
| [SEC EDGAR MCP](https://quants.md/mcps/sec-edgar-mcp/) | Filings, XBRL financials, insider transactions | 🟢 |
| [CoinGecko MCP](https://quants.md/mcps/coingecko-mcp/) | Keyless crypto prices and markets, the easiest crypto start | 🟢 |
| [DexPaprika MCP](https://quants.md/mcps/dexpaprika-mcp/) | DEX trades, pools, tokens across 30+ chains, no key | 🟢 |
| [Bitquery MCP](https://quants.md/mcps/bitquery-mcp/) | On-chain trading analytics incl. Hyperliquid & Polymarket flows | 🟢 |
| [0xArchive MCP](https://quants.md/mcps/0xarchive-mcp/) | Historical Hyperliquid/Lighter order books, trades and funding | 🟢 |
| [hedge-fund-tracker](https://quants.md/mcps/hedge-fund-tracker/) | 13F/13D filings with summaries | 🟢 |
| [TradingAgentStack MCP](https://tradingagentstack.com/mcp/) | Strategies run forward daily on paper money (each bot's record and stage), verified track records for Hyperliquid vaults and AI agents, who places the order on each broker MCP, and safety scores for trading tools; free, no key | 🟢 |

## 🏦 Brokers & venues (paper first!)

| Venue | Page on quants.md | Notes |
|---|---|---|
| Alpaca (US) | [Alpaca tools](https://quants.md/brokers/alpaca/) | Free paper account: the best place to start |
| Interactive Brokers (global) | [IBKR tools](https://quants.md/brokers/interactive-brokers/) | Official connector + community servers |
| Zerodha (India) | [Zerodha tools](https://quants.md/brokers/zerodha/) | Kite MCP: holdings, orders, quotes |
| QuantConnect | [QuantConnect tools](https://quants.md/brokers/quantconnect/) | Run LEAN backtests from Codex |
| TradingView | [TradingView tools](https://quants.md/brokers/tradingview/) | Compile Pine Script, run indicators |
| CCXT (100+ crypto exchanges) | [CCXT tools](https://quants.md/brokers/ccxt/) | Keys stay local; live is opt-in with caps |
| Hyperliquid | [Hyperliquid tools](https://quants.md/brokers/hyperliquid/) | On-chain perps |
| Polymarket / Kalshi | [Polymarket](https://quants.md/brokers/polymarket/) · [Kalshi](https://quants.md/brokers/kalshi/) | Prediction markets |
| All brokers | [quants.md/brokers](https://quants.md/brokers/) | 24 venues |

## 🧠 Skills

A skill is a folder with a `SKILL.md` file (plus optional scripts and references). `SKILL.md` must include a `name` and a `description` in its front matter, followed by the instructions. For repositories, Codex scans `.agents/skills` in every directory from your current working directory up to the repository root. Personal skills live in `$HOME/.agents/skills`.

**How to use one:** in the Codex CLI or IDE extension, type `$` to mention a skill or run `/skills` to pick one. Codex can also choose a skill by itself when your task matches the skill's description. In ChatGPT, type `@` to select a skill.

This repo ships six skills in [`.agents/skills/`](../.agents/skills/):

| Skill | Use it to | Tag |
|---|---|---|
| [`$learn`](../.agents/skills/learn/SKILL.md) | Get a personal tutor that assesses your level and walks the learning map | 🟢 |
| [`$explain <strategy>`](../.agents/skills/explain/SKILL.md) | Understand any strategy page with a numeric example, a synthetic run and a quiz | 🟢 |
| [`$backtest <idea>`](../.agents/skills/backtest/SKILL.md) | Turn an idea into a spec and an honest backtest with `code/qtlib.py` | 🟢 |
| [`$quiz <topic>`](../.agents/skills/quiz/SKILL.md) | Practise for interviews, 8 questions from easy to hard | 🟢 |
| [`$critique <file>`](../.agents/skills/critique/SKILL.md) | Get a hostile pass / fix / reject review of a backtest or spec | 🟢 |
| [`$desk <ticker>`](../.agents/skills/desk/SKILL.md) | Run the trading desk on one ticker: GPT-6.3 Astra plan, backtest, committee, verdict, paper order | 🟢 |

Write your own in the same format:

```markdown
---
name: honest-backtest
description: Enforce next-bar fills, costs, a point-in-time universe and a hold-out in every backtest. Use when writing or reviewing backtest code.
---

1. Signals use only data available at the time. Trades execute on the next bar.
2. Every trade pays costs. Report net and gross.
3. Keep an untouched hold-out and report it separately.
```

Source: [Codex docs: Build skills](https://learn.chatgpt.com/docs/build-skills)

## 🕵️ Custom agents (subagents)

Codex can hand parts of a task to subagents and handles the orchestration itself: spawning them, routing follow-up instructions, waiting for results and closing their threads. You can define your own **custom agents** as standalone TOML files, one agent per file:

- `.codex/agents/` in your project for project-scoped agents
- `~/.codex/agents/` for personal agents

Every custom agent file must define `name`, `description` and `developer_instructions`. Optional keys include `model` and `model_reasoning_effort`.

**Example: a backtest skeptic.** Save as `.codex/agents/skeptic.toml`:

```toml
name = "skeptic"
description = "Hostile reviewer for backtests and strategy specs. Use after any backtest, before paper trading."
developer_instructions = """
You are a skeptical portfolio manager at a quant fund who has seen hundreds of backtests fail live.
Read the strategy code, its spec and backtesting/pitfalls.md.
Hunt for look-ahead, survivorship bias, missing costs, impossible fills, overfitting, regime dependence and hidden beta.
Cite exact line numbers. Run the code to get numbers; never invent results.
Output: verdict (pass / fix / reject), the top 5 issues ranked by severity with the fix for each, and the 3 tests to run next.
You review only. Never edit files and never call broker or exchange tools.
"""
```

Then ask Codex: *“Have the skeptic agent review `code/strategies/dual_momentum.py` and report back.”* A fresh agent that didn't write the code is a better reviewer.

Source: [Codex docs: Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## 🪝 What about hooks?

Codex also supports hooks (for example a check that runs before a tool call), configured as described in the [Codex hooks docs](https://learn.chatgpt.com/docs/hooks). They can be a useful extra layer, but **don't rely on them for money safety**: the paper-only switch, order-size cap and kill switch belong in your own order code. See [guardrails](guardrails.md).

## More

- Learn the maths behind the strategies in 3D: [hft.md](https://hft.md)
- 315 trading bots for Grok, for comparison: [hft.md/grok-bots](https://hft.md/grok-bots/)
- 1,569 AI trading prompts & skills from GitHub: [hft.md/prompts](https://hft.md/prompts/)

[![Ask ChatGPT](https://img.shields.io/badge/Ask_ChatGPT-→-10A37F?style=for-the-badge&logo=openai&logoColor=white)](https://chatgpt.com/?q=I%20want%20to%20set%20up%20Codex%20for%20trading%20research.%20My%20market%20is%20%5BUS%20stocks%20%2F%20Indian%20stocks%20%2F%20crypto%20%2F%20prediction%20markets%5D%20and%20I%20want%20%5Bresearch%20only%20%2F%20paper%20trading%5D.%20Using%20the%20MCP%20server%20catalogue%20at%20https%3A%2F%2Fquants.md%2Fmcps%2F%20and%20the%20broker%20pages%20at%20https%3A%2F%2Fquants.md%2Fbrokers%2F%2C%20recommend%20a%20minimal%20stack%20of%20at%20most%204%20MCP%20servers%2C%20explain%20what%20each%20does%20and%20its%20money-risk%20tag%20%28read-only%2C%20paper%20first%2C%20can%20trade%20live%29%2C%20give%20me%20the%20%5Bmcp_servers%5D%20entries%20for%20~%2F.codex%2Fconfig.toml%2C%20and%20the%20install%20order%20with%20read-only%20data%20first.%20Then%20list%20the%20guardrails%20I%20must%20build%20in%20code%20before%20adding%20anything%20that%20can%20place%20orders.)

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[🗺️ Learning map](../learning-map/README.md)** · **[🏠 Home](../README.md)** · **[📈 Strategies](../strategies/README.md)** · **[🤖 ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>


</div>
