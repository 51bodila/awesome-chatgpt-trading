"""live: send the latest verdict to a REAL-MONEY Alpaca account. OFF by default, every gate below must pass.

Same orders as paper.py (paper.build_orders) and the same plan-matching guard, plus live-only gates:
  1. --live and --send (without --send it only prints)      2. OTA_ENABLE_LIVE=yes
  3. ALPACA_LIVE_KEY / ALPACA_LIVE_SECRET, never the paper keys   4. endpoint allow-list
  5. OTA_LIVE_MAX_NOTIONAL per trade (default 1000 USD)     6. OTA_LIVE_MAX_ORDERS_PER_DAY (default 3)
  7. daily loss stop from Alpaca equity vs last_equity (rules.py limit)   8. KILL file blocks new orders
  9. verdict GO or GO SMALLER, not a dry run, younger than OTA_LIVE_MAX_AGE_MIN (default 30)
 10. typed confirmation "<SIDE> <QTY> <SYMBOL>" at a terminal (no TTY: refused)
 11. market open with more than 15 min to the close, last trade between stop and entry +0.5%, asset tradable,
     no pattern-day-trader lockout, no opening shorts (buy side only)
Each leg has a deterministic client_order_id. The append-only reports/live-journal.csv gets an intent row before
every POST and a result row after; an intent without a result blocks new orders until reconciled with Alpaca.
Live brackets use time_in_force gtc so the stop does not expire overnight.
Never tested with real money by the authors. Not financial advice.
"""
import csv
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import rules
from .paper import build_orders, exposure, match_plan

LIVE_BASE = "https://api.alpaca.markets"
LIVE_ORDERS_URL = LIVE_BASE + "/v2/orders"
DATA_BASE = "https://data.alpaca.markets"  # read-only market data, GET only
ALLOWED_HOSTS = {"api.alpaca.markets", "paper-api.alpaca.markets"}  # the only hosts orders ever go to
GET_HOSTS = ALLOWED_HOSTS | {"data.alpaca.markets"}
DESK_DIR = Path(__file__).resolve().parent.parent
JOURNAL_FIELDS = ["time_utc", "symbol", "side", "qty", "entry", "stop", "take_profit", "notional", "status",
                  "alpaca_id", "client_order_id", "research_generated", "verdict", "note"]
RESULTS = {"sent", "rejected", "unknown_resolved", "not_found", "blocked", "cancelled_after_failure"}


def limits():
    f = lambda k, d: float(os.environ.get(k) or d)
    return {"max_notional": f("OTA_LIVE_MAX_NOTIONAL", 1000), "max_orders_day": int(f("OTA_LIVE_MAX_ORDERS_PER_DAY", 3)),
            "max_age_min": f("OTA_LIVE_MAX_AGE_MIN", 30), "max_daily_loss_pct": rules.mandate()["max_daily_loss_pct"],
            "kill_file": rules.mandate()["kill_switch_file"]}


def endpoint_ok(url):
    """Allow-list: https, an Alpaca host from ALLOWED_HOSTS, and for live orders exactly LIVE_ORDERS_URL."""
    u = urllib.parse.urlsplit(url)
    return u.scheme == "https" and u.hostname in ALLOWED_HOSTS and u.port is None and url == LIVE_ORDERS_URL


def live_guard(orders, plan, capital, max_position_pct, url, max_notional, existing_notional=0.0, open_same_side=False,
               earlier_today=0.0):
    """None if the orders may go to the live endpoint, else the reason. Plan matching is shared with paper.guard."""
    if not endpoint_ok(url):
        return f"refused: endpoint {url} is not on the allow-list ({LIVE_ORDERS_URL})"
    why = match_plan(orders, plan, capital, max_position_pct, existing_notional, open_same_side)
    if why:
        return why
    if plan["side"] != "buy":
        return "refused: live does not open short positions (buy side only)"
    notional = sum(int(o["qty"]) * float(o["limit_price"]) for o in orders) + earlier_today  # both legs + today's sends
    if notional > max_notional + 1e-6:
        return f"refused: notional ${notional:,.2f} (this trade + ${earlier_today:,.2f} sent today) > OTA_LIVE_MAX_NOTIONAL ${max_notional:,.2f}"
    return None


def age_minutes(generated, now=None, epoch=None):
    """Minutes since the research was generated: from an epoch timestamp if the order json has one, else from
    'generated' ('%Y-%m-%d %H:%M UTC', written by desk.run). None if unreadable."""
    now = now or datetime.now(timezone.utc)
    if epoch is not None:
        try:
            return (now.timestamp() - float(epoch)) / 60
        except (TypeError, ValueError):
            return None
    try:
        t = datetime.strptime(str(generated), "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return (now - t).total_seconds() / 60


def _rows(journal):
    if not journal.exists():
        return []
    with journal.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sent_today(journal):
    """(live orders sent today UTC, their notional), counted from the journal."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = [r for r in _rows(journal) if r.get("status") == "sent" and (r.get("time_utc") or "").startswith(today)]
    return len(rows), sum(float(r.get("notional") or 0) for r in rows)


def open_intents(journal):
    """client_order_ids with an intent row and no result row yet (a crash or timeout between POST and answer)."""
    done = {r["client_order_id"] for r in _rows(journal) if r.get("status") in RESULTS}
    return [r for r in _rows(journal) if r.get("status") == "intent" and r.get("client_order_id") not in done]


def client_order_id(symbol, generated, leg):
    return hashlib.sha256(f"{symbol}|{generated}|{leg}".encode()).hexdigest()[:40]


def kill_files(name):
    """The KILL file counts in the desk folder and in the current folder."""
    return [p for p in {DESK_DIR / name, Path.cwd() / name} if p.exists()]


def journal_row(journal, **row):
    """Append-only: open in 'a' mode, header only when the file is new. Never rewritten."""
    new = not journal.exists()
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=JOURNAL_FIELDS)
        if new:
            w.writeheader()
        w.writerow({"time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), **row})


def _call(method, url, key, sec, body=None):
    """GET from the allow-listed hosts; POST and DELETE only to api.alpaca.markets."""
    u = urllib.parse.urlsplit(url)
    hosts = GET_HOSTS if method == "GET" else {"api.alpaca.markets"}
    if u.scheme != "https" or u.hostname not in hosts or u.port is not None:
        raise ValueError(f"endpoint {url} is not on the allow-list")
    h = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec}
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def account(key, sec):
    return _call("GET", LIVE_BASE + "/v2/account", key, sec)


def clock_reason(clock):
    if not clock.get("is_open"):
        return "refused: the market is closed (Alpaca clock)"
    try:
        iso = lambda t: datetime.fromisoformat(re.sub(r"\.\d+", "", str(t)).replace("Z", "+00:00"))  # Alpaca sends ns
        now, close = iso(clock["timestamp"]), iso(clock["next_close"])
    except (KeyError, ValueError):
        return "refused: Alpaca clock has no readable timestamp / next_close"
    left = (close - now).total_seconds() / 60
    return None if left > 15 else f"refused: {left:.0f} min to the close, live needs more than 15"


def quote_reason(o, last):
    """Last trade must sit between the stop and the entry (+0.5% slack). Sell side mirrors it."""
    e, st = float(o["entry"]), float(o["stop"])
    ok = (st < last < e * 1.005) if o["side"] == "buy" else (e * 0.995 < last < st)
    return None if ok else f"refused: last trade {last:.2f} is outside the plan (stop {st:.2f}, entry {e:.2f})"


def asset_reason(asset):
    if not (asset.get("tradable") and asset.get("status") == "active"):
        return f"refused: asset {asset.get('symbol')} is not tradable/active on Alpaca"
    return None


def daily_loss_reason(acct, max_loss_pct):
    """Daily loss stop: today's equity vs yesterday's close (last_equity). Also refuses a blocked or inactive account."""
    if acct.get("status") != "ACTIVE" or acct.get("trading_blocked") or acct.get("account_blocked"):
        return f"refused: Alpaca account status {acct.get('status')}, trading blocked {acct.get('trading_blocked')}"
    eq, last = float(acct.get("equity") or 0), float(acct.get("last_equity") or 0)
    if last <= 0:
        return "refused: Alpaca last_equity is missing, so the daily loss stop cannot be checked"
    if last < 25_000 and int(acct.get("daytrade_count") or 0) >= 3:
        return "refused: pattern day trader limit (under $25,000 equity and 3 day trades in 5 days)"
    pnl = (eq - last) / last * 100
    if pnl <= -max_loss_pct:
        return f"refused: account is {pnl:.2f}% today, the daily loss stop is {max_loss_pct}%"
    return None


def remote_checks(o, orders, lim, capital, max_pos, earlier, key, sec):
    """Read-only checks against the live account. Returns the refusal reason or None."""
    sym = o["symbol"]
    why = daily_loss_reason(account(key, sec), lim["max_daily_loss_pct"])
    why = why or clock_reason(_call("GET", LIVE_BASE + "/v2/clock", key, sec))
    why = why or asset_reason(_call("GET", f"{LIVE_BASE}/v2/assets/{sym}", key, sec))
    if why:
        return why
    trade = _call("GET", f"{DATA_BASE}/v2/stocks/{sym}/trades/latest", key, sec).get("trade") or {}
    if trade.get("p") is None:
        return f"refused: no latest trade for {sym} from Alpaca market data"
    why = quote_reason(o, float(trade["p"]))
    if why:
        return why
    existing, same_side = exposure(sym, o["side"], key, sec, LIVE_BASE)
    return live_guard(orders, o, capital, max_pos, LIVE_ORDERS_URL, lim["max_notional"], existing, same_side, earlier)


def reconcile(journal, key, sec):
    """Close every open intent by asking Alpaca for its client_order_id. Returns a reason if one cannot be resolved."""
    for r in open_intents(journal):
        cid = r["client_order_id"]
        try:
            got = _call("GET", f"{LIVE_BASE}/v2/orders:by_client_order_id?client_order_id={cid}", key, sec)
            status, aid = ("sent", got.get("id")) if got.get("id") else ("not_found", "")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                return f"refused: open intent {cid} could not be reconciled with Alpaca ({e.code}); check the dashboard"
            status, aid = "not_found", ""
        except Exception as e:
            return f"refused: open intent {cid} could not be reconciled with Alpaca ({str(e)[:100]}); check the dashboard"
        journal_row(journal, **{k: r.get(k) for k in JOURNAL_FIELDS if k not in ("time_utc", "status", "alpaca_id", "note")},
                    status=status, alpaca_id=aid, note="reconciled")
        print(f"Reconciled earlier intent {cid}: {status}")
    return None


def live(symbol, out_dir, send=False, confirm=input):
    s = symbol.upper()
    out_dir = Path(out_dir)
    f = out_dir / f"{s}-latest.order.json"
    if not f.exists():
        print(f"No research for {s} yet. Run: openai-tradingagents {s}")
        return 1
    try:
        lim = limits()
    except ValueError as e:
        print(f"refused: a live limit in .env is not a number ({e})")
        return 1
    saved = json.loads(f.read_text())
    o = saved.get("order")
    if saved.get("dry_run"):
        print(f"refused: latest {s} research was a --dry-run (verdict {saved.get('final')}); run real research first.")
        return 1
    if not o:
        print(f"Latest {s} verdict ({saved.get('generated')}): {saved.get('final')}. No order.")
        return 0
    if saved.get("final") not in ("GO", "GO SMALLER") or o.get("verdict", saved.get("final")) not in ("GO", "GO SMALLER"):
        print(f"refused: verdict {saved.get('final')} is not GO or GO SMALLER")
        return 1
    age = age_minutes(saved.get("generated"), epoch=saved.get("generated_epoch"))
    if age is None or age < -2 or age > lim["max_age_min"]:
        shown = "unreadable" if age is None else f"{age:.0f} min old"
        print(f"refused: research from {saved.get('generated')} is {shown}; live needs research younger than "
              f"{lim['max_age_min']:.0f} min (OTA_LIVE_MAX_AGE_MIN). Run: openai-tradingagents {s}")
        return 1
    if s.endswith(("USDT", "-USD", "USDC")):
        print("refused: crypto is not supported here (Alpaca bracket orders are stocks-only).")
        return 1
    orders, err = build_orders(o)
    if err:
        print(err)
        return 0
    gen = saved.get("generated")
    for leg, x in enumerate(orders, 1):
        x["time_in_force"] = "gtc"  # the stop leg must not expire at today's close
        x["client_order_id"] = client_order_id(s, gen, leg)
    side, qty = o["side"], sum(int(x["qty"]) for x in orders)
    print(f"Alpaca LIVE (REAL MONEY) orders from research {gen} (verdict {saved.get('final')}):")
    print(json.dumps(orders, indent=1))
    capital, max_pos = float(saved.get("capital") or 10_000), float(saved.get("max_position_pct") or 20)
    journal = out_dir / "live-journal.csv"
    if kill_files(lim["kill_file"]):
        print(f"refused: kill switch file '{lim['kill_file']}' exists: new live orders blocked")
        return 1
    done, earlier = sent_today(journal)
    why = live_guard(orders, o, capital, max_pos, LIVE_ORDERS_URL, lim["max_notional"], earlier_today=earlier)
    if why:
        print(why)
        return 1
    if done + len(orders) > lim["max_orders_day"]:
        print(f"refused: {done} live orders sent today + {len(orders)} new > OTA_LIVE_MAX_ORDERS_PER_DAY {lim['max_orders_day']}")
        return 1
    ids = {x["client_order_id"] for x in orders}
    if any(r.get("client_order_id") in ids and r.get("status") in ("sent", "intent") for r in _rows(journal)):
        print("refused: this research was already sent (same client_order_id in the live journal)")
        return 1
    if not send:
        print("Not sent (preview). REAL MONEY needs --live --send, OTA_ENABLE_LIVE=yes, live keys and a typed confirmation.")
        return 0
    if os.environ.get("OTA_ENABLE_LIVE", "").strip().lower() != "yes":
        print("refused: live trading is off. Set OTA_ENABLE_LIVE=yes in .env only if you mean real money (see LIVE.md).")
        return 1
    key, sec = os.environ.get("ALPACA_LIVE_KEY"), os.environ.get("ALPACA_LIVE_SECRET")
    if not (key and sec):
        print("refused: ALPACA_LIVE_KEY / ALPACA_LIVE_SECRET missing in .env (live keys from the Alpaca live dashboard).")
        return 1
    if key == os.environ.get("ALPACA_KEY") or sec == os.environ.get("ALPACA_SECRET"):
        print("refused: the live key equals the paper key. Use separate live keys for ALPACA_LIVE_KEY / ALPACA_LIVE_SECRET.")
        return 1
    why = reconcile(journal, key, sec)
    if why:
        print(why)
        return 1
    try:
        why = remote_checks(o, orders, lim, capital, max_pos, earlier, key, sec)
    except Exception as e:
        why = f"refused: could not read the live Alpaca account, clock, asset, quote or positions ({str(e)[:120]})"
    if why:
        print(why)
        return 1
    if confirm is input and not sys.stdin.isatty():
        print("refused: no terminal for the typed confirmation (stdin is not a TTY).")
        return 1
    want = f"{side.upper()} {qty} {s}"
    try:
        typed = confirm(f"REAL MONEY. Type exactly '{want}' to send, anything else cancels: ")
    except (EOFError, KeyboardInterrupt):
        typed = None
    base = {"symbol": s, "side": side, "entry": f"{o['entry']:.2f}", "stop": f"{o['stop']:.2f}",
            "research_generated": gen, "verdict": saved.get("final")}
    if (typed or "").strip() != want:
        print("Cancelled: confirmation did not match. Nothing sent.")
        journal_row(journal, **base, qty=qty, status="cancelled", note="confirmation did not match")
        return 1
    sent = []
    for i, order in enumerate(orders, 1):
        row = {**base, "qty": order["qty"], "take_profit": order["take_profit"]["limit_price"],
               "notional": f"{int(order['qty']) * float(order['limit_price']):.2f}", "client_order_id": order["client_order_id"]}
        if kill_files(lim["kill_file"]):
            print(f"refused: kill switch file appeared, order {i}/{len(orders)} not sent")
            journal_row(journal, **row, status="blocked", note="kill switch")
            return _undo(sent, journal, key, sec)
        journal_row(journal, **row, status="intent")
        try:
            resp = _call("POST", LIVE_ORDERS_URL, key, sec, order)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="ignore")[:300]
            print(f"Alpaca LIVE rejected order {i}/{len(orders)} ({e.code}): {msg}")
            journal_row(journal, **row, status="rejected", note=f"{e.code} {msg}"[:300])
            return _undo(sent, journal, key, sec)
        except Exception as e:
            # no result row on purpose: the open intent blocks new orders until reconcile() asks Alpaca
            print(f"Order {i}/{len(orders)}: no answer from Alpaca ({str(e)[:120]}). Check the Alpaca dashboard; "
                  "the next run reconciles it by client_order_id.")
            return 1
        print(f"Sent LIVE order {i}/{len(orders)} (take profit {order['take_profit']['limit_price']}): id {resp.get('id')}, status {resp.get('status')}")
        journal_row(journal, **row, status="sent", alpaca_id=resp.get("id"))
        sent.append((row, resp.get("id")))
    return 0


def _undo(sent, journal, key, sec):
    """A later leg failed: cancel the legs already sent so no half trade stays open, and journal it."""
    for row, aid in sent:
        try:
            _call("DELETE", f"{LIVE_ORDERS_URL}/{aid}", key, sec)
            journal_row(journal, **{**row, "notional": "0"}, status="cancelled_after_failure", alpaca_id=aid)
            print(f"Cancelled earlier order {aid}.")
        except Exception as e:
            print(f"Could NOT cancel earlier order {aid} ({str(e)[:120]}). Cancel it in the Alpaca dashboard now.")
            journal_row(journal, **row, status="cancel_failed", alpaca_id=aid, note=str(e)[:200])
    return 1
