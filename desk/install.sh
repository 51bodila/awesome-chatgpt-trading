#!/usr/bin/env sh
# openai-tradingagents installer for macOS / Linux. Like pipx: each tool in its own environment (their pins clash).
#   .venv          openai-tradingagents + openai-agents
#   .tools/vibe    vibe-trading-ai (current release)
#   .tools/aihf    aihf 2.7.2 (optional: --with-hedge-fund)
#   .tools/ta      @tauric/tradingagents 1.0.2 (npm, needs Node.js)
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
step() { printf '\n%s\n' "$1"; }

step "[1/6] Python"
"$PY" -c 'import sys; assert (3,11) <= sys.version_info[:2] < (3,14), "need Python 3.11-3.13"'

step "[2/6] .venv: openai-tradingagents + openai-agents"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .

step "[3/6] .tools/vibe: Vibe-Trading (current release)"
[ -x .tools/vibe/bin/python ] || "$PY" -m venv .tools/vibe
.tools/vibe/bin/python -m pip install --upgrade pip
.tools/vibe/bin/python -m pip install -U vibe-trading-ai

step "[4/6] .tools/aihf: ai-hedge-fund 2.7.2 (optional)"
if [ "$1" = "--with-hedge-fund" ]; then
  ( [ -x .tools/aihf/bin/python ] || "$PY" -m venv .tools/aihf
    .tools/aihf/bin/python -m pip install aihf==2.7.2
    .tools/aihf/bin/python tools/patch_aihf_models.py ) || echo "  ai-hedge-fund install failed; continuing without it"
else
  echo "  skipped (needs a paid data key). Add it later: sh install.sh --with-hedge-fund"
fi

step "[5/6] .tools/ta: TradingAgents 1.0.2 (npm)"
if command -v npm >/dev/null 2>&1; then
  npm install --prefix .tools/ta @tauric/tradingagents@1.0.2 || echo "  TradingAgents install failed; the strategist will work without it"
else
  echo "  Node.js not found. Get Node.js 20 or newer from nodejs.org, then run this installer again."
fi

step "[6/6] Settings file"
if [ -f .env ]; then echo "  .env already exists (your keys stay)"; else cp .env.example .env; echo "  created .env"; fi

step "Done. Next steps:"
echo "  1. Pick one way to reach the models:"
echo "     a) put OPENAI_API_KEY in .env (needed for GPT-6.3 Astra), or"
echo "     b) run  codex login  to use a ChatGPT plan through the Codex CLI."
echo "     Optional, without an API key: .tools/vibe/bin/vibe-trading provider login openai-codex"
echo "  2. Check:  .venv/bin/openai-tradingagents doctor"
echo "  3. Try:    .venv/bin/openai-tradingagents AAPL --dry-run"
