"""OpenAI client tests: no network, urllib and subprocess are mocked."""
import io
import json
import urllib.error
from pathlib import Path

import pytest

from openai_tradingagents import llm, roles

SCHEMA = {"type": "OBJECT", "properties": {
    "verdict": {"type": "STRING", "enum": ["GO", "NO-GO"]},
    "entry": {"type": "NUMBER", "nullable": True},
    "reasons": {"type": "ARRAY", "items": {"type": "STRING"}}},
    "required": ["verdict", "entry"]}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    for k in ("OPENAI_API_KEY", "OTA_EFFORT_JUDGE", "OTA_MODEL_JUDGE", "OTA_EFFORT_ANALYST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def api_reply(text='{"verdict": "GO", "entry": 1.5, "reasons": []}', tin=1200, tout=300):
    return {"model": "gpt-6.3-astra", "output": [
        {"type": "reasoning", "summary": []},
        {"type": "message", "content": [{"type": "output_text", "text": text[:5]}, {"type": "output_text", "text": text[5:]}]}],
        "usage": {"input_tokens": tin, "output_tokens": tout}}


def test_roles_defaults_and_env(monkeypatch):
    assert roles.model_for("strategist") == roles.model_for("judge") == "gpt-6.3-astra"
    assert [roles.effort_for(r) for r in ("strategist", "judge", "analyst", "collector")] == ["high", "xhigh", "low", "low"]
    assert roles.effort_for("brain") == "high" and roles.effort_for("committee (one call)") == "low"
    monkeypatch.setenv("OTA_MODEL_JUDGE", "gpt-6.2-sol")
    monkeypatch.setenv("OTA_EFFORT_JUDGE", "medium")
    assert roles.model_for("judge") == "gpt-6.2-sol" and roles.effort_for("judge") == "medium"
    assert roles.PRICES["gpt-6.3-astra"] == (8.00, 40.00)
    assert set(roles.JOBS) == set(roles.ROLES)


def test_api_request_body_parsing_and_usage(monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout=None):
        seen["url"], seen["headers"], seen["body"] = req.full_url, dict(req.headers), json.loads(req.data)
        return FakeResp(json.dumps(api_reply()).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    c = llm.OpenAIClient(api_key="sk-test", use_cache=False)
    assert c.backend == "api"
    text = c.ask("judge", "gpt-6.3-astra", "You judge.", "Decide.", schema=SCHEMA)
    assert json.loads(text)["verdict"] == "GO"
    b = seen["body"]
    assert seen["url"].endswith("/responses") and seen["headers"]["Authorization"] == "Bearer sk-test"
    assert b["model"] == "gpt-6.3-astra" and b["instructions"] == "You judge." and b["input"] == "Decide."
    assert b["reasoning"] == {"effort": "xhigh"}
    fmt = b["text"]["format"]
    assert fmt["type"] == "json_schema" and fmt["strict"] is True
    s = fmt["schema"]
    assert s["type"] == "object" and s["additionalProperties"] is False
    assert s["required"] == ["verdict", "entry", "reasons"]
    assert s["properties"]["entry"]["type"] == ["number", "null"]
    assert s["properties"]["reasons"]["type"] == ["array", "null"]
    role, model, tin, tout, usd, secs, note = c.usage.rows[0]
    assert (role, model, tin, tout) == ("judge", "gpt-6.3-astra", 1200, 300)
    assert usd == pytest.approx(1200 / 1e6 * 8 + 300 / 1e6 * 40) and note is None
    # explicit effort wins over the role default
    c.ask("judge", "gpt-6.3-astra", "s", "p", effort="low")
    assert seen["body"]["reasoning"] == {"effort": "low"} and "text" not in seen["body"]


def test_api_retry_401_and_cache(monkeypatch):
    calls = []

    def flaky(req, timeout=None):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "rate", {}, io.BytesIO(b"slow down"))
        return FakeResp(json.dumps(api_reply("hello world")).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", flaky)
    c = llm.OpenAIClient(api_key="sk-test")
    assert c.ask("analyst", "gpt-6.3-astra", "s", "p") == "hello world" and len(calls) == 2
    assert c.ask("analyst", "gpt-6.3-astra", "s", "p") == "hello world" and len(calls) == 2  # cache hit
    assert c.usage.rows[-1][0] == "analyst (cached)"

    def denied(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b"bad key"))

    monkeypatch.setattr(llm.urllib.request, "urlopen", denied)
    with pytest.raises(llm.OpenAIError, match="check OPENAI_API_KEY"):
        llm.OpenAIClient(api_key="sk-bad", use_cache=False).ask("judge", "gpt-6.3-astra", "s", "p")


def test_unknown_model_price(monkeypatch):
    u = llm.Usage()
    u.add("judge", "some-new-model", 1000, 1000, 1.0)
    assert u.rows[0][4] == 0.0 and "price unknown" in u.table()


def test_auto_backend_choice(monkeypatch):
    monkeypatch.setattr(llm, "find_codex", lambda: None)
    with pytest.raises(SystemExit, match="OPENAI_API_KEY"):
        llm.OpenAIClient()
    monkeypatch.setattr(llm, "find_codex", lambda: "/usr/bin/codex")
    assert llm.OpenAIClient().backend == "codex"
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    assert llm.OpenAIClient().backend == "api"
    assert llm.OpenAIClient(backend="codex").backend == "codex"
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(SystemExit, match="OPENAI_API_KEY"):
        llm.OpenAIClient(backend="api")
    assert llm.OpenAIClient(dry_run=True).backend == "dry-run"
    assert llm.Gemini is llm.OpenAIClient


def test_codex_fallback(monkeypatch):
    monkeypatch.setattr(llm, "find_codex", lambda: "/usr/bin/codex")
    runs = []

    class P:
        def __init__(self, rc, err=""):
            self.returncode, self.stdout, self.stderr = rc, "", err

    def fake_run(cmd, input=None, **kw):
        runs.append(cmd)
        model = cmd[cmd.index("-m") + 1]
        if model == "gpt-6.3-astra":
            return P(1, "The 'gpt-6.3-astra' model is not supported when using Codex with a ChatGPT account.")
        if "--output-schema" in cmd:
            schema = json.loads(Path(cmd[cmd.index("--output-schema") + 1]).read_text())
            assert schema["additionalProperties"] is False
        Path(cmd[cmd.index("-o") + 1]).write_text('{"verdict": "NO-GO", "entry": null}', encoding="utf-8")
        return P(0)

    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    c = llm.OpenAIClient(use_cache=False)
    text = c.ask("judge", "gpt-6.3-astra", "SYS", "PROMPT", schema=SCHEMA)
    assert json.loads(text)["verdict"] == "NO-GO" and len(runs) == 2
    first = runs[0]
    assert first[:6] == ["/usr/bin/codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only"]
    # on Windows every prompt goes through stdin ("-"), elsewhere short prompts are the last argument
    assert 'model_reasoning_effort="xhigh"' in first and first[-1] in ("SYS\n\nPROMPT", "-")
    assert runs[1][runs[1].index("-m") + 1] == llm.CODEX_FALLBACK
    role, model, *_rest, note = c.usage.rows[0]
    assert model == llm.CODEX_FALLBACK and "fallback from gpt-6.3-astra" in role and note == "ChatGPT plan"
    assert c.last_model == llm.CODEX_FALLBACK  # labels in brain.py and judge.py read this, never the requested model


def test_codex_other_error_raises(monkeypatch):
    monkeypatch.setattr(llm, "find_codex", lambda: "/usr/bin/codex")

    class P:
        returncode, stdout, stderr = 1, "", "not logged in"

    monkeypatch.setattr(llm.subprocess, "run", lambda cmd, **kw: P())
    with pytest.raises(llm.OpenAIError, match="not logged in"):
        llm.OpenAIClient(use_cache=False).ask("analyst", "gpt-6.2-sol", "s", "p")


def test_dry_run_and_parse_json():
    c = llm.OpenAIClient(dry_run=True)
    assert "dry-run: brain on gpt-6.3-astra (high)" in c.ask("brain", "gpt-6.3-astra", "s", "x" * 400)
    j = llm.parse_json(c.ask("judge", "gpt-6.3-astra", "s", "p", schema=SCHEMA))
    assert j["verdict"] == "NO-GO" and j["dry_run"] is True
    assert c.usage.rows[0][2] == 100
    assert llm.parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.parse_json("nope")["verdict"] == "NO-GO"
