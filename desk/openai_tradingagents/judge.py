"""The final judge: GPT-6.3 Astra, run through the OpenAI Agents SDK (openai/openai-agents-python, MIT).

It reads the three repos' outputs plus numbers computed in Python and proposes one target position.
Hard Python rules (rules.py) run on that proposal afterwards and can only make it stricter.
The Agents SDK is used only on the "api" backend and only if `openai-agents` is installed. Otherwise (Codex backend,
package missing, or any SDK error) the same prompt goes through openai_tradingagents.llm, as before.
"""
import json
import os
import time

from .llm import parse_json
from .roles import model_for

SCHEMA = {"type": "OBJECT", "properties": {
    "verdict": {"type": "STRING", "enum": ["GO", "NO-GO", "GO SMALLER"]},
    "decision": {"type": "STRING", "enum": ["long", "short", "no trade"]},
    "entry": {"type": "NUMBER", "nullable": True}, "stop": {"type": "NUMBER", "nullable": True}, "target": {"type": "NUMBER", "nullable": True},
    "reasons": {"type": "ARRAY", "items": {"type": "STRING"}}, "conflicts": {"type": "ARRAY", "items": {"type": "STRING"}},
    "fixes": {"type": "ARRAY", "items": {"type": "STRING"}},
    "p_win": {"type": "NUMBER", "nullable": True}, "thesis": {"type": "STRING"}, "edge": {"type": "STRING"},
    "other_side": {"type": "STRING"}, "invalidation": {"type": "STRING"},
    "paid_risks": {"type": "ARRAY", "items": {"type": "STRING"}}, "unpaid_risks": {"type": "ARRAY", "items": {"type": "STRING"}},
    "confidence": {"type": "STRING", "enum": ["low", "medium", "high"]},
    "oos_end": {"type": "STRING", "nullable": True}, "backtest_recent_return": {"type": "NUMBER", "nullable": True},
    "backtest_older_return": {"type": "NUMBER", "nullable": True}, "embargo_bars": {"type": "NUMBER", "nullable": True},
    "max_lookback_bars": {"type": "NUMBER", "nullable": True}, "horizon_bars": {"type": "NUMBER", "nullable": True}},
    "required": ["verdict", "decision", "reasons", "p_win", "thesis", "edge", "other_side", "invalidation", "unpaid_risks"]}

INSTRUCTION = """You are the risk manager and final judge of a trading research desk. Three independent systems studied
the same asset: Vibe-Trading (backtests and validation), ai-hedge-fund (an investor committee) and TradingAgents (deep
research with sources). You also get price metrics computed in Python and the desk's hard rules.
Decide ONE target position or no trade. Rules:
- Use only numbers that appear in the inputs. Never invent prices or results.
- If the systems disagree, say where in `conflicts` and lean to the more cautious reading.
- A backtest that fails its walk-forward or Monte Carlo check is a reason for NO-GO.
- The stop must sit beyond normal noise (compare with ATR14) and reward:risk must be at least the rule minimum.
- Hard rules are binding: you may be stricter, never looser.
Trading laws (checked again in Python after you; a missing field means NO-GO):
- Know why you trade: `thesis` in one or two sentences and `invalidation`, the price or event that proves it wrong.
- Explain the edge in at most five sentences (`edge`). A backtest or a model is not an edge; say why the market is wrong.
- Adverse selection: `other_side` says who is selling to you (or buying from you) and why they are willing to.
  If the answer is "someone who knows more", do not trade.
- `p_win`: your calibrated probability (0-1) that Target 1 is hit before the stop. Most real edges are 0.40-0.60.
  Python subtracts a humility margin and requires positive expected value after fees and slippage.
- Take only the risks you are paid for: list them in `paid_risks`; anything else that could hit the trade (earnings,
  macro event, unlock, gap risk) goes in `unpaid_risks`. Each unpaid risk halves the size.
- Data discipline: a backtest with under 30 trades, no costs, no out-of-sample or walk-forward window, or signals that
  use the same bar they trade, is not evidence. Say so in `reasons`.
- What never happened can still happen: prefer liquid assets and stops that survive a gap.
- Copy from the backtest output, or null if it is not there (never invent): `oos_end` (last out-of-sample date,
  YYYY-MM-DD), `backtest_recent_return` and `backtest_older_return` (return of the recent and the older half, as
  decimals), `embargo_bars`, `max_lookback_bars`, `horizon_bars`.
- Limits are frozen: you may not propose changing risk limits or disabling the kill switch.
Return JSON: verdict, decision, entry, stop, target, p_win, thesis, edge, other_side, invalidation, paid_risks,
unpaid_risks, confidence, oos_end, backtest_recent_return, backtest_older_return, embargo_bars, max_lookback_bars,
horizon_bars, reasons (3-6, each citing a number and its source system), conflicts, fixes."""


def _prompt(sym, metrics_txt, stages, mandate):
    parts = [f"ASSET {sym}", f"PRICE METRICS (Python)\n{metrics_txt}", f"HARD RULES\n{json.dumps(mandate, indent=1)}"]
    for s in stages:
        body = s["output"] or f"(no output: {s['status']}; {s.get('stderr', '')[:300]})"
        parts.append(f"=== {s['stage']} ({s.get('model', '')}) status={s['status']} ===\n{body}")
    return "\n\n".join(parts)


def _effort():
    """Reasoning effort for the judge: OTA_EFFORT_JUDGE, else roles.effort_for("judge") if it exists, else xhigh."""
    from . import roles
    fn = getattr(roles, "effort_for", None)
    return os.environ.get("OTA_EFFORT_JUDGE") or (fn("judge") if fn else "xhigh")


def strict_schema(s):
    """Convert SCHEMA (uppercase types, nullable) to a strict OpenAI JSON schema: lowercase types,
    nullable as a type list, every property required, no extra keys."""
    out = {k: v for k, v in s.items() if k not in ("type", "nullable", "properties", "items", "required")}
    t = s.get("type", "").lower()
    out["type"] = [t, "null"] if s.get("nullable") else t
    if t == "object":
        props = s.get("properties", {})
        out["properties"] = {k: strict_schema(v) for k, v in props.items()}
        out["required"] = list(props)
        out["additionalProperties"] = False
    if t == "array":
        out["items"] = strict_schema(s.get("items", {"type": "STRING"}))
    return out


def _sdk(model, prompt):
    """One run of an Agents SDK agent with a strict JSON output. Returns (verdict dict, input tokens, output tokens)."""
    from agents import Agent, AgentOutputSchemaBase, ModelSettings, RunConfig, Runner
    from openai.types.shared import Reasoning

    class _Out(AgentOutputSchemaBase):  # hand the SDK our dict schema instead of a pydantic model
        def is_plain_text(self):
            return False

        def name(self):
            return "judge_verdict"

        def json_schema(self):
            return strict_schema(SCHEMA)

        def is_strict_json_schema(self):
            return True

        def validate_json(self, json_str):
            return json.loads(json_str)

    agent = Agent(name="astra_judge", instructions=INSTRUCTION, model=model, output_type=_Out(),
                  model_settings=ModelSettings(reasoning=Reasoning(effort=_effort())))
    # tracing uploads the run to the OpenAI dashboard; off unless OTA_AGENTS_TRACING=1
    res = Runner.run_sync(agent, prompt, run_config=RunConfig(tracing_disabled=os.environ.get("OTA_AGENTS_TRACING") != "1"))
    out = res.final_output
    out = parse_json(out) if isinstance(out, str) else dict(out)
    u = getattr(getattr(res, "context_wrapper", None), "usage", None)
    return out, getattr(u, "input_tokens", 0), getattr(u, "output_tokens", 0)


def _direct(llm, model, prompt, backend):
    """The old path: one structured call through llm.ask. The label names the model that really ran."""
    verdict = parse_json(llm.ask("judge", model, INSTRUCTION, prompt, schema=SCHEMA))
    ran = getattr(llm, "last_model", None) or model  # codex may fall back to OTA_CODEX_FALLBACK
    return verdict, f"direct ({backend}: {ran})"


def judge(llm, sym, metrics_txt, stages, mandate, dry_run=False):
    """Returns (verdict dict, engine name)."""
    model = model_for("judge")
    prompt = _prompt(sym, metrics_txt, stages, mandate)
    if dry_run:
        return parse_json(llm.ask("judge", model, INSTRUCTION, prompt, schema=SCHEMA)), "dry-run"
    backend = getattr(llm, "backend", "api")
    if backend != "api":
        return _direct(llm, model, prompt, backend)
    try:
        import agents  # noqa: F401
    except ImportError:
        v, label = _direct(llm, model, prompt, backend)
        return v, label[:-1] + "; openai-agents not installed)"
    t0 = time.time()
    try:
        verdict, tin, tout = _sdk(model, prompt)
    except Exception as e:  # any SDK problem: same prompt, plain HTTPS
        v, label = _direct(llm, model, prompt, backend)
        return v, label[:-1] + f"; Agents SDK failed: {type(e).__name__})"
    llm.usage.add("judge (Agents SDK)", model, tin, tout, time.time() - t0)
    return verdict, f"OpenAI Agents SDK ({model})"
