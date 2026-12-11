# 🙌 Contributing

Thanks for helping make this the best free place to learn trading with ChatGPT and Codex.

## Ways to help

- **Fix a mistake.** Wrong formula, broken link, outdated tool? Open a PR or an issue.
- **Add a strategy page.** Must cite a real, published source (paper, book or well-known practitioner write-up).
- **Add a runnable example** in `code/strategies/` using `qtlib.py` (must run with `--synthetic`).
- **Suggest a resource** (library, dataset, course) with the [issue template](.github/ISSUE_TEMPLATE/suggest-a-resource.md).
- **Improve a prompt.** Better Ask ChatGPT prompts are very welcome.

## Rules for content

1. **Your own words.** Don't paste text from papers, books, blogs or other lists. Summarise and link.
2. **Cite sources** for every strategy: authors, year, title, journal.
3. **Honest framing.** Every strategy page needs a “How it fails” section.
4. **No affiliate or referral links**, no paid promotion, no “guaranteed returns”.
5. **Plain English.** Write for a smart beginner; define jargon or link the [glossary](glossary.md).

## Rules for code

- Signals use past data only; trades execute next bar; costs on every trade.
- Must run offline with `--synthetic`; must use the shared `qtlib.py` helpers.
- Keep dependencies to `code/requirements.txt` unless there's a strong reason.

## Using Codex to contribute

Run `codex` in the repo folder and try: *“Read CONTRIBUTING.md and strategies/equities/pairs-trading.md, then draft a new strategy page for [strategy] following the same structure, citing the original paper.”* Always check facts and citations yourself before opening a PR.

## Credit

Contributors are thanked in release notes and on 𝕏 by [@51bodila](https://x.com/51bodila).

---

<div align="center">

**[🗺️ Learning map](learning-map/README.md)** · **[🏠 Home](README.md)** · **[📈 Strategies](strategies/README.md)** · **[🤖 ChatGPT for trading](chatgpt/README.md)**

[![Follow @51bodila](https://img.shields.io/badge/Follow-@51bodila-000000?style=flat-square&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=51bodila) [![Star](https://img.shields.io/github/stars/51bodila/awesome-chatgpt-trading?style=flat-square&label=Star&logo=github)](https://github.com/51bodila/awesome-chatgpt-trading)

<sub>Made by <a href="https://x.com/51bodila">@51bodila</a> · learn the maths at <a href="https://hft.md">hft.md</a> · educational only, not financial advice</sub>


</div>
