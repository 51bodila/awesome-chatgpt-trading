# OpenAI TradingAgents

**Run a hedge fund desk of trading agents with GPT-6.3 Astra as the brain.**

Not affiliated with OpenAI, Tauric, HKUDS, virattt or Alpaca. Research and paper trading by default; no returns promised.

```
git clone https://github.com/51bodila/awesome-chatgpt-trading.git && cd awesome-chatgpt-trading/desk && ./install.sh
```

Built on HKUDS/Vibe-Trading, TauricResearch/TradingAgents and openai/openai-agents-python. The command-line tool is called `openai-tradingagents`. Ported from our own [Gemini-TradingAgents](https://github.com/51bodila/Gemini-TradingAgents). On Windows, run `powershell -ExecutionPolicy Bypass -File .\install.ps1` instead of `./install.sh`. Then run the tool from its environment: `.venv/bin/openai-tradingagents` on macOS and Linux, `.venv\Scripts\openai-tradingagents.exe` on Windows. The examples below write `openai-tradingagents` for short.

What it does, in four lines:

1. GPT-6.3 Astra (the brain) writes the trade idea: a thesis, an invalidation and a test plan.
2. Vibe-Trading pulls prices, fundamentals and news and backtests that plan, with a walk-forward check.
3. A committee argues it out: bull against bear, with a risk officer and a portfolio manager.
4. The Astra judge reads everything and sets GO, GO SMALLER or NO-GO, with entry, stop, Target 1, Target 2 and size.

After the judge, hard risk rules and 19 rules inspired by Jane Street's public materials run in plain Python. They can only cut a trade or shrink it, never loosen it.

**Requirements: Python 3.11, 3.12 or 3.13, and either an OpenAI API key or a ChatGPT plan with the Codex CLI.** Windows, macOS, Linux. Market data needs no extra keys. Yahoo Finance sometimes rate-limits or blocks requests; if price data fails, wait a few minutes and run again. On Windows with an antivirus that inspects HTTPS, a `CERTIFICATE_VERIFY_FAILED` error means Python does not trust the antivirus certificate: the installer adds `pip-system-certs` to `.tools\vibe` so it uses the Windows certificate store.

## What you need

| Path | Needs | Runs GPT-6.3 Astra? |
|---|---|---|
| API | `OPENAI_API_KEY` | yes |
| Codex | ChatGPT login (`codex login`) and `codex` on your PATH | yes with Codex CLI 0.177.1+; an older CLI falls back to `gpt-6.2-sol` and the report names the model that ran |
| ai-hedge-fund | `FINANCIAL_DATASETS_API_KEY` | optional stage |
| Paper orders | Alpaca paper keys (`ALPACA_KEY`, `ALPACA_SECRET`) | not a model step |
| Live orders | off by default, see [LIVE.md](LIVE.md) | not a model step |

```
openai-tradingagents AAPL

 1. strategist   the brain        GPT-6.3 Astra, high effort: thesis and test plan (through TradingAgents, or directly)
 2. collector    Vibe-Trading     prices, fundamentals, news; backtests the plan and runs a walk-forward test
 3. analyst      committee        bull vs bear vs risk officer vs portfolio manager   (2 and 3 run at the same time)
 4. judge        Agents SDK       GPT-6.3 Astra, xhigh effort: GO / GO SMALLER / NO-GO with entry, stop, Target 1, Target 2
 5. Python       hard rules       risk rules and Jane Street rules, only stricter; position size; optional Alpaca PAPER order
```

## Demo

Output of `openai-tradingagents AAPL --dry-run --backend api` (a dry run calls no model and needs no key; it prints every command the desk would run):

```text
Backend        dry-run
Strategist (TradingAgents not available) gpt-6.3-astra      dry-run  $ tradingagents -p <question> --model openai/gpt-6.3-astra --reasoning high --limit question.time=20m
Vibe-Trading   gpt-6.3-astra      dry-run  $ vibe-trading --no-rich -p "Data pack for AAPL ..." --max-iter 20
Investment committee (Vibe-Trading) gpt-6.3-astra      dry-run  $ vibe-trading --swarm-run investment_committee "{"target": "AAPL", "market": "US"}"
Judge          dry-run
Verdict: NO-GO
Report: reports/AAPL-20261211-2354-dryrun.md
TradingView: open Pine Editor, paste reports/AAPL_20261211-2354-dryrun.pine, click Add to chart
```

A dry run always ends in NO-GO, because no model was asked. A real run fills the same report with the thesis, the backtest, the committee and the judge's levels.

## What it is built on

| Job | Project | Stars (Dec 12, 2026) | License | Model |
|---|---|---|---|---|
| Data pack, backtests, walk-forward | [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) | 39,968 | MIT | collector |
| Investment committee (`--swarm-run investment_committee`) | [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) | 39,968 | MIT | analyst |
| Research agent for the brain's thesis | [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) | 126,096 | Apache-2.0 | strategist |
| Final judge | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | 31,159 | MIT | judge |
| Optional investor committee (`--only aihf`) | [virattt/ai-hedge-fund](https://github.com/virattt/ai-hedge-fund) | 65,079 | MIT | analyst |
| Optional paper orders from Codex (MCP) | [alpacahq/alpaca-mcp-server](https://github.com/alpacahq/alpaca-mcp-server) | 1,171 | MIT | none |

Stars from the GitHub API, as of Dec 12, 2026. openai-tradingagents installs these as separate tools and calls their command lines. It copies none of their code and imports none of them. TradingAgents and ai-hedge-fund say in their own docs that they do not place trades. The TradingAgents CLI is interactive, and with a provider other than Tauric it needs a Tauric API key (`TAURIC_API_KEY`) for filings and news. When the CLI is not usable, the desk sends the same question straight to the strategist model, and the stage status in the report says so. The alpaca-mcp-server defaults to paper trading (`ALPACA_PAPER_TRADE=true`). This desk is MIT. See [NOTICE.md](../NOTICE.md).

## Which model does which job

| Role | Default model | Reasoning effort | Job |
|---|---|---|---|
| strategist (the brain) | `gpt-6.3-astra` | high | thesis, invalidation, test plan; hands out the work |
| judge | `gpt-6.3-astra` | xhigh | final verdict and levels, through the OpenAI Agents SDK |
| analyst | `OTA_MODEL_FAST` (default `gpt-6.3-astra`) | low | committee and debate |
| collector | `OTA_MODEL_FAST` (default `gpt-6.3-astra`) | low | squeezes raw data and filings into short notes |

GPT-6.3 Astra lists at $8 per 1M input tokens and $40 per 1M output tokens, with a 1.05M token context and 128K max output (check openai.com/api/pricing before you rely on it). Any role can move to another model or effort in `.env` with `OTA_MODEL_<ROLE>` and `OTA_EFFORT_<ROLE>`, for example `OTA_MODEL_JUDGE` or `OTA_EFFORT_ANALYST`. `openai-tradingagents models` prints what is set.

## Install

Python 3.11, 3.12 or 3.13.

```
# macOS / Linux
./install.sh
.venv/bin/openai-tradingagents doctor

# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File .\install.ps1
.venv\Scripts\openai-tradingagents.exe doctor
```

The installer works like pipx: each tool gets its own environment, because their dependencies clash. `.venv` holds openai-tradingagents and the OpenAI Agents SDK; `.tools/vibe` holds Vibe-Trading; `.tools/aihf` holds ai-hedge-fund only with `--with-hedge-fund` (Windows: `-WithHedgeFund`); TradingAgents comes from npm into `.tools/ta` (it needs Node.js 20 or newer and has no Windows build; on Windows, and wherever it is missing, the strategist answers the same question directly and the report says so). openai-tradingagents runs each tool by full path. The installer copies `.env.example` to `.env`.

The commands below are written short. Either activate the venv first (`source .venv/bin/activate`; in Windows PowerShell `Set-ExecutionPolicy -Scope Process Bypass` and then `.venv\Scripts\Activate.ps1`), or put `.venv/bin/` (Windows: `.venv\Scripts\`) in front of `openai-tradingagents`.

Check the setup:

```
openai-tradingagents doctor        # which tools are installed, which keys are set (values never printed)
openai-tradingagents models        # which model does which job
```

## Two ways to run it

**A. With an OpenAI API key (GPT-6.3 Astra).** Put one key in `.env`:

```
OPENAI_API_KEY=...        # platform.openai.com
```

The desk calls the OpenAI Responses API directly. You pay per token at OpenAI's API prices.

**B. Without an API key, on your ChatGPT plan.** Install the Codex CLI and sign in once:

```
codex login
openai-tradingagents vibe-login        # Vibe-Trading's own ChatGPT login, once (opens a browser)
openai-tradingagents AAPL --backend codex
```

With no `OPENAI_API_KEY` set, the desk runs every model call through `codex exec` on your ChatGPT login, and usage counts against your plan's limits instead of a token bill. Codex CLI 0.177.1 or newer runs `gpt-6.3-astra` on a ChatGPT login (`npm install -g @openai/codex@latest`; `openai-tradingagents doctor` tells you when yours is too old). An older CLI refuses it: then the desk falls back to `gpt-6.2-sol` (change it with `OTA_CODEX_FALLBACK`), and the report says which model really ran for each role. Vibe-Trading's own ChatGPT login stays on the fallback model for Astra roles unless you set `OTA_VIBE_ASTRA=1`.

`--backend auto` (the default) picks the API when `OPENAI_API_KEY` is set, otherwise Codex when `codex` is on your PATH, otherwise it stops with a message that says what to set up. Force one with `--backend api` or `--backend codex`.

## Use

```
openai-tradingagents AAPL                          # all stages, one Markdown report in reports/
openai-tradingagents AAPL --dry-run                # print every command that would run, call nothing, no key needed
openai-tradingagents AAPL --fast                   # cheapest mode: short Vibe-Trading run, one committee call
openai-tradingagents AAPL --deep                   # heavier Vibe-Trading run: slower and costlier
openai-tradingagents AAPL --capital 10000          # size the position for this much capital
openai-tradingagents AAPL --only vibe,committee    # pick stages (brain, vibe, committee, aihf); the judge always runs
openai-tradingagents AAPL --backend codex          # force the ChatGPT login path
openai-tradingagents score                         # grade past calls against later prices
openai-tradingagents audit strategy.py --report r.md   # the brain lists bugs in a strategy, the judge confirms each one
```

Every run saves the data pack (`reports/<TICKER>-<time>-datapack.json` and `.md`): Python price metrics from Yahoo Finance with their as-of date, plus Vibe-Trading's prices, fundamentals, news and backtest with sources. The committee, the brain and the judge all work from it.

The report has the final verdict, the hard-rule checks, the judge's reasons and the conflicts it found between the systems, the position size computed in Python, the target position with Target 1 and Target 2, every tool's command and output, which model and backend ran each role, and a usage table with tokens and cost.

## Run it from Codex

Open this repo in Codex (the ChatGPT desktop app or the `codex` CLI) and say:

```
Run the desk on AAPL
```

Codex reads [AGENTS.md](../AGENTS.md) and the [`$desk` skill](../.agents/skills/desk/SKILL.md), runs `openai-tradingagents doctor`, then the desk, and walks you through the report. It never sends an order unless you ask for it, and live orders still need every gate below.

## Paper trading

`--paper` turns the latest verdict into Alpaca bracket orders: limit entry, stop-loss, whole shares; half the shares take profit at Target 1, the rest at Target 2 (one share: a single bracket to Target 2). It prints the order by default. `--send` posts it to `https://paper-api.alpaca.markets` with `ALPACA_KEY` and `ALPACA_SECRET` from an Alpaca paper account (no deposit needed). It refuses dry-run results and NO-GO verdicts. Stocks only.

```
openai-tradingagents AAPL --paper           # print the PAPER order
openai-tradingagents AAPL --paper --send    # send it to Alpaca PAPER
```

## Live trading (off by default)

Live trading is off unless you turn it on. Run it on paper first, and read [LIVE.md](LIVE.md) before you switch.

1. It needs both flags: `openai-tradingagents AAPL --live --send`. Without `--send` it only prints the order.
2. It needs `OTA_ENABLE_LIVE=yes` in `.env` and separate live keys `ALPACA_LIVE_KEY` and `ALPACA_LIVE_SECRET`.
3. You must type the symbol and quantity at the prompt to confirm; with no terminal input it refuses.
4. Hard caps apply: max notional per order `OTA_LIVE_MAX_NOTIONAL` (default 1000 USD), the daily loss limit, and a `KILL` file that blocks new orders.
5. Every live order goes to an append-only journal, and only `paper-api.alpaca.markets` and `api.alpaca.markets` are allowed as endpoints.

## Cost

Way A costs OpenAI API tokens at the role prices above. We have not yet measured a typical full report on the API, so we give no per-report figure here. Every report ends with a usage table that prints the tokens and the price for each stage, so you see the real cost of each run. Start with `--dry-run`, then `--fast`, and set a usage limit in your OpenAI account before you run it on a schedule. Way B uses your ChatGPT plan's limits and has no per-token bill.

## Hard rules

Checked in plain Python after the judge. The judge can be stricter, never looser; the final verdict is the stricter of the two. Every limit is set in `.env` (see `.env.example`).

| Rule | Default |
|---|---|
| Max loss at stop per trade | 1% of capital |
| Max position size | 20% of capital |
| Min reward:risk | 1.5 |
| Stop at least this many ATR(14) away | 0.5 |
| Entry no further from last close | 3% |
| Daily loss limit | 2% |
| Kill switch | a file named `KILL` blocks every trade |

## Jane Street rules inside

Inspired by Jane Street's public materials. Not affiliated with or endorsed by Jane Street. Jane Street offers no retail apps or accounts ([fraud and impersonation warnings](https://www.janestreet.com/fraud-and-impersonation-warnings/)).

Jane Street publishes no trading rulebook. The rules below come from its public materials (the [Probability & Markets guide](https://www.janestreet.com/static/pdfs/trading-interview.pdf), the podcast *Signals and Threads*, its tech blog), from *The Laws of Trading* (Wiley, 2019) by Agustin Lebron, a former Jane Street trader (paraphrased, as summarized in [this review](https://www.astralcodexten.com/p/your-book-review-the-laws-of-trading)), and from standard math. Only Jane Street lines are quoted word for word. Each one runs in plain Python after the judge. Like the hard rules, they can only block a trade or shrink it, never loosen it, and a missing answer counts as NO-GO. Several "half size" rules do not compound: the size is halved once.

| # | Rule | Source (exact quote, or "standard math") | What the code does |
|---|---|---|---|
| 1 | Fail closed on bad data | Jane Street, [Signals and Threads](https://signalsandthreads.com/finding-signal-in-the-noise/): "being sloppy with data science is fatal" | NO-GO if entry, stop, targets or ATR14 are missing, or the last bar is over 4 days old |
| 2 | Know why you trade | paraphrased from Agustin Lebron (ex-Jane Street), *The Laws of Trading*, 2019: know why you are trading before you trade | NO-GO without a thesis and an invalidation |
| 3 | Explain your edge | paraphrased from Lebron: if you cannot explain your edge in a few minutes, it is not a good one | NO-GO without an edge, or with more than 5 sentences |
| 4 | Who is on the other side? | Jane Street [guide](https://www.janestreet.com/static/pdfs/trading-interview.pdf): "Adverse selection is the idea that the trades you get to do are worse than they would appear" | NO-GO unless the judge names the counterparty and why they trade with you |
| 5 | Two independent yeses | repo idea (pre-trade checks) | NO-GO if the brain's plan or the committee points the other way; half size if the committee is neutral, split, missing, or has no real bear case (rubber stamp) |
| 6 | Don't chase | Jane Street guide (adverse selection) | NO-GO if the entry is more than 1 ATR beyond the last close in the trade direction |
| 7 | Cool off | repo idea (kill hierarchy) | NO-GO for 24 h after 3 losses in a row in the journal |
| 8 | Keep score | standard math (Brier score, calibration) | after 20 resolved calls, the judge's probability is scaled by hit rate / predicted rate (only ever down) |
| 9 | Positive expected value after costs | Jane Street guide: "If you know the expected value of something, you should be happy to buy for less or sell for more." Paraphrased from Lebron: if your costs look negligible next to your edge, one of the two estimates is wrong | EV in R from the judge's probability minus 0.05, half out at Target 1 and half at Target 2, minus fees (10 bps) and slippage (0.1 ATR); EV <= 0 is NO-GO |
| 10 | Never pay above value | Jane Street guide (expected value above); idea from RasmusCodes/figgie-bot | NO-GO if a long's entry is above p x Target 1 + (1 - p) x stop (mirror for shorts) |
| 11 | Size by edge | standard sizing math (Kelly/Thorp) | quarter Kelly; if it allows less than the 1% rule, the size is cut; Kelly <= 0 is NO-GO |
| 12 | Take only paid risks | paraphrased from Lebron: take only the risks you are paid for and hedge the rest | any unpaid risk the judge lists (earnings, macro, unlock) halves the size |
| 13 | The model may remember the test period | Jane Street blog, [Mitigating memorization in LLMs](https://blog.janestreet.com/mitigating-memorization-in-llms/): "A model may perform well on a historical benchmark by consulting its memorized knowledge of past outcomes" | half size unless out-of-sample data runs past the model cutoff date set in `.env` (default 2026-05-18, GPT-6.3 Astra's knowledge cutoff) |
| 14 | Edges decay | standard practice | half size if the backtest's recent half earned under 50% of the older half, lost money, or was not reported |
| 15 | Purged walk-forward | Jane Street blog, [Flex Model](https://blog.janestreet.com/flex-model-an-event-driven-feature-engineering-system/): "The same feature code ran live and in historical mode"; embargo idea from Kaggle Jane Street solutions | Vibe-Trading is asked for an embargo of max(lookback, holding period) bars between train and test; half size if it is shorter or not reported |
| 16 | Use liquid instruments | paraphrased from Lebron: express a risk through the most liquid instrument | position <= 1% of 20-day average dollar volume |
| 17 | Survive the unseen | paraphrased from Lebron: something that never happened can still happen | a 2 ATR gap past the stop must cost <= 3% of capital, otherwise the size is cut |
| 18 | The AI never types the order | repo ideas (pre-trade checks; one order per symbol and side) | `--paper` and `--live` refuse if any order field differs from the Python-validated plan, the endpoint is not on the allow-list, existing position + open orders + the new order exceed the 20% cap, or an open order on the same symbol and side exists |
| 19 | Limits are frozen | repo idea (an agent may never raise limits) | limits come only from `.env`; any extra field in the judge's output is dropped, and the prompt says it may not propose changing limits or disabling the kill switch |

Every rule, its result and its numbers go into the report. Each real run appends one line to `reports/journal.csv`. `openai-tradingagents score` resolves past calls against later daily bars (Target 1 before the stop is a win, the stop first is a loss, both in one bar is a loss) and prints the hit rate, mean predicted probability, Brier score and a calibration table. Thresholds are in `.env` (see `.env.example`).

Ideas from (no code copied): [voyager67/JaneStreet-Agentic-Skills](https://github.com/voyager67/JaneStreet-Agentic-Skills) (Apache-2.0), [EnriqueKhai/JaneStreetETC22](https://github.com/EnriqueKhai/JaneStreetETC22) (BSD-3-Clause), [RasmusCodes/figgie-bot](https://github.com/RasmusCodes/figgie-bot) (MIT), [scaomath/kaggle-jane-street](https://github.com/scaomath/kaggle-jane-street) and [evgeniavolkova/kagglejanestreet](https://github.com/evgeniavolkova/kagglejanestreet) (no license; ideas only).

## Data and keys

| Stage | With only an OpenAI key or a ChatGPT login | Optional key |
|---|---|---|
| Vibe-Trading (data pack, committee) | US stocks via yfinance and public APIs that need no key; crypto via the OKX public API | Finnhub, Alpha Vantage, Tiingo, FMP, FRED |
| TradingAgents | works from the data pack passed in the question | `TAURIC_API_KEY` lets it fetch filings, statements and news itself (tauric.ai) |
| ai-hedge-fund plugin | off | `FINANCIAL_DATASETS_API_KEY` (financialdatasets.ai) |
| Judge price metrics | Yahoo Finance chart data, computed in Python | none |

Yahoo Finance data is for personal use. openai-tradingagents fetches data at run time and never stores or redistributes it (`reports/` and caches are git-ignored).

## See it on TradingView

Every run also writes `reports/<TICKER>_<time>.pine`, a Pine Script v6 indicator with that run's entry, stop, Target 1, Target 2, verdict and panel filled in. Open the Pine Editor in TradingView, paste the file and click **Add to chart**. `openai_tradingagents/pine_template.pine` is the same script with blank levels.

## Credits

- Ported from [51bodila/Gemini-TradingAgents](https://github.com/51bodila/Gemini-TradingAgents) (MIT), our own repo: the same desk with Gemini models.
- [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) (MIT), [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) (Apache-2.0), [virattt/ai-hedge-fund](https://github.com/virattt/ai-hedge-fund) (MIT), [openai/openai-agents-python](https://github.com/openai/openai-agents-python) (MIT) and [alpacahq/alpaca-mcp-server](https://github.com/alpacahq/alpaca-mcp-server) (MIT), called as separate programs.
- `mandates/committee.yaml` follows the mandate format of ai-hedge-fund's `hedge_fund/fund/example.yaml` (MIT).

Research and paper trading by default. Live trading only when you enable it. Not financial advice.

---

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · part of awesome-chatgpt-trading · educational only, not financial advice</sub>
