"""No-network tests: every donor stage in dry-run returns the command it would run."""
from openai_tradingagents import stages


def _clear(monkeypatch):
    for k in ("OTA_BACKEND", "OPENAI_API_KEY", "OPENAI_BASE_URL", "OTA_MODEL_COLLECTOR", "OTA_MODEL_ANALYST", "OTA_MODEL_STRATEGIST",
              "OTA_VIBE_ASTRA"):
        monkeypatch.delenv(k, raising=False)


def test_vibe_api_env_and_flags(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-SECRET-MARKER-7f3a")
    env, model = stages.vibe_env("collector")
    assert env["LANGCHAIN_PROVIDER"] == "openai" and env["LANGCHAIN_MODEL_NAME"] == model
    assert env["OPENAI_API_KEY"] == "sk-SECRET-MARKER-7f3a" and "GOOGLE_API_KEY" not in env and "GEMINI_API_KEY" not in env
    r = stages.vibe_trading("AAPL", dry_run=True, plan="test")
    assert r["status"] == "dry-run"
    for flag in ("--no-rich", "-p", "--max-iter"):
        assert flag in r["command"]
    assert "--json" not in r["command"].split()  # --json drops Vibe's answer
    assert "SECRET-MARKER" not in r["command"]


def test_vibe_codex_uses_oauth_provider_and_fallback(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OTA_BACKEND", "codex")
    monkeypatch.setenv("OTA_MODEL_ANALYST", "gpt-6.3-astra")
    env, model = stages.vibe_env("analyst")
    assert env["LANGCHAIN_PROVIDER"] == "openai-codex"
    assert model == stages.CODEX_FALLBACK and env["LANGCHAIN_MODEL_NAME"] == f"openai-codex/{model}"
    assert "OPENAI_API_KEY" not in env
    monkeypatch.setenv("OTA_VIBE_ASTRA", "1")
    env, model = stages.vibe_env("analyst")
    assert model == "gpt-6.3-astra" and env["LANGCHAIN_MODEL_NAME"] == "openai-codex/gpt-6.3-astra"


def test_agent_env_drops_broker_keys(monkeypatch):
    monkeypatch.setenv("ALPACA_KEY", "paper-key-marker")
    monkeypatch.setenv("ALPACA_LIVE_SECRET", "live-secret-marker")
    monkeypatch.setenv("APCA_API_KEY_ID", "apca-marker")
    monkeypatch.setenv("OTA_BACKEND", "codex")
    env = stages.agent_env()
    assert not any(k.startswith(("ALPACA_", "APCA_")) for k in env)
    assert env["OTA_BACKEND"] == "codex"


def test_committee_command(monkeypatch):
    _clear(monkeypatch)
    r = stages.committee("BTCUSDT", dry_run=True)
    assert "--swarm-run investment_committee" in r["command"] and '"market": "crypto"' in r["command"]


def test_aihf_command_uses_openai_model(monkeypatch, tmp_path):
    _clear(monkeypatch)
    monkeypatch.setenv("OTA_MODEL_ANALYST", "gpt-test")
    r = stages.ai_hedge_fund("AAPL", tmp_path, dry_run=True)
    assert "--model gpt-test backtest" in r["command"] and "--universe AAPL" in r["command"]


def test_trading_agents_command(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OTA_MODEL_STRATEGIST", "gpt-test")
    cmd = stages.ta_command("why?", "gpt-test", "high", exe="ta")
    assert cmd == ["ta", "-p", "why?", "--model", "openai/gpt-test", "--reasoning", "high", "--limit", "question.time=20m"]
    monkeypatch.setattr(stages, "ta_exe", lambda: "/x/tradingagents")
    r = stages.trading_agents("AAPL", "pack", dry_run=True)
    assert r["status"] == "dry-run" and "--model openai/gpt-test" in r["command"]
    monkeypatch.setattr(stages, "ta_exe", lambda: None)
    r = stages.trading_agents_raw("q", dry_run=True)
    assert r["status"] == "not installed"  # brain.py falls back to a direct strategist call on this status


def test_doctor_astra_hint():
    from openai_tradingagents.cli import _astra_hint
    assert "npm install -g @openai/codex@latest" in _astra_hint("codex-cli 0.172.0")
    assert _astra_hint("codex-cli 0.177.1") == ""
    assert _astra_hint("codex-cli 0.180.2") == ""
    assert _astra_hint("missing (FileNotFoundError)") == ""
