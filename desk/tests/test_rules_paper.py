"""Hard rules and paper-order building, offline."""
import json
import os
from openai_tradingagents import desk, rules, paper


def plan(e=100, s=95, t=112.5, d="long"):
    return {"decision": d, "entry": e, "stop": s, "target": t}


def calc(qty=20, rr=2.5, atr=1.0, pos=20.0, gap=0.1):
    return {"quantity": qty, "reward_risk": rr, "stop_in_atr": atr, "position_pct_capital": pos, "entry_vs_last_pct": gap, "position_usd": 2000}


def test_rules():
    assert rules.check(plan(), calc(), 10_000)[0] == "GO"
    assert rules.check(plan(), calc(rr=1.2), 10_000)[0] == "NO-GO"
    assert rules.check(plan(s=105), calc(), 10_000)[0] == "NO-GO"              # stop above entry on a long
    v, why, f = rules.check(plan(), calc(pos=40), 10_000)
    assert v == "GO SMALLER" and abs(f - .5) < 1e-9
    assert rules.check(plan(), calc(atr=.2), 10_000)[0] == "NO-GO"
    assert rules.combine("GO", "NO-GO") == "NO-GO" and rules.combine("GO SMALLER", "GO") == "GO SMALLER"
    open("KILL", "w").close()
    try:
        assert rules.check(plan(), calc(), 10_000)[0] == "NO-GO"
    finally:
        os.remove("KILL")


def test_paper_orders_two_targets():
    o = {"symbol": "AAPL", "side": "buy", "qty": 7.9, "entry": 355.5, "stop": 341.2, "target_1": 369.8, "target_2": 383.1, "target": 383.1}
    orders, err = paper.build_orders(o)
    assert err is None and [x["qty"] for x in orders] == ["3", "4"]
    assert [x["take_profit"]["limit_price"] for x in orders] == ["369.80", "383.10"]
    assert all(x["order_class"] == "bracket" and x["stop_loss"]["stop_price"] == "341.20" for x in orders)
    one, _ = paper.build_orders({**o, "qty": 1.2})
    assert len(one) == 1 and one[0]["take_profit"]["limit_price"] == "383.10"      # 1 share: single bracket to Target 2
    assert paper.build_orders({**o, "qty": .4})[0] is None
    assert "paper-api.alpaca.markets" in paper.PAPER_ORDERS_URL and "api.alpaca.markets" not in paper.PAPER_ORDERS_URL.replace("paper-api.", "")


def test_one_percent_risk_and_twenty_percent_cap():
    assert rules.mandate()["max_risk_pct"] == 1.0 and rules.mandate()["max_position_pct"] == 20.0   # the defaults
    m = {"atr14": 2.0, "last_close": 100.0}
    c = desk.sizing({"decision": "long", "entry": 100, "stop": 95, "target": 112.5}, m, 10_000)
    assert abs(c["risk_usd"] - 100) < 1e-9 and abs(c["quantity"] - 20) < 1e-9          # 1% of $10,000 lost at the stop
    assert rules.check({"decision": "long", "entry": 100, "stop": 95, "target": 112.5}, c, 10_000)[0] == "GO"   # exactly 20%: allowed
    tight = {"decision": "long", "entry": 100, "stop": 99, "target": 102.5}
    c = desk.sizing(tight, m, 10_000)                                                       # 100 shares = 100% of capital
    v, _, f = rules.check(tight, c, 10_000)
    assert v == "GO SMALLER" and abs(c["quantity"] * f * 100 / 10_000 - 0.20) < 1e-9       # cut to the 20% cap
    assert c["quantity"] * f * (100 - 99) <= 100                                            # still never more than 1% at risk


def test_limits_read_ota_first_then_old_gd(monkeypatch):
    monkeypatch.delenv("OTA_MAX_RISK_PCT", raising=False)
    monkeypatch.setenv("GD_MAX_RISK_PCT", "0.5")
    assert rules.mandate()["max_risk_pct"] == 0.5                      # old GD_* name still works
    monkeypatch.setenv("OTA_MAX_RISK_PCT", "0.75")
    assert rules.mandate()["max_risk_pct"] == 0.75                     # OTA_* wins


def test_kill_file_blocks_paper_send(tmp_path, monkeypatch, capsys):
    """KILL blocks new paper orders too, before any key or network use."""
    import json
    o = {"symbol": "AAPL", "side": "buy", "qty": 2, "entry": 300.0, "stop": 290.0, "target_1": 310.0, "target_2": 325.0, "target": 325.0}
    (tmp_path / "AAPL-latest.order.json").write_text(json.dumps(
        {"order": o, "final": "GO", "generated": "2026-12-12 00:31 UTC", "dry_run": False, "capital": 10_000, "max_position_pct": 20}))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "KILL").write_text("stop")
    monkeypatch.setattr(paper, "exposure", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network used")))
    assert paper.paper("AAPL", tmp_path, send=True) == 1
    assert "kill switch" in capsys.readouterr().out
