"""Minimal client for the OpenAI-compatible model provider (LLM_API_BASE), stdlib only.
Used by helper scripts that talk to the provider directly; the study itself goes through the gateway."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request


class Client:
    def __init__(self, cfg: dict[str, str]):
        self.base = cfg["LLM_API_BASE"].rstrip("/")
        self._key = cfg["LLM_API_KEY"]
        self.timeout = float(cfg.get("REQUEST_TIMEOUT_S", 120))
        self.retries = int(cfg.get("MAX_RETRIES", 3))

    def __repr__(self) -> str:  # never leak the key
        return f"Client(base={self.base!r})"

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            f"{self.base}{path}", data=data, method=method,
            headers={"Authorization": f"Bearer {self._key}",
                     "Content-Type": "application/json", "Accept": "application/json"})
        last: Exception = RuntimeError(f"no attempt made on {path} (MAX_RETRIES={self.retries})")
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                last = RuntimeError(f"HTTP {e.code} on {path}: {e.read()[:300]!r}")
                if e.code < 500 and e.code != 429:
                    break
            except (urllib.error.URLError, TimeoutError) as e:
                last = RuntimeError(f"{type(e).__name__} on {path}: {e}")
            time.sleep(2 ** attempt)
        raise last

    def models(self) -> list[dict]:
        return self._request("GET", "/models").get("data", [])

    def chat(self, model: str, messages: list[dict], **kw) -> dict:
        t0 = time.perf_counter()
        out = self._request("POST", "/chat/completions", {"model": model, "messages": messages, **kw})
        out["_latency_s"] = time.perf_counter() - t0
        return out

    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        out = self._request("POST", "/embeddings", {"model": model, "input": texts})
        return [d["embedding"] for d in sorted(out["data"], key=lambda d: d["index"])]
