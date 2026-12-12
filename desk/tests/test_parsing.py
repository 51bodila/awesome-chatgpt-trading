"""Fixture tests for reading the donors' real outputs (formats taken from their source)."""
import json
import os
import time
from openai_tradingagents import stages


def test_vibe_answer_from_trace_and_metrics(tmp_path, monkeypatch):
    run_dir = tmp_path / "runs" / "r1"
    (run_dir / "artifacts").mkdir(parents=True)
    (run_dir / "artifacts" / "metrics.csv").write_text("strategy,cagr,sharpe\nbuy_and_hold,0.21,1.1\n", encoding="utf-8")
    monkeypatch.setattr(stages, "_vibe_trace_answer", lambda run_id: "ANSWER for " + run_id)
    stdout = json.dumps({"status": "success", "run_id": "r1", "run_dir": str(run_dir), "reason": ""})
    out = stages._vibe_answer(stdout, time.time())
    assert out.startswith("ANSWER for r1") and "buy_and_hold,0.21,1.1" in out


def test_committee_reads_swarm_run_json(tmp_path, monkeypatch):
    home = tmp_path / ".vibe-home"
    run = home / "swarm" / "runs" / "swarm-1"
    (run / "tasks").mkdir(parents=True)
    monkeypatch.setenv("VIBE_TRADING_HOME", str(home))
    monkeypatch.setattr(stages, "_run", lambda name, cmd, env, dry_run, cwd=None: (
        run.joinpath("run.json").write_text(json.dumps({"status": "completed", "user_vars": {"target": "AAPL"}, "final_report": "PM: buy small",
            "tasks": [{"agent_id": "bull_advocate", "summary": "bull case"}, {"agent_id": "bear_advocate", "summary": "bear case"}]}), encoding="utf-8"),
        {"stage": name, "status": "ok", "command": "x", "output": "", "stderr": ""})[1])
    r = stages.committee("AAPL")
    assert "PM: buy small" in r["output"] and "[bull_advocate] bull case" in r["output"] and r["status"] == "ok"


def test_committee_429_is_reported(tmp_path, monkeypatch):
    home = tmp_path / ".vibe-home"
    run = home / "swarm" / "runs" / "swarm-2"
    (run / "tasks").mkdir(parents=True)
    monkeypatch.setenv("VIBE_TRADING_HOME", str(home))

    def fake_run(name, cmd, env, dry_run, cwd=None):
        run.joinpath("run.json").write_text(json.dumps({"status": "failed", "user_vars": {"target": "AAPL"}, "final_report": None, "tasks": []}), encoding="utf-8")
        run.joinpath("tasks", "t.json").write_text(json.dumps({"error": "OpenAIRateLimitError: Error code: 429"}), encoding="utf-8")
        return {"stage": name, "status": "exit 1", "command": "x", "output": "", "stderr": ""}
    monkeypatch.setattr(stages, "_run", fake_run)
    r = stages.committee("AAPL")
    assert r["status"] == "quota (429)" and "429" in r["stderr"]


def test_cli_out_flag_before_a_command(tmp_path, capsys):
    from openai_tradingagents import cli
    assert cli.main(["--out", str(tmp_path), "score"]) == 0
    assert "No GO calls" in capsys.readouterr().out


def test_vibe_plain_output_keeps_answer_and_metrics(tmp_path):
    run_dir = tmp_path / "runs" / "r2"
    (run_dir / "artifacts").mkdir(parents=True)
    (run_dir / "artifacts" / "metrics.csv").write_text("total_return,sharpe\n0.12,1.1\n", encoding="utf-8")
    stdout = "\n".join([
        "Prompt: Data pack for AAPL...", "", "  - backtest  ok 2.0s", "streamed draft text",
        "Status: SUCCESS", "Elapsed: 1m 02s", "Run ID: r2", f"Run dir: {run_dir}",
        "Metrics: return=0.12, sharpe=1.1, max_dd=-0.08, trades=14", "",
        "AAPL data pack", "CAGR 12%, Sharpe 1.1 (source: yfinance, as of 2026-12-11)",
    ])
    ans = stages._vibe_answer(stdout, since=0)
    assert ans.startswith("Status: SUCCESS\nMetrics: return=0.12, sharpe=1.1")
    assert "CAGR 12%, Sharpe 1.1" in ans and "streamed draft text" not in ans
    assert "total_return,sharpe" in ans


def test_committee_ignores_parallel_run_for_other_symbol(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    mine = tmp_path / "swarm" / "runs" / "a"
    other = tmp_path / "swarm" / "runs" / "b"

    class P:
        returncode, stdout, stderr = 0, "", ""

    def fake_run(*a, **k):
        for d, sym, rep in ((mine, "AAPL", "AAPL committee"), (other, "NVDA", "NVDA committee")):
            d.mkdir(parents=True, exist_ok=True)
            d.joinpath("run.json").write_text(json.dumps({"status": "completed", "user_vars": {"target": sym},
                                                          "final_report": rep, "tasks": []}), encoding="utf-8")
        later = time.time() + 5
        os.utime(other / "run.json", (later, later))
        return P()

    monkeypatch.setattr(stages.subprocess, "run", fake_run)
    r = stages.committee("AAPL")
    assert r["output"] == "AAPL committee"


def test_successful_vibe_answer_with_429_in_numbers_stays_ok(monkeypatch):
    class P:
        returncode, stderr = 0, ""
        stdout = "Status: SUCCESS\nElapsed: 40s\n\nSharpe 0.429, volatility 24.29%"

    monkeypatch.setattr(stages.subprocess, "run", lambda *a, **k: P())
    assert stages._run("Vibe-Trading", ["vibe-trading"], {}, dry_run=False)["status"] == "ok"


def test_failed_run_with_rate_limit_is_quota(monkeypatch):
    class P:
        returncode, stdout, stderr = 1, "", "openai.RateLimitError: Error code: 429"

    monkeypatch.setattr(stages.subprocess, "run", lambda *a, **k: P())
    assert stages._run("Vibe-Trading", ["vibe-trading"], {}, dry_run=False)["status"] == "quota (429)"


def test_summary_block_after_streamed_text_without_newline(tmp_path):
    stdout = ("streamed answer draftStatus: SUCCESS\nElapsed: 12s\nRun ID: r9\nRun dir: " + str(tmp_path) +
              "\nMetrics: return=0.05\n\nFinal answer here\n\nDashboard: http://localhost:8899/runs/r9\n")
    ans, run_dir = stages._vibe_plain_answer(stdout)
    assert run_dir == str(tmp_path)
    assert ans == "Status: SUCCESS\nMetrics: return=0.05\n\nFinal answer here"


def test_price_csv_goes_to_vibe_uploads(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    bars = [("2026-12-10", 1.0, 2.0, 0.5, 1.5, 100.0), ("2026-12-11", 1.5, 2.5, 1.0, 2.0, 200.0)]
    note = stages.price_csv("AAPL", bars, "Yahoo Finance", dry_run=True)
    assert "2 daily OHLCV bars for AAPL, 2026-12-10 to 2026-12-11" in note and not (tmp_path / "uploads").exists()
    note = stages.price_csv("AAPL", bars, "Yahoo Finance")
    files = list((tmp_path / "uploads").glob("desk-AAPL-*.csv"))
    assert len(files) == 1 and str(files[0]) in note
    assert files[0].read_text().splitlines() == ["date,open,high,low,close,volume", "2026-12-10,1.0,2.0,0.5,1.5,100.0",
                                                 "2026-12-11,1.5,2.5,1.0,2.0,200.0"]


def test_vibe_prompt_carries_the_csv_note(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    r = stages.vibe_trading("AAPL", dry_run=True, bars=[("2026-12-11", 1, 1, 1, 1, 1)], source="Yahoo Finance")
    assert "PRICE DATA (use this first)" in r["command"] and "history_data" in r["command"]


def test_usage_counts_only_the_stage_own_run(tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_TRADING_HOME", str(tmp_path))
    for name, n in (("mine", 10), ("other", 99)):
        d = tmp_path / "runs" / name
        d.mkdir(parents=True)
        d.joinpath("llm_usage.json").write_text(json.dumps({"totals": {"input_tokens": n, "calls": 1}}))
    assert stages.vibe_usage(0, run_dir=tmp_path / "runs" / "mine")["input_tokens"] == 10
    assert stages.vibe_usage(0)["input_tokens"] == 109


def test_vibe_run_folder_links_become_absolute(tmp_path):
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts" / "desk_metrics.csv").write_text("x\n")
    stdout = ("Status: SUCCESS\nElapsed: 1s\nRun dir: " + str(tmp_path) +
              "\n\nSee [window metrics](desk_metrics.csv) and [site](https://example.com) and [gone](missing.csv)")
    ans, _ = stages._vibe_plain_answer(stdout)
    assert "](" + (tmp_path / "artifacts" / "desk_metrics.csv").resolve().as_uri() + ")" in ans
    assert "[site](https://example.com)" in ans and "[gone](missing.csv)" in ans
