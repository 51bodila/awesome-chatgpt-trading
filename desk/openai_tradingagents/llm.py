"""OpenAI client: Responses API over plain HTTPS (no SDK) or the Codex CLI, disk cache, token and cost accounting, dry-run mode.

Backends:
- "api":   POST {OPENAI_BASE_URL}/responses with OPENAI_API_KEY.
- "codex": `codex exec` on the user's ChatGPT login, no API key. Codex CLI 0.177.1 or newer runs gpt-6.3-astra on a
           ChatGPT login; an older CLI refuses it, so on that error the call is retried on OTA_CODEX_FALLBACK
           (default gpt-6.2-sol) and the usage row says so.
- "auto":  api if OPENAI_API_KEY is set, else codex if `codex` is on PATH, else a clear exit message.
"""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from .roles import PRICES, effort_for

BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
CACHE_DIR = Path(os.environ.get("OTA_CACHE_DIR", ".ota_cache"))
CODEX_FALLBACK = os.environ.get("OTA_CODEX_FALLBACK", "gpt-6.2-sol")
CODEX_TIMEOUT = int(os.environ.get("OTA_CODEX_TIMEOUT", "900"))
# The exact `codex exec` flags (codex-cli 0.172.0). Placeholders are filled per call; schema and prompt are appended.
CODEX_CMD = ["exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
             "-m", "{model}", "-c", 'model_reasoning_effort="{effort}"', "-o", "{out}"]
CODEX_NOT_SUPPORTED = "not supported when using Codex with a ChatGPT account"
ARG_LIMIT = 7000  # longer prompts (and every prompt on Windows, where codex.cmd mangles newlines) go through stdin


class OpenAIError(RuntimeError):
    pass


GeminiError = OpenAIError  # old name, kept for any caller that still catches it


class Usage:
    def __init__(self):
        self.rows = []  # (role, model, in_tokens, out_tokens, usd, seconds, note)

    def add(self, role, model, tin, tout, secs, note=None):
        price = PRICES.get(model)
        pin, pout = price or (0.0, 0.0)
        usd = tin / 1e6 * pin + tout / 1e6 * pout
        if note is None and price is None:
            note = "price unknown"
        self.rows.append((role, model, tin, tout, usd, secs, note))

    def table(self):
        lines = ["| Role | Model | Input tokens | Output tokens | Cost (USD) | Seconds |", "|---|---|---|---|---|---|"]
        for r in self.rows:
            cost = r[6] if len(r) > 6 and r[6] else f"{r[4]:.4f}"
            lines.append(f"| {r[0]} | {r[1]} | {r[2]:,} | {r[3]:,} | {cost} | {r[5]:.1f} |")
        tot = sum(r[4] for r in self.rows)
        lines.append(f"| **Total** | | {sum(r[2] for r in self.rows):,} | {sum(r[3] for r in self.rows):,} | **{tot:.4f}** | {sum(r[5] for r in self.rows):.1f} |")
        if any(len(r) > 6 and r[6] == "price unknown" for r in self.rows):
            lines.append("\nRows marked \"price unknown\" use a model missing from roles.PRICES and count as $0 in the total.")
        return "\n".join(lines)


def strict_schema(schema):
    """Gemini-style schema ("OBJECT", "nullable") -> OpenAI strict JSON schema.

    Strict mode wants lowercase types, additionalProperties false and every property listed in `required`;
    a property that was optional becomes nullable instead, so the model may return null for it."""
    s = copy.deepcopy(schema)
    nullable = s.pop("nullable", False)
    t = s.get("type")
    if isinstance(t, str):
        t = s["type"] = t.lower()
    if t == "object":
        req = set(s.get("required", []))
        props = {k: strict_schema(v) for k, v in s.get("properties", {}).items()}
        for k in props:
            if k not in req:
                props[k] = _nullable(props[k])
        s["properties"], s["required"], s["additionalProperties"] = props, list(props), False
    elif t == "array" and "items" in s:
        s["items"] = strict_schema(s["items"])
    return _nullable(s) if nullable else s


def _nullable(s):
    t = s.get("type")
    if isinstance(t, str):
        s["type"] = [t, "null"]
    if "enum" in s and None not in s["enum"]:
        s["enum"] = s["enum"] + [None]
    return s


def output_text(data):
    """Concatenate output[].content[].text where type == "output_text" (the raw API has no top-level output_text)."""
    if isinstance(data.get("output_text"), str):
        return data["output_text"]
    return "".join(c.get("text", "") for item in data.get("output") or [] for c in item.get("content") or []
                   if c.get("type") == "output_text")


def find_codex():
    return shutil.which("codex")  # on Windows this finds codex.cmd too


class OpenAIClient:
    """One client for every role. `dry_run` returns a placeholder instead of calling a model."""

    def __init__(self, api_key=None, dry_run=False, use_cache=True, backend="auto"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.dry_run = dry_run
        self.use_cache = use_cache
        self.usage = Usage()
        self.codex = None
        self.last_model = None  # the model that really answered the last call (codex may fall back)
        self.backend = "dry-run" if dry_run else self._pick(backend or "auto")

    def _pick(self, backend):
        if backend == "auto":
            backend = "api" if self.api_key else ("codex" if find_codex() else None)
            if backend is None:
                raise SystemExit("No OPENAI_API_KEY and no `codex` CLI on PATH. Put OPENAI_API_KEY in .env, or install "
                                 "the Codex CLI (npm i -g @openai/codex) and run `codex login`, or use --dry-run.")
        if backend == "api" and not self.api_key:
            raise SystemExit("No OPENAI_API_KEY found. Put it in .env (see .env.example), use --backend codex, or run with --dry-run.")
        if backend == "codex":
            self.codex = find_codex()
            if not self.codex:
                raise SystemExit("`codex` CLI not found on PATH. Install it (npm i -g @openai/codex), run `codex login`, "
                                 "or use --backend api with OPENAI_API_KEY.")
        if backend not in ("api", "codex"):
            raise SystemExit(f"Unknown backend {backend!r}: use auto, api or codex.")
        return backend

    def ask(self, role, model, system, prompt, json_mode=False, schema=None, effort=None):
        json_mode = json_mode or schema is not None
        effort = effort or effort_for(role)
        key = hashlib.sha256(json.dumps([model, effort, system, prompt, json_mode, schema]).encode()).hexdigest()[:24]
        cpath = CACHE_DIR / f"{key}.json"
        if self.use_cache and cpath.exists() and not self.dry_run:
            hit = json.loads(cpath.read_text(encoding="utf-8"))
            self.usage.add(role + " (cached)", hit.get("model", model), 0, 0, 0.0, note="0.0000")
            self.last_model = hit.get("model", model)
            return hit["text"]
        if self.dry_run:
            text = f"[dry-run: {role} on {model} ({effort}); prompt was {len(prompt):,} chars]"
            if json_mode:
                text = json.dumps({"dry_run": True, "role": role, "verdict": "NO-GO", "reasons": ["dry run, no model called"]})
            self.usage.add(role + " (dry-run, input estimate)", model, len(prompt) // 4, 0, 0.0)
            return text
        t0 = time.time()
        if self.backend == "codex":
            text, ran, tin, tout = self._codex(model, effort, system, prompt, json_mode, schema)
            label = role + (f" (codex, fallback from {model})" if ran != model else " (codex)")
            self.usage.add(label, ran, tin, tout, time.time() - t0, note="ChatGPT plan")
        else:
            text, ran, tin, tout = self._api(role, model, effort, system, prompt, json_mode, schema)
            self.usage.add(role, ran, tin, tout, time.time() - t0)
        self.last_model = ran
        if self.use_cache:
            CACHE_DIR.mkdir(exist_ok=True)
            cpath.write_text(json.dumps({"model": ran, "text": text}), encoding="utf-8")
        return text

    # ---- Responses API -------------------------------------------------------------------------------------
    def _api(self, role, model, effort, system, prompt, json_mode, schema):
        body = {"model": model, "instructions": system, "input": prompt, "reasoning": {"effort": effort}, "store": False}
        if schema:  # structured output: the API enforces the shape, Python still validates
            body["text"] = {"format": {"type": "json_schema", "name": "answer", "schema": strict_schema(schema), "strict": True}}
        elif json_mode:  # json_object needs the word JSON in the input
            body["instructions"] = (system + "\n\nReply with one JSON object only.").strip()
            body["text"] = {"format": {"type": "json_object"}}
        req = urllib.request.Request(
            f"{BASE_URL}/responses", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    data = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="ignore")[:400]
                if e.code in (429, 500, 503) and attempt < 3:
                    time.sleep(2 ** attempt * 3)
                    continue
                if e.code == 401:
                    raise OpenAIError(f"OpenAI API returned 401 for {model} ({role}): check OPENAI_API_KEY in .env.")
                raise OpenAIError(f"OpenAI API error {e.code} for {model} ({role}): {msg[:200]}")
        if data.get("error"):
            raise OpenAIError(f"OpenAI API error for {model} ({role}): {str(data['error'])[:200]}")
        u = data.get("usage") or {}
        return output_text(data), data.get("model") or model, u.get("input_tokens", 0), u.get("output_tokens", 0)

    # ---- Codex CLI -----------------------------------------------------------------------------------------
    def _codex(self, model, effort, system, prompt, json_mode, schema):
        full = (system + "\n\n" + prompt) if system else prompt
        if json_mode and not schema:
            full += "\n\nReply with one JSON object only."
        with tempfile.TemporaryDirectory(prefix="ota_codex_") as tmp:
            extra = []
            if schema:
                sp = Path(tmp) / "schema.json"
                sp.write_text(json.dumps(strict_schema(schema)), encoding="utf-8")
                extra = ["--output-schema", str(sp)]
            ran = model
            text, out = self._codex_run(ran, effort, full, extra, tmp)
            if text is None and CODEX_NOT_SUPPORTED in out and model != CODEX_FALLBACK:
                ran = CODEX_FALLBACK
                text, out = self._codex_run(ran, effort, full, extra, tmp)
            if text is None:
                raise OpenAIError(f"codex exec failed on {ran}: {out.strip()[-300:]}")
        return text, ran, len(full) // 4, len(text) // 4  # Codex does not report tokens here: rough estimate

    def _codex_run(self, model, effort, full, extra, tmp):
        """Run `codex exec` once. Returns (text or None, combined stdout+stderr)."""
        outfile = Path(tmp) / f"last_{model}.txt"
        args = [a.format(model=model, effort=effort, out=outfile) for a in CODEX_CMD] + extra
        use_stdin = os.name == "nt" or len(full) > ARG_LIMIT
        args.append("-" if use_stdin else full)  # "-" makes codex read the prompt from stdin
        p = subprocess.run([self.codex or find_codex() or "codex", *args], input=full if use_stdin else None,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=CODEX_TIMEOUT)
        out = (p.stdout or "") + "\n" + (p.stderr or "")
        text = outfile.read_text(encoding="utf-8").strip() if outfile.exists() else ""
        if p.returncode != 0 or not text:
            return None, out
        return text, out


Gemini = OpenAIClient  # old name, kept until every caller imports OpenAIClient


def parse_json(text):
    """Models sometimes wrap JSON in ``` fences; strip them before parsing."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        return {"verdict": "NO-GO", "reasons": ["model returned unparseable JSON"], "raw": text[:2000]}
