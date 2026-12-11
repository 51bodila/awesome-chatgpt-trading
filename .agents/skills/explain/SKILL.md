---
name: explain
description: Explain a strategy from the repo's strategy library simply, with a numeric example, a synthetic-data run and a quiz. Use when the user asks what a strategy is or how it works (for example pairs trading, momentum, carry).
---

Explain the strategy the user named (for example `$explain pairs trading`). If no strategy was named, ask which one.

1. Find its page under `strategies/` (search file names and titles). If several match, list them and ask which.
2. Explain it in plain English as if I'm a smart 15-year-old: the idea, one concrete numeric example, why it might work (who is on the other side), and how it fails.
3. If the page links a script in `code/strategies/`, run it with `--synthetic` and explain the output table line by line. Mention that synthetic data is random, so results mean nothing about real markets.
4. Point me to the hft.md lessons/formulas linked on the page for the maths.
5. Quiz me with 3 questions, one at a time, waiting for each answer.
