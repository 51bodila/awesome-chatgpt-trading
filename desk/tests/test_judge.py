"""Offline: the judge uses the OpenAI Agents SDK only on the "api" backend, and falls back to llm.ask otherwise."""
import json
import sys
import types

import pytest

from openai_tradingagents import judge as J
from openai_tradingagents.llm import Usage

VERDICT = {"verdict": "GO SMALLER", "decision": "long", "entry": 100.0, "stop": 95.0, "target": 110.0,
           "reasons": ["r"], "p_win": 0.5, "thesis": "t", "edge": "e", "other_side": "o", "invalidation": "i",
           "unpaid_risks": []}
STAGES = [{"stage": "Vibe-Trading", "status": "ok", "output": "vibe says hi", "model": "m"}]


class FakeLLM:
    def __init__(self, backend=None, last_model=None):
        self.usage, self.calls = Usage(), []
        if backend:
            self.backend = backend
        if last_model:
            self.last_model = last_model

    def ask(self, role, model, system, prompt, json_mode=False, schema=None):
        self.calls.append((role, model, schema))
        return json.dumps(VERDICT)


def _run(llm, dry_run=False):
    return J.judge(llm, "AAPL", "close 100", STAGES, {"max_risk_pct": 1.0}, dry_run)


@pytest.fixture
def sdk_present(monkeypatch):
    """Pretend `openai-agents` is installed (the import only has to succeed)."""
    monkeypatch.setitem(sys.modules, "agents", types.ModuleType("agents"))
    monkeypatch.setenv("OTA_MODEL_JUDGE", "gpt-6.3-astra")


def test_api_backend_uses_agents_sdk(monkeypatch, sdk_present):
    seen = {}
    monkeypatch.setattr(J, "_sdk", lambda model, prompt: (seen.update(model=model, prompt=prompt) or dict(VERDICT), 1200, 300))
    llm = FakeLLM(backend="api")
    v, engine = _run(llm)
    assert v["verdict"] == "GO SMALLER" and engine == "OpenAI Agents SDK (gpt-6.3-astra)"
    assert llm.calls == [] and "vibe says hi" in seen["prompt"] and "HARD RULES" in seen["prompt"]
    assert llm.usage.rows[0][:4] == ("judge (Agents SDK)", "gpt-6.3-astra", 1200, 300)


def test_missing_backend_attribute_means_api(monkeypatch, sdk_present):
    monkeypatch.setattr(J, "_sdk", lambda model, prompt: (dict(VERDICT), 0, 0))
    assert _run(FakeLLM())[1].startswith("OpenAI Agents SDK")


def test_codex_backend_never_touches_the_sdk(monkeypatch, sdk_present):
    monkeypatch.setattr(J, "_sdk", lambda *a: pytest.fail("SDK must not run on codex"))
    llm = FakeLLM(backend="codex", last_model="gpt-6.2-sol")
    v, engine = _run(llm)
    assert engine == "direct (codex: gpt-6.2-sol)" and v["decision"] == "long"
    assert llm.calls == [("judge", "gpt-6.3-astra", J.SCHEMA)]


def test_sdk_error_falls_back_to_llm(monkeypatch, sdk_present):
    def boom(model, prompt):
        raise RuntimeError("network down")
    monkeypatch.setattr(J, "_sdk", boom)
    llm = FakeLLM(backend="api")
    v, engine = _run(llm)
    assert v["verdict"] == "GO SMALLER" and llm.calls[0][0] == "judge" and llm.calls[0][2] is J.SCHEMA
    assert engine == "direct (api: gpt-6.3-astra; Agents SDK failed: RuntimeError)"


def test_package_missing_falls_back(monkeypatch):
    monkeypatch.setitem(sys.modules, "agents", None)  # makes `import agents` raise ImportError
    monkeypatch.setattr(J, "_sdk", lambda *a: pytest.fail("SDK must not run without the package"))
    llm = FakeLLM(backend="api")
    v, engine = _run(llm)
    assert "openai-agents not installed" in engine and engine.startswith("direct (api: ") and len(llm.calls) == 1


def test_dry_run_skips_the_sdk(monkeypatch, sdk_present):
    monkeypatch.setattr(J, "_sdk", lambda *a: pytest.fail("no SDK in a dry run"))
    assert _run(FakeLLM(backend="api"), dry_run=True)[1] == "dry-run"


def test_strict_schema_is_valid_for_openai():
    s = J.strict_schema(J.SCHEMA)
    assert s["type"] == "object" and s["additionalProperties"] is False
    assert set(s["required"]) == set(J.SCHEMA["properties"])          # strict mode: every key required
    assert s["properties"]["entry"]["type"] == ["number", "null"]
    assert s["properties"]["reasons"] == {"type": "array", "items": {"type": "string"}}
    assert s["properties"]["verdict"]["enum"] == ["GO", "NO-GO", "GO SMALLER"]
    assert "max_risk_pct" not in s["properties"]                      # limits stay frozen


def test_sdk_run_with_scripted_model(monkeypatch):
    """Runs only where `openai-agents` is installed: a real Agent + Runner against the SDK's scripted fake model."""
    testing = pytest.importorskip("agents.testing")
    monkeypatch.setenv("OTA_EFFORT_JUDGE", "high")
    fake = testing.ScriptedModel([[testing.assistant_message(json.dumps(VERDICT))]])
    out, tin, tout = J._sdk(fake, "ASSET AAPL")
    assert out["verdict"] == "GO SMALLER" and isinstance(tin, int)
    call = fake.calls[0]
    assert call.output_schema.json_schema()["additionalProperties"] is False
    assert call.model_settings.reasoning.effort == "high"
