"""Which OpenAI model does which job, and how hard it thinks.

Override any role with env vars, e.g. OTA_MODEL_JUDGE=gpt-6.3-astra or OTA_EFFORT_ANALYST=medium.
GPT-6.3 Astra is the brain: it writes the thesis and plan (strategist) and gives the final verdict (judge).
The analyst and collector do the grunt work on OTA_MODEL_FAST (default Astra with low effort, until a cheaper
current OpenAI model id is confirmed on an official OpenAI page).
"""
import os

# USD per 1M tokens (input, output). Astra is $8/$40 from launch coverage; check openai.com/api/pricing before
# trusting cost numbers. A model missing here costs 0 in the usage table, which then says "price unknown".
# Context window 1.05M tokens, max output 128K.
PRICES = {
    "gpt-6.3-astra": (8.00, 40.00),
}

FAST = os.environ.get("OTA_MODEL_FAST", "gpt-6.3-astra")

ROLES = {
    # Squeezes raw data, filings and backtest output into short notes
    "collector": FAST,
    # Committee and debate: several investor views on the same asset
    "analyst": FAST,
    # The brain: thesis, edge, test plan, hands out the work
    "strategist": "gpt-6.3-astra",
    # Risk manager with a veto: final GO / GO SMALLER / NO-GO with entry, stop and targets
    "judge": "gpt-6.3-astra",
}

# Reasoning effort per role (OpenAI values: none, minimal, low, medium, high, xhigh)
EFFORTS = {"collector": "low", "analyst": "low", "strategist": "high", "judge": "xhigh"}

# One-line job description per role (for `openai-tradingagents models`)
JOBS = {
    "collector": "Vibe-Trading: data, backtest, walk-forward",
    "analyst": "ai-hedge-fund: investor committee",
    "strategist": "TradingAgents: thesis, deep research with sources",
    "judge": "OpenAI Agents SDK judge: final verdict + target position",
}

# Call-site labels in llm.ask() that belong to a role
ALIASES = {"brain": "strategist", "auditor": "strategist", "committee": "analyst"}


def _role(role):
    """'committee (one call)' -> 'analyst', 'judge (cached)' -> 'judge'."""
    r = (role or "").split()[0].split(":")[0].lower() if role else ""
    return ALIASES.get(r, r)


def model_for(role):
    r = _role(role)
    return os.environ.get(f"OTA_MODEL_{r.upper()}", ROLES.get(r, ROLES["strategist"]))


def effort_for(role):
    r = _role(role)
    return os.environ.get(f"OTA_EFFORT_{r.upper()}", EFFORTS.get(r, "medium"))


def price_for(model):
    """(input, output) USD per 1M tokens, or None when the model is not in PRICES."""
    return PRICES.get(model)
