import json
from pathlib import Path

from openai_tradingagents import cli, stages


def test_vibe_home_is_vibes_own_default(tmp_path, monkeypatch):
    monkeypatch.delenv("VIBE_TRADING_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert stages.vibe_home() == tmp_path / ".vibe-trading"
    monkeypatch.setenv("VIBE_TRADING_HOME", "  ")
    assert stages.vibe_home() == tmp_path / ".vibe-trading"


def test_vibe_home_expands_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("VIBE_TRADING_HOME", "~/vh")
    assert stages.vibe_home() == tmp_path / "vh"


def test_login_check_is_read_only_and_needs_all_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    assert not stages.vibe_login_ok()
    f = tmp_path / "auth" / "openai-codex.json"
    f.parent.mkdir()
    f.write_text(json.dumps({"access": "a", "refresh": "r"}))
    assert not stages.vibe_login_ok()
    f.write_text(json.dumps({"access": "a", "refresh": "r", "expires": 1, "account_id": "x"}))
    assert stages.vibe_login_ok()
    assert sorted(p.name for p in tmp_path.rglob("*")) == ["auth", "openai-codex.json"]


def test_vibe_env_never_copies_a_login(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("OTA_BACKEND", "codex")
    env, _ = stages.vibe_env("collector")
    assert env["VIBE_TRADING_HOME"] == str(tmp_path / "home")
    assert not (tmp_path / "home").exists()


def test_vibe_login_command_uses_vibe_home(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    seen = {}

    def fake_call(cmd, env):
        seen.update(cmd=cmd, home=env["VIBE_TRADING_HOME"])
        f = tmp_path / "auth" / "openai-codex.json"
        f.parent.mkdir()
        f.write_text(json.dumps({"access": "a", "refresh": "r", "account_id": "x"}))
        return 0

    monkeypatch.setattr(cli.subprocess, "call", fake_call)
    assert cli.main(["vibe-login"]) == 0
    assert seen["cmd"][1:] == ["provider", "login", "openai-codex"]
    assert seen["home"] == str(tmp_path)


def test_vibe_login_reports_failure_when_no_login_saved(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    monkeypatch.setattr(cli.subprocess, "call", lambda cmd, env: 0)
    assert cli.main(["vibe-login"]) == 1


def test_login_errors_get_a_clear_hint(monkeypatch):
    for text in ("CodexAuthenticationError: OpenAI Codex is not logged in",
                 "The Vibe-Trading Codex OAuth session was invalidated. Run: vibe-trading provider login openai-codex"):
        class P:
            returncode, stdout, stderr = 1, "", text

        monkeypatch.setattr(stages.subprocess, "run", lambda *a, **k: P())
        r = stages._run("Vibe-Trading", ["vibe-trading"], {}, dry_run=False)
        assert r["status"] == "needs login"
        assert "openai-tradingagents vibe-login" in r["stderr"].splitlines()[0]


def test_committee_keeps_needs_login(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    run_dir = tmp_path / "swarm" / "runs" / "r1"
    (run_dir / "tasks").mkdir(parents=True)

    class P:
        returncode, stdout = 0, ""
        stderr = ""

    def fake_run(*a, **k):
        (run_dir / "run.json").write_text(json.dumps({"status": "failed", "user_vars": {"target": "AAPL"}, "tasks": []}))
        (run_dir / "tasks" / "t.json").write_text(json.dumps({"error": "401 OpenAI Codex is not logged in"}))
        return P()

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    r = stages.committee("AAPL")
    assert r["status"] == "needs login"
    assert r["stderr"].startswith(stages.LOGIN_HINT)
