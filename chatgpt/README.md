# 🤖 ChatGPT for trading

How to use **ChatGPT** (chat) and **Codex** (agentic coding) with **GPT-6.3 Astra** as your **tutor**, **research assistant**, **quant developer** and **skeptical risk manager**, safely.

| Page | What's inside |
|---|---|
| [🚀 Getting started](getting-started.md) | ChatGPT vs Codex, install, first session, persistent mode, project setup |
| [💬 100 copy-paste prompts](prompts.md) | Learning, research, coding, backtesting, risk, journaling, one click each |
| [🔁 Research workflows](workflows.md) | Idea → spec → backtest → walk-forward → skeptic → paper → live |
| [🧩 MCP servers, skills & agents](mcp-skills-agents.md) | Data and broker MCP servers, this repo's Codex skills, a skeptic custom agent |
| [🛡️ Guardrails](guardrails.md) | Keep your agent on paper until *you* say otherwise |
| [📄 AGENTS.md template](templates/AGENTS.md) | Drop-in project instructions for your own trading research repo |
| [Run the desk](run-the-desk.md) | Run the openai-tradingagents desk from Codex, or check its report in a ChatGPT chat |

## What to use when

| Use | For | How |
|---|---|---|
| **ChatGPT** (web, desktop, mobile) | Learning, explaining, quizzes, planning, reading papers, research chats | Click any **Ask ChatGPT** button in this repo and pick **GPT-6.3 Astra** in the model picker |
| **Codex** (CLI, IDE extension, ChatGPT desktop app) | Writing and running code, backtests, reviews, agents, anything that touches your files | Clone this repo, run `codex` in the folder; [AGENTS.md](../AGENTS.md) loads automatically |
| **Codex + persistent mode** | Long jobs: big parameter sweeps, walk-forward runs, full research loops | GPT-6.3 Astra + the ∞ button ([how](getting-started.md#persistent-mode-for-long-backtests)) |

## What it is great at (and what it isn't)

| ✅ Great at | ⚠️ Be careful | ❌ Don't |
|---|---|---|
| Explaining concepts at your level, quizzing you | Numbers it states from memory: verify with code or data | Let it place live orders without guardrails |
| Turning papers and ideas into precise rules | Market “predictions”: it has no crystal ball | Treat its backtest as truth without review |
| Writing, debugging and reviewing backtest code | Recent events: use web search or data tools | Paste API secrets into chat |
| Playing hostile reviewer on your results | Over-confident strategy claims, so ask it to argue the other side | Skip paper trading because the code “looks right” |
| Building dashboards, journals, reports | | |

## This repo is Codex-ready

- **Every page** has **Ask ChatGPT** buttons that open chatgpt.com with a ready prompt, and many have a `codex "..."` command you can run in the repo folder.
- **Open this repo in Codex** and you get six skills (in `.agents/skills/`), including `$desk`, which runs the trading desk. In the Codex CLI or IDE extension, type `$` to mention a skill or run `/skills` to pick one. Codex can also choose a skill by itself when your request matches it.

| Skill | What it does |
|---|---|
| `$learn` | Personal tutor: assesses your level and walks the learning map with you |
| `$explain <strategy>` | Explains any strategy page simply, with a numeric example and a quiz |
| `$backtest <idea>` | Turns an idea into a spec and an honest backtest using `code/qtlib.py` |
| `$quiz <topic>` | Interview-style quiz on any topic, one question at a time |
| `$critique <file>` | Hostile quant review of a backtest or strategy |
| `$desk <ticker>` | Runs the trading desk on a ticker and explains its GO, GO SMALLER or NO-GO verdict, on paper by default ([how](run-the-desk.md)) |

**▶ Run it in Codex** (in the repo folder, after `git clone`):

```bash
codex "Read AGENTS.md and chatgpt/README.md, then use the learn skill with me. Start by asking my current level in maths, coding and markets, one question at a time."
```

More on skills, MCP servers and custom agents: [MCP servers, skills & agents](mcp-skills-agents.md).

## Go further

- **[1,569 AI trading prompts](https://hft.md/prompts/)** collected on hft.md, with licence and money-risk tags
- **[MCP servers for traders](https://quants.md/mcps/)** and **[broker connectors](https://quants.md/brokers/)** on quants.md, each tagged read-only / paper-first / can-trade-live (MCP servers work in Codex)
- Learn the maths behind every strategy in 3D at **[hft.md](https://hft.md)**

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[🗺️ Learning map](../learning-map/README.md)** · **[🏠 Home](../README.md)** · **[📈 Strategies](../strategies/README.md)** · **[🤖 ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>


</div>
