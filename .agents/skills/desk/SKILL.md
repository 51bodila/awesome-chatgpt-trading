---
name: desk
description: Run the openai-tradingagents desk on a ticker and explain its GO / GO SMALLER / NO-GO verdict. Use when the user asks to run the desk, analyse or research a ticker (for example "Run the desk on AAPL"), or asks what the latest desk report says.
---

Ticker: the symbol the user gave with this skill (for example `$desk AAPL`). If none was given, ask for one symbol.

The desk lives in `desk/` (`desk/README.md` if present). Research and paper trading only. Not financial advice.

1. `cd desk`. If `.venv` is missing, run the installer: `sh install.sh` on macOS / Linux, `powershell -ExecutionPolicy Bypass -File .\install.ps1` on Windows. Tell me it can take a few minutes.
2. Run `.venv/bin/openai-tradingagents doctor` (Windows: `.venv\Scripts\openai-tradingagents.exe doctor`). Tell me which tools are installed and whether an OpenAI key or a Codex login is available. Say only "set" or "missing" for each key, never the value.
3. If the doctor shows an `OPENAI_API_KEY` or a working `codex` login, run `.venv/bin/openai-tradingagents <SYMBOL>` (Windows: `.venv\Scripts\openai-tradingagents.exe <SYMBOL>`). If neither is available, run `.venv/bin/openai-tradingagents <SYMBOL> --dry-run` (Windows: `.venv\Scripts\openai-tradingagents.exe <SYMBOL> --dry-run`), explain that nothing was called, and tell me how to add a key myself (in `desk/.env`, which I edit, not you) or how to log in with `codex login` and then `.venv/bin/openai-tradingagents vibe-login` (Windows: `.venv\Scripts\openai-tradingagents.exe vibe-login`). Both open a browser, so I run them myself.
4. Open the newest `desk/reports/<TICKER>-*.md` report (not a `-datapack` file) and read it to me as described below.

How to read the report:
- **Final verdict** is the one that counts. It combines the judge's call with the Python checks; Python can only make it stricter, never looser.
- **Hard rules** and **Trading laws** are checked in Python. Any FAIL means NO-GO; SIZE CUT means the position was made smaller. List every FAIL and SIZE CUT with its reason.
- **Judge**: the model's verdict, direction, entry, stop, Target 1 and Target 2, and its reasons. Then **Where the systems disagree**: always mention these.
- **Computed in Python**: position size, risk in dollars and reward to risk. Check they match the capital used (default 10,000).
- **Target position** is the exact order `--paper` would build. "none" means no trade.
- **Cost**: what the run cost in tokens and dollars.

Summarise as a short table (Final verdict, direction, entry, stop, Target 1, Target 2, size, risk in dollars, rules, laws), then the top 3 reasons for and against in plain English. Offer the `risk-judge` agent (`.codex/agents/risk-judge.toml`) for a second opinion that argues against the trade.

Paper first:
- Never run `--paper --send`, `--live` or `--send` unless I typed that exact request in this session. A verdict of GO is not permission.
- Real money (`--live`) also needs settings that only I can make. Never edit `desk/.env` values for me, never enable live trading, never remove or weaken a safety check.
- Never print, log or commit API keys or secrets.
- Recommend at least several weeks of paper trading, with a score check (`openai-tradingagents score`), before anyone thinks about real money.
