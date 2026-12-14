<sub>[ChatGPT for trading](README.md)</sub>

# Run the desk from ChatGPT or Codex

The [desk](../desk/) is **openai-tradingagents**: one command that has GPT-6.3 Astra plan a trade, cheaper models and open-source trading tools do the research, Astra give a GO / GO SMALLER / NO-GO verdict, and Python rules check every number. Where you run it decides what it can do.

| Where | What works | Can it place orders? |
|---|---|---|
| Codex (ChatGPT desktop app, CLI or web) | Installs and runs the desk, reads the report, explains the verdict | Paper by default, and only when you ask for an order. Live orders only through the desk's gated `--live --send`, and only when you type that exact request |
| ChatGPT chat | Research only: critique a report you paste in | No |

## Codex: the full desk

1. Open this repo in Codex (the Codex tab of the ChatGPT desktop app, `codex` in a terminal, or Codex on the web with the repo connected).
2. Type: **Run the desk on AAPL**. You can also type `$desk AAPL` to call the [desk skill](../.agents/skills/desk/SKILL.md) directly.
3. Codex follows [AGENTS.md](../AGENTS.md): it runs the installer if needed, checks `openai-tradingagents doctor`, runs the desk and summarises the verdict table from the newest report in `desk/reports/`.
4. For a second opinion, type: **Have the risk-judge agent review the latest desk report.** The [risk-judge](../.codex/agents/risk-judge.toml) is a custom agent whose only job is to argue against the trade.

What it needs:

- An `OPENAI_API_KEY` in `desk/.env` (you add it yourself) to use GPT-6.3 Astra, or a ChatGPT login through `codex login` (plus `openai-tradingagents vibe-login` once for Vibe-Trading), which runs the desk on the models your plan allows. With neither, Codex runs `--dry-run`, which shows every command and calls nothing.
- Python 3.11 to 3.13.

Rules Codex follows here:

- It never runs `--paper --send`, `--live` or `--send` unless you typed that exact request in the session. A GO verdict is not permission.
- It never prints your keys and never edits values in `desk/.env` for you.
- Real money is off by default and needs several separate settings that only you can make. Stay on paper first. Read [guardrails](guardrails.md) before connecting any broker.

**Long runs with persistent mode.** Persistent mode is off by default. In the ChatGPT desktop app go to Settings > General and turn on Persistent mode, pick GPT-6.3 Astra and select the infinity button (∞) next to the reasoning slider. In Codex you can also type `/persistent` (or `/goal`) followed by the task. Reasoning effort is fixed while it is on and it can use substantially more tokens, so give it one clear goal with a "done means" line (for example tests that must pass), turn on **Prevent sleep while running**, and never let two chats change the same files.

**Optional: Alpaca from Codex.** [.codex/config.toml](../.codex/config.toml) contains Alpaca's official MCP server ([alpacahq/alpaca-mcp-server](https://github.com/alpacahq/alpaca-mcp-server)), switched off and set to paper trading. To use it, install uv, export your Alpaca paper keys as `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` in your shell (never in the file), set `enabled = true` and run `/mcp` in Codex. `ALPACA_PAPER_TRADE = "false"` would mean real money: leave it at `"true"`. More on MCP servers, skills and agents: [mcp-skills-agents.md](mcp-skills-agents.md).

## ChatGPT chat: research only

A plain ChatGPT chat cannot run the desk and cannot place orders. It is still a good second reader:

1. Run the desk in Codex or a terminal, then open the report from `desk/reports/`.
2. Paste the whole report into a chat with GPT-6.3 Astra and ask:

```text
Here is a trading desk report. Act as a skeptical risk manager.
Check whether entry, stop and targets fit the price metrics, whether the size fits the capital,
where the systems disagree, and which upcoming events could break the thesis.
Give me agree / size down / reject, the 5 strongest arguments against the trade,
and what evidence would change your mind. Do not invent prices; say what is missing.
```

3. Treat the answer as one more opinion. ChatGPT cannot see live prices unless it searches, so check any number it gives you.

> [!WARNING]
> Research and paper trading only. Not financial advice. No model, rule set or verdict can promise a result.

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on X.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[Learning map](../learning-map/README.md)** · **[Home](../README.md)** · **[Strategies](../strategies/README.md)** · **[ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>

</div>
