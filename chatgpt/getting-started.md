<sub>[ChatGPT for trading](README.md)</sub>

# 🚀 Getting started with ChatGPT and Codex for trading

## ChatGPT vs Codex

| | **ChatGPT** (chatgpt.com, desktop, mobile) | **Codex** (CLI, IDE extension, ChatGPT desktop app) |
|---|---|---|
| Best for | Learning, explaining, planning, quick analysis | Building and running code in a project |
| Reads your files | Files you attach | Your whole repo |
| Runs code | In its own sandbox for analysis | On your machine, inside the Codex sandbox, with your approval |
| Connects to tools | Apps and connectors in ChatGPT | MCP servers, skills, custom agents ([details](mcp-skills-agents.md)) |
| In this repo | **Ask ChatGPT** buttons | `codex "..."` commands + six skills `$learn` `$explain` `$backtest` `$quiz` `$critique` `$desk` |

## Step 1: Learn with ChatGPT (2 minutes)

Click any **Ask ChatGPT** button in this repo. It opens a new chat with the prompt filled in. Pick **GPT-6.3 Astra** in the model picker, read the prompt, edit it to your situation, send.

[![Ask ChatGPT](https://img.shields.io/badge/Ask_ChatGPT-→-10A37F?style=for-the-badge&logo=openai&logoColor=white)](https://chatgpt.com/?q=You%20are%20my%20quant%20trading%20tutor.%20Before%20teaching%20anything%2C%20ask%20me%203%20questions%20one%20at%20a%20time%20about%20my%20background.%20Then%20explain%20what%20systematic%20trading%20is%20using%20an%20example%20from%20the%20market%20I%20care%20most%20about%2C%20and%20end%20with%20a%205-question%20quiz.)

## Step 2: Install Codex

Use the Codex app inside the ChatGPT desktop app, or install the Codex CLI with one of the commands from the [official Codex repo](https://github.com/openai/codex):

```bash
npm install -g @openai/codex      # needs Node.js
# or, on macOS
brew install --cask codex
```

Then run `codex` and choose **Sign in with ChatGPT** (works with Plus, Pro, Business, Edu and Enterprise plans). Install steps change over time, so if a command fails, follow the official [Codex docs](https://developers.openai.com/codex).

## Step 3: Open this repo

```bash
git clone https://github.com/51bodila/awesome-chatgpt-trading
cd awesome-chatgpt-trading
pip install -r code/requirements.txt
codex
```

Codex reads [AGENTS.md](../AGENTS.md) automatically before doing any work ([how AGENTS.md works](https://learn.chatgpt.com/docs/agent-configuration/agents-md)). That file tells it to act as your tutor and follow the honest-backtesting rules. Pick **GPT-6.3 Astra** as the model, then type `$learn` (or run `/skills` and choose **learn**).

Or start with a ready prompt:

**▶ Run it in Codex** (in the repo folder, after `git clone`):

```bash
codex "Read AGENTS.md, README.md and learning-map/README.md. Act as my tutor and follow the learn skill: ask my level one question at a time, then start Stage 1 with me."
```

## Persistent mode for long backtests

Some jobs take hours: a large parameter sweep, a walk-forward over 20 years, or a full idea → backtest → critique loop. For those, use **persistent mode** (beta):

1. In Codex in the ChatGPT desktop app, choose **GPT-6.3 Astra**.
2. Press the **∞** (infinity) button next to the reasoning slider.
3. Give it one clear task with a finish line, for example: “Run the walk-forward for every strategy in `code/strategies/`, save each results table to `results/`, then write a summary ranked by hold-out Sharpe.”

The model keeps working on that one task for up to 24 hours, checking its progress and trying different approaches. Persistent mode can use substantially more tokens, so keep the task specific. Source: [GPT-6.3 Astra in the Codex docs](https://learn.chatgpt.com/docs/whats-new/gpt-63-astra).

> [!WARNING]
> Never run persistent mode in a project that can place live orders. Long, unattended runs belong in research and paper-only folders. See [guardrails](guardrails.md).

## Step 4: Start your own research project

1. Create a new folder for your strategy research.
2. Copy the **[AGENTS.md template](templates/AGENTS.md)** into its root as `AGENTS.md`. It sets research rules Codex will follow (no look-ahead, costs, hold-out, paper-only).
3. Copy `code/qtlib.py` in, or let Codex build your own engine.
4. Add guardrails **before** any broker connection: [guardrails](guardrails.md).
5. Add data tools: [MCP servers, skills & agents](mcp-skills-agents.md).

## Step 5: Use the workflows

Follow the [research workflows](workflows.md): idea → spec → backtest → walk-forward → skeptic review → paper.

## Tips that make a big difference

- **Ask for the plan first.** “Before coding, write the plan and wait for my OK.”
- **Make it test itself.** “Run the script and show me the output”, not “write a script”.
- **Ask it to disagree.** “What's the strongest argument this strategy doesn't work?”
- **Keep a spec file.** Codex does better when the rules live in a file it can re-read.
- **Never paste secrets.** Use environment variables / `.env` files (and keep `.env` in `.gitignore`). More in [guardrails](guardrails.md).

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[🗺️ Learning map](../learning-map/README.md)** · **[🏠 Home](../README.md)** · **[📈 Strategies](../strategies/README.md)** · **[🤖 ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>


</div>
