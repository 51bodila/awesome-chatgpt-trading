import os
import time
from pathlib import Path

from openai_tradingagents import cli, stages


def _homes(tmp_path, monkeypatch):
    desk = tmp_path / "desk-home"
    user = tmp_path / "user"
    monkeypatch.setenv("VIBE_TRADING_HOME", str(desk))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: user))
    return desk / "auth" / "openai-codex.json", user / ".vibe-trading" / "auth" / "openai-codex.json"


def test_sync_copies_default_login_into_desk_home(tmp_path, monkeypatch):
    mine, default = _homes(tmp_path, monkeypatch)
    assert stages.sync_vibe_login() == "missing"
    default.parent.mkdir(parents=True)
    default.write_text('{"t": 1}')
    assert stages.sync_vibe_login() == "copied"
    assert mine.read_text() == '{"t": 1}'
    assert stages.sync_vibe_login() == "ok"


def test_sync_keeps_newer_desk_login(tmp_path, monkeypatch):
    mine, default = _homes(tmp_path, monkeypatch)
    for f, body in ((default, "old"), (mine, "new")):
        f.parent.mkdir(parents=True)
        f.write_text(body)
    old = time.time() - 3600
    os.utime(default, (old, old))
    assert stages.sync_vibe_login() == "ok"
    assert mine.read_text() == "new"


def test_vibe_login_command_uses_desk_home(tmp_path, monkeypatch):
    _homes(tmp_path, monkeypatch)
    seen = {}

    def fake_call(cmd, env):
        seen.update(cmd=cmd, home=env["VIBE_TRADING_HOME"])
        return 0

    monkeypatch.setattr(cli.subprocess, "call", fake_call)
    assert cli.main(["vibe-login"]) == 0
    assert seen["cmd"][1:] == ["provider", "login", "openai-codex"]
    assert seen["home"] == str(tmp_path / "desk-home")


def test_not_logged_in_gets_a_clear_hint(monkeypatch):
    class P:
        returncode, stdout, stderr = 1, "", "CodexAuthenticationError: OpenAI Codex is not logged in"

    monkeypatch.setattr(stages.subprocess, "run", lambda *a, **k: P())
    r = stages._run("Vibe-Trading", ["vibe-trading"], {}, dry_run=False)
    assert r["status"] == "needs login"
    assert "openai-tradingagents vibe-login" in r["stderr"].splitlines()[0]
