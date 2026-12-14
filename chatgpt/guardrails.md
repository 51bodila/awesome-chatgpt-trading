<sub>[ChatGPT for trading](README.md)</sub>

# 🛡️ Guardrails: keep Codex on paper until you say otherwise

AI agents connected to brokers are powerful and can make expensive mistakes fast. Set up guardrails **before** you connect any tool that can place orders.

## The principles

1. **Read-only first.** Start with data-only MCP servers. Add trading tools later.
2. **Paper by default.** Live trading should require a deliberate, explicit switch.
3. **Hard limits in code, not in prompts.** A prompt can be ignored or misunderstood; a check in your order code that refuses the order can't.
4. **Ask before every broker call.** At least until you trust the setup. Write it into your [AGENTS.md](templates/AGENTS.md) and keep Codex's approvals on.
5. **Log everything.** Every order Codex sends and every broker reply, append-only.
6. **No secrets in code or chat.** Use environment variables.
7. **Separate account.** If you go live, use a dedicated sub-account with a small balance and no withdrawal permissions for API keys.

## Guardrails to build into your code

Put every order through one function (for example `place_order()`) and make it refuse anything that breaks a rule. Ask Codex to write these with tests, then read the code yourself.

| Guardrail | What it does |
|---|---|
| **Paper-only switch** | Uses the paper endpoint unless an environment variable such as `TRADING_LIVE=1` is set *and* you confirm in the terminal. Default is paper. |
| **Max order size** | Rejects any single order above a notional cap you set |
| **Market-hours check** | No orders outside the regular session for your exchange |
| **Daily-loss kill switch** | Once the day's loss passes your limit, cancels open orders, blocks new ones and needs a manual reset |
| **Trade-only API keys** | Keys created with trading permission only: no withdrawals, IP allow-listed where the broker supports it |
| **Keys from env vars** | Code reads keys from environment variables or a `.env` file that is in `.gitignore`; never hard-coded, never pasted into chat |
| **Audit log** | Appends every order, broker reply and rejection to a log file |
| **Look-ahead check** | Tests that a signal at bar *t* only uses data up to *t* and trades on bar *t+1* |
| **Pre-trade checklist** | Final GO / NO-GO on spec, size, stop, daily loss and paper vs live before anything goes live |

For a final review before going live, run the [skeptic custom agent](mcp-skills-agents.md#-custom-agents-subagents) or the `$critique` skill on your order code.

## Codex settings that help

- **Sandbox and approvals.** Codex runs commands in a sandbox and asks for your approval before stepping outside it. Keep Codex sandboxed (`workspace-write`, or `read-only` while you only research) with approvals on request, and never use full access (`danger-full-access`) in a project that holds broker keys. See [Codex docs: sandboxing](https://developers.openai.com/codex/concepts/sandboxing).
- **Project rules in AGENTS.md.** Put the safety rules from the [AGENTS.md template](templates/AGENTS.md) in your project root. Codex reads AGENTS.md before doing any work.
- **Hooks as an extra layer.** Codex can run a hook before a tool call (for example to stop a broker tool call when `TRADING_LIVE` is not set). Hooks must be reviewed and trusted before they run; see the [Codex hooks docs](https://learn.chatgpt.com/docs/hooks) for the format. Treat a hook as a second lock, never as the only one: the kill switch stays in your order code.
- **No live keys in long runs.** Run [persistent mode](getting-started.md#persistent-mode-for-long-backtests) only in research or paper-only projects.

## Know what a tool can do with your money

quants.md tags every [MCP server](https://quants.md/mcps/) and [broker connector](https://quants.md/brokers/) as **Read-only**, **Paper first** or **Can trade live**. Check the tag before installing anything, and read its source.

[![Ask ChatGPT](https://img.shields.io/badge/Ask_ChatGPT-→-10A37F?style=for-the-badge&logo=openai&logoColor=white)](https://chatgpt.com/?q=I%27m%20about%20to%20connect%20Codex%20to%20a%20broker%20through%20an%20MCP%20server.%20Give%20me%20a%20security%20checklist%3A%20API%20key%20scopes%2C%20withdrawal%20permissions%2C%20IP%20allow-listing%2C%20sub-accounts%2C%20paper%20vs%20live%20endpoints%2C%20order%20checks%20in%20code%20that%20block%20orders%20%28paper-only%20switch%2C%20max%20order%20size%2C%20daily-loss%20kill%20switch%29%2C%20Codex%20sandbox%20and%20approval%20settings%2C%20logging%2C%20and%20what%20to%20test%20before%20enabling%20live%20trading.%20Then%20list%20the%205%20most%20likely%20ways%20an%20AI%20agent%20could%20lose%20me%20money%20and%20the%20guardrail%20for%20each.)

## Agents that read the web can be steered

OpenAI's GPT-6.3 Astra system card reports that Astra resisted all five independent prompt-injection attacks in 59.03% of cases, against 74.46% for GPT-6.2 Astra. Text hidden in a news article, a tweet or a web page can push an agent off its task. Keep research (reads the web) and order placement (touches the broker) in separate processes, and keep broker keys out of any folder the research agent can read.

> [!WARNING]
> No guardrail is perfect. Never connect an account holding money you can't afford to lose to an autonomous agent.

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[🗺️ Learning map](../learning-map/README.md)** · **[🏠 Home](../README.md)** · **[📈 Strategies](../strategies/README.md)** · **[🤖 ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>


</div>
