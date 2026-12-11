<sub>[Strategies](../README.md) › [🌍 Multi-asset](README.md)</sub>

# Time-series momentum (trend following)

> **Each market on its own: long if it's been going up, short if down.**

[![Ask ChatGPT](https://img.shields.io/badge/Ask_ChatGPT-→-10A37F?style=for-the-badge&logo=openai&logoColor=white)](https://chatgpt.com/?q=Read%20https%3A%2F%2Fgithub.com%2F51bodila%2Fawesome-chatgpt-trading%2Fblob%2Fmain%2Fstrategies%2Fmulti-asset%2Ftime-series-momentum.md%20and%20teach%20me%20the%20%22Time-series%20momentum%20%28trend%20following%29%22%20trading%20strategy%20like%20I%27m%20a%20smart%2015-year-old.%20Use%20one%20concrete%20numeric%20example%2C%20explain%20why%20it%20might%20work%20and%20how%20it%20fails%2C%20then%20quiz%20me%20with%203%20questions%20one%20at%20a%20time%20and%20wait%20for%20my%20answers.)

| Level | Holding period | Markets | Runnable code |
|---|---|---|---|
| 🟢 Beginner | Monthly | Futures/ETFs across stocks, bonds, FX, commodities | [`code/strategies/time_series_momentum.py`](../../code/strategies/time_series_momentum.py) |

## 💡 The idea in plain English

Look at each asset alone. If its past-year return is positive, be long; if negative, be short. Size every position so each contributes similar risk. This is the core of what managed-futures (CTA) funds do, and it has historically done well in long bear markets.

## 🤔 Why might it work?

- Under-reaction then over-reaction to news creates trends.
- Central banks and hedgers trade slowly, and that leaves persistent moves.

## 📐 The rules

1. Signal: sign of the 12-month return (or a blend of 1, 3, 12 months).
2. Size: target ~10% annual volatility per asset using recent volatility (EWMA).
3. Average across 10+ diversified assets, rebalance monthly (or weekly).

## 🗂️ Data you need

- Daily prices of futures or liquid ETFs

## ⚠️ How it fails (read this twice)

- Choppy, trendless years are painful; trend following can underperform for years.
- Futures need proper roll-adjusted data.

## 🧪 Run it yourself

```bash
git clone https://github.com/51bodila/awesome-chatgpt-trading && cd awesome-chatgpt-trading
pip install -r code/requirements.txt
python code/strategies/time_series_momentum.py            # real data from Yahoo Finance
python code/strategies/time_series_momentum.py --synthetic # offline, random data (a good strategy should NOT shine here)
python code/strategies/time_series_momentum.py --plot      # save an equity curve PNG
```

**▶ Run it in Codex** (in the repo folder, after `git clone`):

```bash
codex "Run python code/strategies/time_series_momentum.py --synthetic, then read strategies/multi-asset/time-series-momentum.md and explain the output table to me. Then suggest one honest robustness test, implement it, and run it."
```

## 🤖 Learn it with ChatGPT: one click each

| What you want | Click |
|---|---|
| Explain it simply + quiz me | [▶ Ask ChatGPT](https://chatgpt.com/?q=Read%20https%3A%2F%2Fgithub.com%2F51bodila%2Fawesome-chatgpt-trading%2Fblob%2Fmain%2Fstrategies%2Fmulti-asset%2Ftime-series-momentum.md%20and%20teach%20me%20the%20%22Time-series%20momentum%20%28trend%20following%29%22%20trading%20strategy%20like%20I%27m%20a%20smart%2015-year-old.%20Use%20one%20concrete%20numeric%20example%2C%20explain%20why%20it%20might%20work%20and%20how%20it%20fails%2C%20then%20quiz%20me%20with%203%20questions%20one%20at%20a%20time%20and%20wait%20for%20my%20answers.) |
| Write the full Python backtest | [▶ Ask ChatGPT](https://chatgpt.com/?q=Using%20https%3A%2F%2Fgithub.com%2F51bodila%2Fawesome-chatgpt-trading%2Fblob%2Fmain%2Fstrategies%2Fmulti-asset%2Ftime-series-momentum.md%20as%20the%20spec%2C%20write%20a%20complete%2C%20runnable%20Python%20backtest%20of%20%22Time-series%20momentum%20%28trend%20following%29%22%20with%20pandas%20and%20yfinance.%20Rules%3A%20signals%20use%20only%20past%20data%2C%20trades%20execute%20next%20bar%2C%20include%2010%20bps%20costs%2C%20report%20CAGR%2C%20Sharpe%2C%20max%20drawdown%20and%20turnover%20for%20the%20full%20sample%20and%20an%20untouched%20last-30%25%20hold-out.%20Explain%20each%20block%20of%20code.) |
| Tear it apart like a skeptical PM | [▶ Ask ChatGPT](https://chatgpt.com/?q=Act%20as%20a%20skeptical%20quant%20reviewer.%20For%20the%20%22Time-series%20momentum%20%28trend%20following%29%22%20strategy%20described%20at%20https%3A%2F%2Fgithub.com%2F51bodila%2Fawesome-chatgpt-trading%2Fblob%2Fmain%2Fstrategies%2Fmulti-asset%2Ftime-series-momentum.md%3A%20list%20the%207%20most%20likely%20reasons%20a%20backtest%20of%20it%20would%20look%20better%20than%20reality%20%28look-ahead%2C%20survivorship%2C%20costs%2C%20capacity%2C%20data-mining%2C%20regime%20change%2C%20crowding%29%20and%20give%20me%20a%20concrete%20test%20for%20each.) |
| Research variations worth testing | [▶ Ask ChatGPT](https://chatgpt.com/?q=Give%20me%205%20sensible%20research%20variations%20of%20the%20%22Time-series%20momentum%20%28trend%20following%29%22%20strategy%20%28https%3A%2F%2Fgithub.com%2F51bodila%2Fawesome-chatgpt-trading%2Fblob%2Fmain%2Fstrategies%2Fmulti-asset%2Ftime-series-momentum.md%29%20that%20I%20could%20test%2C%20ranked%20by%20how%20likely%20they%20are%20to%20be%20robust%20rather%20than%20overfit%2C%20and%20say%20what%20result%20would%20make%20me%20reject%20each%20one.) |

## 📘 Learn the maths behind it (free, interactive 3D on hft.md)

- [Volatility scaling](https://hft.md/formulas/time-series/volatility-scaling/)
- [EWMA volatility](https://hft.md/formulas/time-series/ewma-volatility/)
- [Autocorrelation](https://hft.md/formulas/time-series/autocorrelation/)
- [How elite funds survive a crash](https://hft.md/crash/)
- [All 94 quant formulas](https://hft.md/formulas/) · [The full 21-lesson course](https://hft.md/learn/)

## 🧰 MCP servers for this (they work in Codex too)

- Browse more trading MCP servers at **[quants.md](https://quants.md/mcps/)**

## 📄 Original research

Moskowitz, T. J., Ooi, Y. H. & Pedersen, L. H. (2012). *Time Series Momentum.* Journal of Financial Economics, 104(2).

<sub>Search the title on Google Scholar or SSRN for a free version. Ask ChatGPT to summarise it with the [strategy-from-paper workflow](../../chatgpt/workflows.md#2-paper--rules).</sub>

## 🔗 Related strategies

[Trend-filter asset allocation (10-month SMA)](trend-filter-asset-allocation.md) · [Dual momentum](dual-momentum.md) · [Value + momentum everywhere](value-and-momentum-everywhere.md) · [Risk parity](risk-parity.md) · [Volatility-managed portfolios](volatility-targeting.md) · [Halloween effect (“Sell in May”)](halloween-sell-in-may.md)

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

> [!CAUTION]
> Educational content, not financial advice. Past performance in papers and backtests does not guarantee future results. Paper-trade first.

---

<div align="center">

**[🗺️ Learning map](../../learning-map/README.md)** · **[🏠 Home](../../README.md)** · **[📈 Strategies](../../strategies/README.md)** · **[🤖 ChatGPT for trading](../../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>

</div>
