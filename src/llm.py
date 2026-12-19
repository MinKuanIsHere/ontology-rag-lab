"""Client for the LiteLLM gateway (OpenAI-compatible). Every call carries trace metadata.

Inside docker compose the gateway is http://gateway:4000; from the host, http://127.0.0.1:4000.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from src import config

_cfg = config.load()
BASE = _cfg.get("GATEWAY_URL", "http://gateway:4000").rstrip("/")
_KEY = _cfg.get("LITELLM_MASTER_KEY", "")
RETRIES = config.number(_cfg, "MAX_RETRIES", "3", int)
TIMEOUT = config.number(_cfg, "REQUEST_TIMEOUT_S", "120", float)
if not _KEY.startswith("sk-"):
    raise SystemExit("LITELLM_MASTER_KEY is missing or malformed in the local secrets file (see env.sample).")


class GatewayError(RuntimeError):
    pass


def _post(path: str, body: dict) -> dict:
    data = json.dumps(body).encode()
    last: Exception = GatewayError(f"no attempt made on {path}")
    for attempt in range(RETRIES):
        req = urllib.request.Request(BASE + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {_KEY}"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            last = GatewayError(f"HTTP {e.code} on {path}: {e.read()[:300]!r}")
            if e.code < 500 and e.code != 429:
                break
        except (urllib.error.URLError, TimeoutError) as e:
            last = GatewayError(f"{type(e).__name__} on {path}: {e}")
        time.sleep(2 ** attempt)
    raise last


def chat(alias: str, messages: list[dict], meta: dict, **kw) -> dict:
    """Returns {"text", "usage", "latency_s", "raw"}."""
    body = {"model": alias, "messages": messages, "temperature": 0, "metadata": meta, **kw}
    t0 = time.perf_counter()
    out = _post("/v1/chat/completions", body)
    msg = out["choices"][0]["message"]
    return {"text": (msg.get("content") or "").strip(), "usage": out.get("usage", {}),
            "latency_s": time.perf_counter() - t0, "raw": out}


def embed(texts: list[str], meta: dict) -> list[list[float]]:
    out = _post("/v1/embeddings", {"model": "embed", "input": texts, "metadata": meta})
    return [d["embedding"] for d in sorted(out["data"], key=lambda d: d["index"])]


def rerank(query: str, documents: list[str], meta: dict) -> list[tuple[int, float]]:
    out = _post("/rerank", {"model": "rerank", "query": query, "documents": documents, "metadata": meta})
    return [(r["index"], r["relevance_score"]) for r in out["results"]]
