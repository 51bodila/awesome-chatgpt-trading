<sub>[On-chain quant](README.md)</sub>

# 🎲 Prediction markets

A contract that pays $1 if an event happens trades between $0 and $1. Its price is the crowd's implied probability. Polymarket (crypto-based) and Kalshi (US-regulated) are the largest venues.

## The only question that matters

> Is my probability estimate **better calibrated** than the market's, by more than fees + spread?

Expected value per $1 contract bought at price q when you believe probability p: **EV = p − q** (before fees).

## A disciplined process

1. **Write your probability first**, before looking at the price (avoid anchoring).
2. Start from **base rates** (how often does this kind of event happen?), then update with evidence. That's [Bayes](../foundations/probability.md#bayes-theorem).
3. Trade only when |p − q| exceeds costs plus a safety margin.
4. Size with **fractional Kelly**: for a binary contract, f\* = (p − q) / (1 − q) when buying “yes”. Use a quarter to half of that. See [Kelly](../risk/kelly.md).
5. **Track calibration**: of all events you called 70%, did ~70% happen? Without this you don't know if you have skill.
6. Read the **resolution rules**; many losses come from misunderstanding what counts.

## Known patterns

- **Favourite–longshot bias:** long shots tend to be overpriced in betting-style markets.
- **Slow updating** on thin markets after news.
- **Cross-venue gaps** on the same event (pure arbitrage, if resolution rules match exactly).

📘 [Lesson 01 · Bayes](https://hft.md/learn/bayes/) · [Lesson 02 · Expected value](https://hft.md/learn/expectation/) · [Lesson 20 · Kelly](https://hft.md/learn/kelly/)

## MCP servers for this (they work in Codex too)

[Polymarket tools](https://quants.md/brokers/polymarket/) · [Kalshi tools](https://quants.md/brokers/kalshi/) · [prediction-market-mcp](https://quants.md/mcps/prediction-market-mcp/) (odds from several venues) · [DepthFeed MCP](https://quants.md/mcps/depthfeed-mcp/) (order-book depth)

Strategy page: [Prediction-market mispricing](../strategies/market-microstructure/prediction-market-mispricing.md)

[![Ask ChatGPT](https://img.shields.io/badge/Ask_ChatGPT-→-10A37F?style=for-the-badge&logo=openai&logoColor=white)](https://chatgpt.com/?q=Be%20my%20forecasting%20coach%20for%20prediction%20markets.%20Give%20me%20a%20forecasting%20worksheet%3A%20base%20rate%2C%20key%20evidence%20for%20and%20against%2C%20my%20probability%2C%20the%20market%20price%2C%20edge%20after%20a%202%25%20fee%2C%20and%20quarter-Kelly%20size%20for%20a%20%241%2C000%20bankroll.%20Then%20walk%20me%20through%20it%20with%20a%20hypothetical%20event%20of%20your%20choice%20and%20score%20my%20calibration%20over%205%20practice%20questions.)

> [!CAUTION]
> Check that prediction markets are legal where you live. Never trade on information you're not allowed to use.

> [!TIP]
> **Enjoying this?** I post a new free quant / AI trading resource almost every day on 𝕏.  
> [![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) · maths in 3D at **[hft.md](https://hft.md)**

---

<div align="center">

**[🗺️ Learning map](../learning-map/README.md)** · **[🏠 Home](../README.md)** · **[📈 Strategies](../strategies/README.md)** · **[🤖 ChatGPT for trading](../chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>

</div>
