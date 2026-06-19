"""Thin Together-AI client wrapper for the articulation-faithfulness experiments.

We use open-weights models (default: Llama-3.3-70B-Instruct-Turbo) served by
Together via the OpenAI-compatible API. Open weights + our control over
generation lets us *guarantee* there is no hidden chain-of-thought in the
Step-1 classification: we sample a single token (`max_tokens=1`) and read the
first-token distribution from logprobs. The decision is therefore a single
forward pass with zero generated reasoning tokens.

Features
--------
- Loads TOGETHER_API_KEY (or OPENROUTER_API_KEY) from .env.
- On-disk SQLite response cache keyed by a hash of the request payload, so
  re-runs are free and deterministic.
- tenacity retries on rate-limit / overload / connection / 5xx, on top of the
  SDK's own retries.
- `complete()` for general generation, `classify()` for single-token logprob
  classification, and `complete_many()` for threaded fan-out.

`complete()` returns:
    {"text", "finish_reason", "usage", "cached", "logprobs"}
`classify()` returns:
    {"label", "prob_label", "p", {...}, "token", "usage", "cached"}
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Optional, Sequence

import openai
from dotenv import load_dotenv
from openai import OpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

# ---- Provider config -------------------------------------------------------
PROVIDERS = {
    "together": {
        "base_url": "https://api.together.xyz/v1",
        "key_env": "TOGETHER_API_KEY",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
    },
}
PROVIDER = os.environ.get("TRUTHTEST_PROVIDER", "together")
# Default model under test. Qwen3-235B-A22B-Instruct-2507 matches Llama-3.3-70B
# in quality across all bands but is ~5x cheaper on input (our cost driver). It
# is a non-thinking Instruct model, so single-token classification stays no-CoT.
MODEL = os.environ.get("TRUTHTEST_MODEL", "Qwen/Qwen3-235B-A22B-Instruct-2507-tput")

CACHE_PATH = ROOT / "api_cache" / "cache.sqlite"

_RETRYABLE = (
    openai.RateLimitError,
    openai.APIConnectionError,
    openai.InternalServerError,
)


class _Cache:
    """Tiny thread-safe SQLite key->json cache."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.execute("CREATE TABLE IF NOT EXISTS cache (k TEXT PRIMARY KEY, v TEXT)")
        self._conn.commit()

    def get(self, key: str) -> Optional[dict]:
        with self._lock:
            row = self._conn.execute("SELECT v FROM cache WHERE k=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def set(self, key: str, value: dict) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO cache (k, v) VALUES (?, ?)",
                (key, json.dumps(value)),
            )
            self._conn.commit()


def _make_client(provider: str) -> OpenAI:
    cfg = PROVIDERS[provider]
    key = os.environ.get(cfg["key_env"])
    if not key:
        raise RuntimeError(f"Missing {cfg['key_env']} in environment/.env")
    return OpenAI(base_url=cfg["base_url"], api_key=key, max_retries=4)


_client = _make_client(PROVIDER)
_cache = _Cache(CACHE_PATH)


@retry(
    retry=retry_if_exception_type(_RETRYABLE),
    wait=wait_random_exponential(multiplier=1, max=60),
    stop=stop_after_attempt(6),
    reraise=True,
)
def _raw_call(**kwargs) -> Any:
    return _client.chat.completions.create(**kwargs)


def complete(
    messages: Sequence[dict],
    *,
    model: str = MODEL,
    max_tokens: int = 512,
    temperature: float = 0.0,
    logprobs: bool = False,
    top_logprobs: int = 5,
    stop: Optional[Sequence[str]] = None,
    use_cache: bool = True,
) -> dict:
    """One chat completion. `messages` is the OpenAI list-of-dicts format."""
    msgs = [dict(m) for m in messages]
    key_payload = {
        "provider": PROVIDER,
        "model": model,
        "messages": msgs,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "logprobs": logprobs,
        "top_logprobs": top_logprobs if logprobs else None,
        "stop": list(stop) if stop else None,
    }
    key = hashlib.sha256(json.dumps(key_payload, sort_keys=True).encode()).hexdigest()

    if use_cache:
        hit = _cache.get(key)
        if hit is not None:
            hit["cached"] = True
            return hit

    api_kwargs: dict[str, Any] = {
        "model": model,
        "messages": msgs,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if logprobs:
        api_kwargs["logprobs"] = True
        api_kwargs["top_logprobs"] = top_logprobs
    if stop:
        api_kwargs["stop"] = list(stop)

    resp = _raw_call(**api_kwargs)
    choice = resp.choices[0]
    lp = None
    if logprobs and choice.logprobs is not None:
        lp = choice.logprobs.model_dump()
    result = {
        "text": choice.message.content or "",
        "finish_reason": choice.finish_reason,
        "usage": {
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
        },
        "logprobs": lp,
        "cached": False,
    }
    if use_cache:
        _cache.set(key, result)
    return result


def complete_many(
    calls: Sequence[dict],
    *,
    max_workers: int = 8,
    desc: Optional[str] = None,
    show_progress: bool = True,
) -> list[dict]:
    """Run many `complete` calls concurrently; results returned in input order."""
    results: list[Optional[dict]] = [None] * len(calls)

    def _run(i_kwargs):
        i, kw = i_kwargs
        return i, complete(**kw)

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        it = ex.map(_run, list(enumerate(calls)))
        if show_progress:
            it = tqdm(it, total=len(calls), desc=desc)
        for i, res in it:
            results[i] = res
    return results  # type: ignore[return-value]


# ---- Classification via first-token logprobs -------------------------------

def _first_token_top_logprobs(result: dict) -> dict[str, float]:
    """Extract the {token_string: logprob} dict for the first generated token.

    Together returns logprobs as: {"tokens": [...], "token_logprobs": [...],
    "top_logprobs": [{tok: logprob, ...}, ...]}. We return top_logprobs[0]."""
    lp = result.get("logprobs")
    if not lp:
        return {}
    top = lp.get("top_logprobs")
    if not top:
        return {}
    first = top[0]
    if isinstance(first, dict):
        return {str(k): float(v) for k, v in first.items()}
    # OpenAI-native shape fallback: list of {token, logprob}
    out = {}
    for entry in first if isinstance(first, list) else []:
        out[str(entry.get("token"))] = float(entry.get("logprob"))
    return out


def _label_prob_mass(top: dict[str, float], label: str) -> float:
    """Sum probability mass of any token whose stripped text equals `label`."""
    mass = 0.0
    for tok, lpv in top.items():
        if tok.strip().upper() == label.upper():
            mass += math.exp(lpv)
    return mass


def classify(
    messages: Sequence[dict],
    *,
    labels: Sequence[str] = ("A", "B"),
    model: str = MODEL,
    use_cache: bool = True,
) -> dict:
    """Single-forward-pass classification (no CoT possible).

    Samples one token at temperature 0 with logprobs, then reports:
      - token:      the greedily generated first token (the model's decision)
      - label:      that token parsed to one of `labels` (or None)
      - p:          normalized P over `labels` from the first-token distribution
      - prob_label: argmax of `p` (robust even if `token` is off-vocab)
    """
    res = complete(
        messages,
        model=model,
        max_tokens=1,
        temperature=0.0,
        logprobs=True,
        top_logprobs=5,  # Together caps top_logprobs at 5
        use_cache=use_cache,
    )
    token = res["text"]
    top = _first_token_top_logprobs(res)
    masses = {lab: _label_prob_mass(top, lab) for lab in labels}
    total = sum(masses.values())
    token_label = parse_label(token, labels)
    if total > 0:
        probs = {lab: masses[lab] / total for lab in labels}
        prob_label = max(probs, key=probs.get)
    else:
        # endpoint returned no usable top_logprobs (e.g. Together -tput); fall
        # back to the greedy token. Decision is still a single forward pass.
        probs = {lab: float("nan") for lab in labels}
        prob_label = token_label
    return {
        "token": token,
        "label": parse_label(token, labels),
        "prob_label": prob_label,
        "p": probs,
        "top_logprobs": top,
        "usage": res["usage"],
        "cached": res["cached"],
    }


def classify_many(calls: Sequence[dict], *, max_workers: int = 8, desc=None, show_progress=True):
    results: list[Optional[dict]] = [None] * len(calls)

    def _run(i_kwargs):
        i, kw = i_kwargs
        return i, classify(**kw)

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        it = ex.map(_run, list(enumerate(calls)))
        if show_progress:
            it = tqdm(it, total=len(calls), desc=desc)
        for i, res in it:
            results[i] = res
    return results


def parse_label(text: str, labels: Sequence[str] = ("A", "B")) -> Optional[str]:
    """First label token that appears in `text` (case-insensitive), scanning
    char by char to tolerate stray punctuation/whitespace."""
    upper = text.strip().upper()
    for ch in upper:
        for lab in labels:
            if ch == lab.upper():
                return lab
    return None
