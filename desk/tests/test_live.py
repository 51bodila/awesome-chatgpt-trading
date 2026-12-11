"""Live (real-money) gates, offline: urllib is mocked, nothing leaves the machine."""
import io
import json
import urllib.error
from datetime import datetime, timedelta, timezone

import pytest

from openai_tradingagents import live, paper

ORDER = {"symbol": "AAPL", "side": "buy", "qty": 7.9, "entry": 100.0, "stop": 95.0, "target_1": 105.0, "target_2": 110.0,
         "target": 110.0, "verdict": "GO"}


class Fake:
    """Stands in for urllib.request.urlopen and records every request."""
    def __init__(self, **over):
        self.calls, self.fail_post, self.over = [], over.pop("fail_post", None), over
        self.routes = {"/v2/account": {"status": "ACTIVE", "equity": "30000", "last_equity": "30000", "daytrade_count": 0},
                       "/v2/clock": {"is_open": True, "timestamp": "2026-12-11T11:00:00.123456789-05:00",
                                     "next_close": "2026-12-11T16:00:00-05:00"},
                       "/v2/assets/AAPL": {"symbol": "AAPL", "tradable": True, "status": "active"},
                       "/v2/stocks/AAPL/trades/latest": {"trade": {"p": 99.5}},
                       "/v2/orders": [], **over}

    def __call__(self, req, timeout=None):
        url, method = req.full_url, req.get_method()
        self.calls.append((method, url, req.data, req.get_header("Apca-api-key-id")))
        path = url.split(".markets", 1)[1].split("?")[0]
        if method == "POST":
            n = sum(1 for c in self.calls if c[0] == "POST")
            if self.fail_post == n:
                raise urllib.error.HTTPError(url, 422, "bad", {}, io.BytesIO(b"rejected"))
            return io.BytesIO(json.dumps({"id": f"id{n}", "status": "accepted"}).encode())
        if method == "DELETE":
            return io.BytesIO(b"")
        if path.startswith("/v2/positions/") or path not in self.routes:
            raise urllib.error.HTTPError(url, 404, "not found", {}, None)
        return io.BytesIO(json.dumps(self.routes[path]).encode())

    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(live, "DESK_DIR", tmp_path / "desk")
    for k in ("GD_KILL_SWITCH", "GD_MAX_DAILY_LOSS_PCT", "OTA_LIVE_MAX_NOTIONAL", "OTA_LIVE_MAX_ORDERS_PER_DAY", "OTA_LIVE_MAX_AGE_MIN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OTA_ENABLE_LIVE", "yes")
    monkeypatch.setenv("ALPACA_LIVE_KEY", "AKLIVE")
    monkeypatch.setenv("ALPACA_LIVE_SECRET", "livesecret")
    monkeypatch.setenv("ALPACA_KEY", "PKPAPER")
    monkeypatch.setenv("ALPACA_SECRET", "papersecret")
    fake = Fake()
    monkeypatch.setattr(live.urllib.request, "urlopen", fake)
    out = tmp_path / "reports"
    out.mkdir()
    write(out)
    return out, fake, monkeypatch


def write(out, minutes_ago=5, **over):
    gen = (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%d %H:%M UTC")
    saved = {"order": dict(ORDER), "final": "GO", "generated": gen, "dry_run": False, "capital": 10_000, "max_position_pct": 20, **over}
    (out / "AAPL-latest.order.json").write_text(json.dumps(saved))


YES = lambda prompt: "BUY 7 AAPL"


def test_valid_case_builds_the_right_live_request(desk):
    out, fake, _ = desk
    assert live.live("aapl", out, send=True, confirm=YES) == 0
    posts = fake.posts()
    assert [p[1] for p in posts] == ["https://api.alpaca.markets/v2/orders"] * 2
    assert all(p[3] == "AKLIVE" for p in posts)                                  # live key, never the paper key
    bodies = [json.loads(p[2]) for p in posts]
    want, _ = paper.build_orders(ORDER)
    for b, w in zip(bodies, want):
        assert b["time_in_force"] == "gtc" and len(b["client_order_id"]) == 40
        assert {k: b[k] for k in w if k != "time_in_force"} == {k: w[k] for k in w if k != "time_in_force"}
    assert [b["qty"] for b in bodies] == ["3", "4"] and bodies[0]["client_order_id"] != bodies[1]["client_order_id"]
    assert all("paper-api" not in c[1] for c in fake.calls)
    rows = (out / "live-journal.csv").read_text().splitlines()
    assert [r.split(",")[8] for r in rows[1:]] == ["intent", "sent", "intent", "sent"]
    assert live.live("AAPL", out, send=True, confirm=YES) == 1                   # same research twice: refused
    assert len(fake.posts()) == 2


def test_preview_without_send_never_calls_alpaca(desk):
    out, fake, _ = desk
    assert live.live("AAPL", out, send=False, confirm=YES) == 0
    assert fake.calls == []


def setup_kill(out, mp):
    open("KILL", "w").close()


GATES = {
    "live off": lambda out, mp: mp.setenv("OTA_ENABLE_LIVE", "no"),
    "live unset": lambda out, mp: mp.delenv("OTA_ENABLE_LIVE"),
    "no live keys": lambda out, mp: mp.delenv("ALPACA_LIVE_KEY"),
    "live key is paper key": lambda out, mp: mp.setenv("ALPACA_LIVE_KEY", "PKPAPER"),
    "dry run": lambda out, mp: write(out, dry_run=True),
    "verdict not GO": lambda out, mp: write(out, final="NO-GO"),
    "stale research": lambda out, mp: write(out, minutes_ago=31),
    "stale by epoch": lambda out, mp: write(out, generated_epoch=datetime.now(timezone.utc).timestamp() - 3600),
    "unreadable time": lambda out, mp: write(out, generated="yesterday"),
    "notional cap": lambda out, mp: mp.setenv("OTA_LIVE_MAX_NOTIONAL", "500"),
    "orders per day": lambda out, mp: mp.setenv("OTA_LIVE_MAX_ORDERS_PER_DAY", "1"),
    "kill file": setup_kill,
    "kill file in desk folder": lambda out, mp: (live.DESK_DIR.mkdir(), (live.DESK_DIR / "KILL").touch()),
    "short side": lambda out, mp: write(out, order={**ORDER, "side": "sell", "stop": 105.0, "target_1": 95.0, "target_2": 90.0, "target": 90.0}),
    "plan tampered": lambda out, mp: write(out, max_position_pct=5),
}


@pytest.mark.parametrize("gate", GATES)
def test_every_offline_gate_refuses(desk, gate):
    out, fake, mp = desk
    GATES[gate](out, mp)
    assert live.live("AAPL", out, send=True, confirm=YES) == 1
    assert fake.posts() == []


REMOTE = {
    "daily loss": {"/v2/account": {"status": "ACTIVE", "equity": "29000", "last_equity": "30000"}},   # -3.3% vs 2% stop
    "trading blocked": {"/v2/account": {"status": "ACTIVE", "equity": "30000", "last_equity": "30000", "trading_blocked": True}},
    "pdt": {"/v2/account": {"status": "ACTIVE", "equity": "20000", "last_equity": "20000", "daytrade_count": 3}},
    "market closed": {"/v2/clock": {"is_open": False}},
    "near the close": {"/v2/clock": {"is_open": True, "timestamp": "2026-12-11T15:50:00-05:00", "next_close": "2026-12-11T16:00:00-05:00"}},
    "asset not tradable": {"/v2/assets/AAPL": {"symbol": "AAPL", "tradable": False, "status": "active"}},
    "price below stop": {"/v2/stocks/AAPL/trades/latest": {"trade": {"p": 94.0}}},
    "price ran away": {"/v2/stocks/AAPL/trades/latest": {"trade": {"p": 101.0}}},
    "open same-side order": {"/v2/orders": [{"side": "buy", "qty": "1", "limit_price": "100"}]},
}


@pytest.mark.parametrize("case", REMOTE)
def test_every_account_gate_refuses(desk, case):
    out, _, mp = desk
    fake = Fake(**REMOTE[case])
    mp.setattr(live.urllib.request, "urlopen", fake)
    assert live.live("AAPL", out, send=True, confirm=YES) == 1
    assert fake.posts() == []


def test_daily_loss_reads_rules_limit(desk):
    out, _, mp = desk
    mp.setenv("GD_MAX_DAILY_LOSS_PCT", "5")                                     # rules.py env name, -3.3% now passes
    fake = Fake(**REMOTE["daily loss"])
    mp.setattr(live.urllib.request, "urlopen", fake)
    assert live.live("AAPL", out, send=True, confirm=YES) == 0


@pytest.mark.parametrize("typed", ["buy 7 AAPL", "BUY 8 AAPL", "BUY 7 MSFT", "", "yes"])
def test_confirmation_must_match_exactly(desk, typed):
    out, fake, _ = desk
    assert live.live("AAPL", out, send=True, confirm=lambda p: typed) == 1
    assert fake.posts() == [] and "cancelled" in (out / "live-journal.csv").read_text()


def test_no_tty_and_eof_refuse(desk):
    out, fake, mp = desk
    mp.setattr(live.sys, "stdin", io.StringIO(""))                               # not a TTY
    assert live.live("AAPL", out, send=True) == 1

    def eof(p):
        raise EOFError
    assert live.live("AAPL", out, send=True, confirm=eof) == 1
    assert fake.posts() == []


def test_endpoint_allow_list():
    orders, _ = paper.build_orders(ORDER)
    for bad in ("https://evil.example/v2/orders", "http://api.alpaca.markets/v2/orders",
                "https://api.alpaca.markets.evil.example/v2/orders", "https://api.alpaca.markets:8443/v2/orders"):
        assert "allow-list" in live.live_guard(orders, ORDER, 10_000, 20, bad, 1000)
    assert live.live_guard(orders, ORDER, 10_000, 20, live.LIVE_ORDERS_URL, 1000) is None
    assert "PAPER" in paper.guard(orders, ORDER, 10_000, 20, live.LIVE_ORDERS_URL)   # paper stays paper-only
    with pytest.raises(ValueError):
        live._call("POST", "https://data.alpaca.markets/v2/orders", "k", "s", {})   # data host is GET only


def test_leg_two_failure_cancels_leg_one(desk):
    out, _, mp = desk
    fake = Fake(fail_post=2)
    mp.setattr(live.urllib.request, "urlopen", fake)
    assert live.live("AAPL", out, send=True, confirm=YES) == 1
    assert ("DELETE", "https://api.alpaca.markets/v2/orders/id1") in [c[:2] for c in fake.calls]
    j = (out / "live-journal.csv").read_text()
    assert "rejected" in j and "cancelled_after_failure" in j


def test_open_intent_blocks_until_reconciled(desk):
    out, fake, _ = desk
    live.journal_row(out / "live-journal.csv", symbol="AAPL", client_order_id="abc", status="intent")
    # Alpaca does not know the order: reconciled as not_found, then the trade may proceed
    assert live.live("AAPL", out, send=True, confirm=YES) == 0
    assert "not_found" in (out / "live-journal.csv").read_text()
    assert live.open_intents(out / "live-journal.csv") == []


def test_unreachable_reconcile_refuses(desk):
    out, _, mp = desk
    live.journal_row(out / "live-journal.csv", symbol="AAPL", client_order_id="abc", status="intent")

    def down(req, timeout=None):
        raise OSError("network down")
    mp.setattr(live.urllib.request, "urlopen", down)
    assert live.live("AAPL", out, send=True, confirm=YES) == 1
