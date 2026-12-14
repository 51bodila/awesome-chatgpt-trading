"""The proven repos, each driven by one OpenAI model. openai-tradingagents only calls their CLIs; it copies none of their code.

  collector  -> HKUDS/Vibe-Trading (MIT)                 data pack: prices, fundamentals, news, backtest, walk-forward
  analyst    -> Vibe-Trading investment_committee preset   bull vs bear debate, risk officer, portfolio manager
  strategist -> TauricResearch/TradingAgents (Apache-2.0) research on the data pack (npm @tauric/tradingagents)
  optional   -> virattt/ai-hedge-fund (MIT)               investor committee, only if FINANCIAL_DATASETS_API_KEY is set

Flags checked against vibe-trading-ai 0.1.20 --help and tradingagents 1.0.2 --help (2026-12-11).
"""
import json
import os
import re
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

from .roles import model_for

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = int(os.environ.get("OTA_STAGE_TIMEOUT") or os.environ.get("GD_STAGE_TIMEOUT") or "900")
KEEP = 14_000  # characters of each tool's output kept for the judge and the report


def _key():
    return os.environ.get("OPENAI_API_KEY", "")


def _backend():
    """api (OPENAI_API_KEY) or codex (ChatGPT login). Same rule as llm.py: OTA_BACKEND, else api if a key is set."""
    b = os.environ.get("OTA_BACKEND", "auto").lower()
    return b if b in ("api", "codex") else ("api" if _key() else "codex")


def _effort(role):
    try:
        from .roles import effort_for
        return effort_for(role)
    except ImportError:
        return "medium"


# Vibe-Trading reads its provider from env (vibe-trading provider list). Codex mode is ChatGPT OAuth: run
# `openai-tradingagents vibe-login` once (Vibe-Trading's own login, not the Codex CLI one). Vibe-Trading's ChatGPT
# provider stays on OTA_CODEX_FALLBACK (default gpt-6.2-sol) for Astra roles; set OTA_VIBE_ASTRA=1 to try
# gpt-6.3-astra there too (the Codex CLI runs Astra on a ChatGPT login from version 0.177.1).
CODEX_FALLBACK = os.environ.get("OTA_CODEX_FALLBACK", "gpt-6.2-sol")


def vibe_env(role):
    """Env for one Vibe-Trading call: provider, model and reasoning effort for this role. Returns (env, model)."""
    env = {"VIBE_TRADING_HOME": str(vibe_home()), "LANGCHAIN_REASONING_EFFORT": _effort(role)}
    if _backend() == "codex":
        astra_ok = os.environ.get("OTA_VIBE_ASTRA", "").strip().lower() in ("1", "yes", "true")
        model = CODEX_FALLBACK if model_for(role).startswith("gpt-6.3-astra") and not astra_ok else model_for(role)
        env.update({"LANGCHAIN_PROVIDER": "openai-codex", "LANGCHAIN_MODEL_NAME": f"openai-codex/{model}",
                    "OPENAI_CODEX_BASE_URL": os.environ.get("OPENAI_CODEX_BASE_URL", "https://chatgpt.com/backend-api/codex/responses")})
        return env, model
    model = model_for(role)
    env.update({"LANGCHAIN_PROVIDER": "openai", "LANGCHAIN_MODEL_NAME": model, "OPENAI_API_KEY": _key(),
                "OPENAI_BASE_URL": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")})
    return env, model


# Broker keys never reach the research agents: only paper.py and live.py place orders, and they read the keys themselves.
BROKER_KEY_PREFIXES = ("ALPACA_", "APCA_")


def agent_env():
    """os.environ without broker keys, for the TradingAgents and Vibe-Trading subprocesses."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(BROKER_KEY_PREFIXES)}


def _run(name, cmd, env_extra, dry_run, cwd=None):
    shown = " ".join(f'"{c}"' if " " in c else c for c in cmd)
    if dry_run:
        return {"stage": name, "status": "dry-run", "command": shown, "output": "", "stderr": ""}
    from .certs import env as ca_env
    env = {**agent_env(), **ca_env(), **env_extra}
    try:
        p = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
    except FileNotFoundError:
        return {"stage": name, "status": "not installed", "command": shown, "output": "", "stderr": "run install.ps1 / install.sh first"}
    except subprocess.TimeoutExpired:
        return {"stage": name, "status": f"timed out after {TIMEOUT}s", "command": shown, "output": "", "stderr": ""}
    status = "ok" if p.returncode == 0 else f"exit {p.returncode}"
    err = p.stderr[-3000:]
    # judge errors only on a failed run: a successful Vibe answer is free text and can contain "429" (a Sharpe of 0.429)
    if p.returncode != 0 and needs_login(p.stdout + p.stderr):
        status = "needs login"
        err = LOGIN_HINT + "\n" + err
    elif p.returncode != 0 and is_quota(p.stdout + p.stderr):
        status = "quota (429)"
        err = (f"{env_extra.get('LANGCHAIN_MODEL_NAME', 'this model')}: OpenAI returned 429 (rate limit or no credit). "
               "Check usage limits and billing at platform.openai.com.\n") + err
    return {"stage": name, "status": status, "command": shown, "output": p.stdout[-KEEP:], "stderr": err}


# 1. collector -> Vibe-Trading -------------------------------------------------------------------------
# Purged walk-forward (idea from the Kaggle Jane Street Market Prediction solutions; no code copied)
EMBARGO = ("Leave an embargo gap of at least max(longest lookback, holding period) bars between every train and test window, and report: the embargo in bars, the longest lookback in bars, the holding period in bars, the last out-of-sample date, and the return of the recent half vs the older half of the test period. ")
VIBE_PROMPT_FAST = ("Data pack for {sym}, keep it short. Use daily prices (the PRICE DATA file when given, else load 1 year); report last close, 20/60/250-day "
                    "returns, volatility and max drawdown. Backtest buy-and-hold plus the strategies in the PLAN below, with "
                    "fees, and run a walk-forward check (3 windows). " + EMBARGO + "Report CAGR, Sharpe, max drawdown and trade count for "
                    "each. List up to 5 news headlines from the last 14 days with date and URL. Source and as-of date for "
                    "every number; only numbers your tools returned. Under 400 words.\n\nPLAN (from the desk's lead analyst)\n{plan}")
VIBE_PROMPT = ("Build a data pack for {sym}. 1) Use daily prices (the PRICE DATA file when given, else load 2 years); report last close, 20/60/250-day returns, "
               "volatility, max drawdown. 2) Load the latest financial statements and key ratios (revenue, margins, EPS, "
               "debt, free cash flow) if the asset has them. 3) List news headlines from the last 14 days with date and URL. "
               "4) Backtest buy-and-hold and each strategy in the PLAN below with realistic fees; run walk-forward validation "
               "(5 windows), a Monte Carlo test and a bootstrap Sharpe confidence interval. " + EMBARGO + "Report CAGR, Sharpe, max "
               "drawdown, win rate and trade count for each. Give the source and as-of date for every number. "
               "Use only numbers your tools returned.\n\nPLAN (from the desk's lead analyst)\n{plan}")


def vibe_home():
    """Vibe-Trading's own home: VIBE_TRADING_HOME if set, else ~/.vibe-trading, exactly as Vibe resolves it.
    The desk shares it on purpose: Vibe's ChatGPT login is one file with one lock there, and every token refresh
    rotates the refresh token, so a copy in a second home would break the other one (Vibe refuses shared tokens)."""
    return Path(os.environ.get("VIBE_TRADING_HOME", "").strip() or Path.home() / ".vibe-trading").expanduser()


# Vibe-Trading 0.1.20 keeps its ChatGPT login in <its home>/auth/openai-codex.json (src/providers/openai_codex.py).
VIBE_LOGIN = Path("auth") / "openai-codex.json"


def vibe_login_file():
    return vibe_home() / VIBE_LOGIN


def vibe_login_ok():
    """Read-only check: the login file has the fields Vibe needs (access, refresh, account_id). Values never printed."""
    try:
        d = json.loads(vibe_login_file().read_text(encoding="utf-8"))
        return all(d.get(k) for k in ("access", "refresh", "account_id"))
    except (OSError, ValueError, AttributeError):
        return False


LOGIN_HINT = "Vibe-Trading has no working ChatGPT login: run  openai-tradingagents vibe-login  once."
LOGIN_ERRORS = ("OpenAI Codex is not logged in", "Codex OAuth session was invalidated", "provider login openai-codex")


def needs_login(text):
    return any(e in text for e in LOGIN_ERRORS)


QUOTA_ERRORS = ("Error code: 429", "RateLimitError", "insufficient_quota", "429 Too Many Requests", "status_code=429", "HTTP 429")


def is_quota(text):
    return any(e in text for e in QUOTA_ERRORS)


TRACE_READER = (
    "import json,sys\n"
    "from src.agent.trace import TraceWriter\n"
    "d=TraceWriter.find_trace_dir(sys.argv[1])\n"
    "e=TraceWriter.read(d, resolve_offloads=True, resolve_fields={'content'})\n"
    "a=[x['content'] for x in e if x.get('type')=='answer' and x.get('content')]\n"
    "print(json.dumps(a[-1] if a else ''))\n")


def _vibe_trace_answer(run_id):
    """The answer text lives in Vibe-Trading's trace; read it with Vibe's own TraceWriter in its own venv."""
    py = Path(vibe_exe()).with_name("python.exe" if os.name == "nt" else "python")
    if not py.exists():
        return ""
    try:
        p = subprocess.run([str(py), "-c", TRACE_READER, run_id], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, env={**os.environ, "VIBE_TRADING_HOME": str(vibe_home())})
        return json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 and p.stdout.strip() else ""
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, IndexError):
        return ""


def _metrics(run_dir):
    mfile = Path(run_dir or "") / "artifacts" / "metrics.csv"
    if run_dir and mfile.is_file():
        return "\n\nBacktest metrics (artifacts/metrics.csv):\n" + mfile.read_text(encoding="utf-8", errors="ignore")[:4000]
    return ""


_SUMMARY = re.compile(r"Status: [A-Z_]+\r?\nElapsed: ")
_TIPS = ("Dashboard:", "Tip:", "vibe-trading --show", "vibe-trading --continue", "Continue:", "Show:")


_LINK = re.compile(r"\]\(([^)\s:#]+)\)")


def _absolute_links(text, run_dir):
    """Vibe links its files relative to its run folder (e.g. [metrics](desk_metrics.csv)); the report lives elsewhere,
    so point those links at the real files."""
    if not run_dir:
        return text

    def fix(m):
        for base in (Path(run_dir), Path(run_dir) / "artifacts"):
            f = base / m.group(1)
            if f.is_file():
                return "](" + f.resolve().as_uri() + ")"
        return m.group(0)
    return _LINK.sub(fix, text)


def _vibe_plain_answer(stdout):
    """`vibe-trading --no-rich -p` ends with a summary block, then the answer:
    Status: SUCCESS / Elapsed: ... / Run ID: ... / Run dir: ... / Metrics: return=..., sharpe=... / (blank) / answer.
    Streamed text is printed without a final newline, so the block can start mid-line. Returns (answer, run_dir)."""
    found = list(_SUMMARY.finditer(stdout))
    if not found:
        return "", None
    lines = stdout[found[-1].start():].splitlines()
    i, head, run_dir = 0, [], None
    while i < len(lines) and lines[i].strip():
        head.append(lines[i])
        if lines[i].startswith("Run dir: "):
            run_dir = lines[i][len("Run dir: "):].strip()
        i += 1
    body = lines[i:]
    while body and (not body[-1].strip() or body[-1].strip().startswith(_TIPS)):
        body.pop()
    body = _absolute_links("\n".join(body).strip(), run_dir)
    summary = "\n".join(l for l in head if l.startswith(("Status: ", "Metrics: ", "Reason: ", "Review: ")))
    return (summary + ("\n\n" + body if body else "") + _metrics(run_dir)).strip(), run_dir


def _vibe_answer(stdout, since):
    """The answer Vibe-Trading printed (plain mode), plus <run_dir>/artifacts/metrics.csv. Older --json output is still
    read through the run trace. Falls back to the newest session transcript."""
    ans, _ = _vibe_plain_answer(stdout)
    if ans:
        return ans
    for line in reversed(stdout.strip().splitlines()):
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(j, dict):
            continue
        ans = (_vibe_trace_answer(j["run_id"]) if j.get("run_id") else "") + _metrics(j.get("run_dir"))
        if ans.strip():
            return ans
        break
    sessions = sorted((p for p in (vibe_home() / "sessions").glob("*/transcript_*.jsonl") if p.stat().st_mtime >= since),
                      key=lambda p: p.stat().st_mtime)
    for t in reversed(sessions):
        for line in reversed(t.read_text(encoding="utf-8", errors="ignore").splitlines()):
            try:
                m = json.loads(line)
            except json.JSONDecodeError:
                continue
            if m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip():
                return m["content"]
    return ""


def vibe_usage(since=0, run_dir=None, swarm_run=None):
    """Tokens Vibe-Trading reported. With run_dir or swarm_run (a run.json path) only that run is counted, so the Vibe
    stage, the committee running beside it, and the user's own Vibe-Trading activity never count each other."""
    tot = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "calls": 0}
    if run_dir or swarm_run:
        runs = [Path(run_dir) / "llm_usage.json"] if run_dir else []
        swarms = [Path(swarm_run)] if swarm_run else []
    else:
        runs = [f for f in (vibe_home() / "runs").glob("*/llm_usage.json") if f.stat().st_mtime >= since]
        swarms = [f for f in (vibe_home() / "swarm" / "runs").glob("*/run.json") if f.stat().st_mtime >= since]
    for f in runs:
        try:
            t = json.loads(f.read_text(encoding="utf-8")).get("totals", {})
        except (OSError, ValueError):
            continue
        for k in tot:
            tot[k] += int(t.get(k, 0) or 0)
    for f in swarms:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        tot["input_tokens"] += int(r.get("total_input_tokens") or 0)
        tot["output_tokens"] += int(r.get("total_output_tokens") or 0)
    return tot


PRICE_NOTE = ("PRICE DATA (use this first): {n} daily OHLCV bars for {sym}, {first} to {last}, source {source}, "
              "downloaded by the desk, are in the CSV file {path} (columns date,open,high,low,close,volume). Load this "
              "file with pandas for every price-based number, every backtest and every walk-forward window. Do not start "
              "history_data jobs, broker or connector calls, or other price downloads. Use other tools only for "
              "fundamentals and news. If the file lacks something a strategy needs (for example perpetual funding), say "
              "so and test what the file supports. Size every train, test and embargo window to the bars in this file. ")


def price_csv(sym, bars, source, dry_run=False):
    """Write the desk's bars into Vibe's uploads folder (a folder Vibe's tools may read). Returns the prompt note."""
    from datetime import datetime as _dt
    up = vibe_home() / "uploads"
    path = up / f"desk-{sym}-{_dt.now().strftime('%Y%m%d-%H%M%S')}.csv"
    if not dry_run:
        up.mkdir(parents=True, exist_ok=True)
        for old in up.glob("desk-*.csv"):  # keep the folder small: drop the desk's own files older than 7 days
            try:
                if old.stat().st_mtime < __import__("time").time() - 7 * 86400:
                    old.unlink()
            except OSError:
                pass
        path.write_text("date,open,high,low,close,volume\n" + "".join(",".join(map(str, b)) + "\n" for b in bars),
                        encoding="utf-8")
    return PRICE_NOTE.format(n=len(bars), sym=sym, first=bars[0][0], last=bars[-1][0], source=source, path=path)


def vibe_trading(sym, dry_run=False, deep=False, plan="(no plan: test a 20/50 SMA crossover)", iters=None,
                 bars=None, source="Yahoo Finance"):
    import time
    since = time.time() - 1
    iters = str(iters or os.environ.get("OTA_VIBE_MAX_ITER", "40" if deep else "20"))
    prompt = (VIBE_PROMPT if deep else VIBE_PROMPT_FAST).format(sym=sym, plan=plan)
    if bars:
        prompt = price_csv(sym, bars, source, dry_run) + prompt
    # plain text, not --json: in --json mode Vibe prints only {status, run_id, run_dir, reason} and drops the answer
    cmd = [vibe_exe(), "--no-rich", "-p", prompt, "--max-iter", iters]
    env, model = vibe_env("collector")
    r = _run("Vibe-Trading", cmd, env, dry_run)
    r["model"] = model
    if not dry_run:
        _, run_dir = _vibe_plain_answer(r["output"])
        r["output"] = (_vibe_answer(r["output"], since) or r["output"])[-KEEP:]
        r["usage"] = vibe_usage(since, run_dir=run_dir) if run_dir else vibe_usage(since)
    return r


# 2. analyst -> Vibe-Trading investment committee ---------------------------------------------------------
def _committee_runs(sym, since):
    """Swarm runs started for this symbol since `since`, oldest first. Matching on user_vars.target keeps two desk runs
    in parallel (one Vibe home) from reading each other's committee."""
    out = []
    for f in (vibe_home() / "swarm" / "runs").glob("*/run.json"):
        try:
            if f.stat().st_mtime < since:
                continue
            target = (json.loads(f.read_text(encoding="utf-8")).get("user_vars") or {}).get("target")
        except (OSError, ValueError, AttributeError):
            continue
        if str(target or "").upper() == sym.upper():
            out.append(f)
    return sorted(out, key=lambda f: f.stat().st_mtime)


def committee(sym, dry_run=False):
    import time
    since = time.time() - 1
    market = "crypto" if sym.upper().endswith(("USDT", "-USDT", "-USD")) else "US"
    cmd = [vibe_exe(), "--swarm-run", "investment_committee", json.dumps({"target": sym, "market": market})]
    # bundled presets pin no model, so LANGCHAIN_MODEL_NAME decides what every committee agent runs on
    env, model = vibe_env("analyst")
    r = _run("Investment committee (Vibe-Trading)", cmd, env, dry_run)
    r["model"] = model
    if not dry_run:
        runs = _committee_runs(sym, since)
        if runs:
            run = json.loads(runs[-1].read_text(encoding="utf-8"))
            summaries = [f"[{t.get('agent_id', t.get('id'))}] {t['summary']}" for t in run.get("tasks", []) if t.get("summary")]
            if run.get("final_report") or summaries:
                r["output"] = (str(run.get("final_report") or "") + "\n\n" + "\n\n".join(summaries)).strip()[-KEEP:]
            if run.get("status") == "failed":
                errs = [json.loads(t.read_text(encoding="utf-8")).get("error") or "" for t in (runs[-1].parent / "tasks").glob("*.json")]
                msg = next((e for e in errs if is_quota(e)), next((e for e in errs if e), ""))
                if r["status"] == "needs login" or needs_login(msg):
                    r["status"], r["stderr"] = "needs login", LOGIN_HINT + "\n" + msg[:600]
                else:
                    r["status"] = "quota (429)" if is_quota(msg) else "failed"
                    r["stderr"] = ((f"{model}: OpenAI returned 429 (rate limit or no credit). "
                                    "Check usage limits and billing at platform.openai.com.\n") if is_quota(msg) else "") + msg[:600]
        r["usage"] = vibe_usage(swarm_run=runs[-1]) if runs else vibe_usage(swarm_run=None, run_dir=None, since=since)
    return r


# optional: analyst -> ai-hedge-fund (needs paid market data) ----------------------------------------------
MANDATE = ROOT / "mandates" / "committee.yaml"


def tool_exe(tool, name):
    """Each tool lives in its own venv under .tools/ (like pipx), because their dependencies clash."""
    for p in (ROOT / ".tools" / tool / "Scripts" / f"{name}.exe", ROOT / ".tools" / tool / "bin" / name,
              ROOT / ".tools" / tool / "node_modules" / ".bin" / (f"{name}.cmd" if os.name == "nt" else name)):
        if p.exists():
            return str(p)
    return shutil.which(name) or name


def aihf_exe():
    return tool_exe("aihf", "aihf")


def vibe_exe():
    return tool_exe("vibe", "vibe-trading")


def ta_exe():
    """npm install --prefix .tools/ta @tauric/tradingagents puts it in .tools/ta/node_modules/.bin. None if missing."""
    p = tool_exe("ta", "tradingagents")
    return p if os.path.isabs(p) else None


def has_aihf_data():
    return bool(os.environ.get("FINANCIAL_DATASETS_API_KEY") or os.environ.get("X402_WALLET_PRIVATE_KEY"))


def ai_hedge_fund(sym, out_dir, dry_run=False):
    model = model_for("analyst")
    if not (os.environ.get("FINANCIAL_DATASETS_API_KEY") or os.environ.get("X402_WALLET_PRIVATE_KEY")) and not dry_run:
        return {"stage": "ai-hedge-fund", "status": "skipped", "model": model, "command": "",
                "output": "", "stderr": "needs FINANCIAL_DATASETS_API_KEY (financialdatasets.ai) or an x402 wallet; see README"}
    out = Path(out_dir) / f"aihf-{sym}.json"
    end = date.today()
    cmd = [aihf_exe(), "--model", model, "backtest", str(MANDATE), "--universe", sym,
           "--start", (end - timedelta(days=365)).isoformat(), "--end", end.isoformat(), "--out", str(out)]
    r = _run("ai-hedge-fund", cmd, {"OPENAI_API_KEY": _key()}, dry_run)
    r["model"] = model
    if out.exists():
        try:
            r["output"] = json.dumps(json.loads(out.read_text(encoding="utf-8")), indent=1)[:KEEP]
        except json.JSONDecodeError:
            pass
    return r


# 3. strategist -> TradingAgents ------------------------------------------------------------------------------
TA_PROMPT = ("Research {sym} for a 2-6 week swing trade, working from the DATA PACK below (it was fetched minutes ago "
             "by Vibe-Trading and Python; treat it as your source and cite it). Cover price action and volatility, "
             "fundamentals, recent news, what the backtest and its walk-forward check say, and the 3 biggest risks. End "
             "with a bull case, a bear case and the levels that would invalidate each. Do not invent numbers that are "
             "not in the pack or in your own tool results.\n\nDATA PACK\n{pack}")


def strategist_prompt(sym, pack):
    return TA_PROMPT.format(sym=sym, pack=pack[:24_000])


def trading_agents(sym, pack="", dry_run=False):
    """Research on the data pack. Without the CLI, the same question goes straight to the strategist model."""
    q = strategist_prompt(sym, pack)
    r = trading_agents_raw(q, dry_run)
    if r["status"] == "not installed" and not dry_run:
        try:
            return _direct(q, r["model"], r["stderr"])
        except Exception as e:
            r["stderr"] += f"; direct call failed: {str(e)[:300]}"
    return r


def ta_command(q, model, reasoning, exe="tradingagents"):
    """tradingagents 1.0.2: -p = one question, printed answer; --model provider/id; --reasoning none..max."""
    return [exe, "-p", q, "--model", f"openai/{model}", "--reasoning", reasoning, "--limit", "question.time=20m"]


def _direct(q, model, why):
    """TradingAgents CLI missing: ask the strategist model the same question directly (llm.py backend)."""
    from .llm import OpenAIClient
    text = OpenAIClient().ask("strategist", model, "You are the lead analyst of a trading desk.", q)
    return {"stage": "TradingAgents", "status": "ok (direct)", "model": model, "command": "",
            "output": str(text)[-KEEP:], "stderr": why + f": question sent to {model} directly"}


def trading_agents_raw(q, dry_run=False):
    model = model_for("strategist")
    reasoning = os.environ.get("OTA_TA_REASONING", _effort("strategist"))
    # API key -> OPENAI_API_KEY (tradingagents reads it); codex backend -> `tradingagents login chatgpt` once
    env = {"OPENAI_API_KEY": _key()} if _key() else {}
    if os.environ.get("OPENAI_BASE_URL"):
        env["OPENAI_BASE_URL"] = os.environ["OPENAI_BASE_URL"]
    if os.environ.get("TAURIC_API_KEY"):
        env["TAURIC_API_KEY"] = os.environ["TAURIC_API_KEY"]
    exe = ta_exe()
    if not exe:  # brain.py and trading_agents() then ask the strategist model directly
        return {"stage": "TradingAgents", "status": "not installed", "model": model,
                "command": " ".join(ta_command("<question>", model, reasoning)), "output": "",
                "stderr": "TradingAgents CLI not installed (run install.sh / install.ps1)"}
    r = _run("TradingAgents", ta_command(q, model, reasoning, exe), env, dry_run)
    r["model"] = model
    return r
