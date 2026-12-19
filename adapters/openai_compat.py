"""Models for the authors' code (kg container), routed through the LiteLLM gateway.

- chat_model(alias): LangChain ChatOpenAI pointed at the gateway; the alias (extract-c / extract-cfree)
  tags every extraction call in the trace, since LLMGraphTransformer cannot attach request metadata.
- ApiEncoder: drop-in for the SentenceTransformer object in the authors' g_retriever.py
  (encode(texts, normalize_embeddings=True, convert_to_numpy=True) -> np.ndarray), calling the
  gateway's `embed` alias with request metadata.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request

import numpy as np


def env(name: str, default: str | None = None) -> str:
    val = os.environ.get(name, default)
    if not val:
        raise SystemExit(f"missing setting {name} (see env.sample)")
    return val


def _num(name: str, default: str, kind):
    try:
        return kind(env(name, default))
    except ValueError:
        raise SystemExit(f"setting {name} is not a valid {kind.__name__} (value not shown)") from None


def gateway() -> str:
    return env("GATEWAY_URL", "http://gateway:4000").rstrip("/")


def chat_model(alias: str, max_tokens: int = 8192):
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        base_url=gateway() + "/v1",
        api_key=env("LITELLM_MASTER_KEY"),
        model=alias,
        temperature=0,
        max_tokens=max_tokens,
        timeout=_num("REQUEST_TIMEOUT_S", "120", float) * 3,
        max_retries=_num("MAX_RETRIES", "3", int),
    )


class ApiEncoder:
    def __init__(self, meta: dict, batch_size: int = 64):
        self.meta = meta
        self.batch_size = batch_size
        self.calls = 0
        self.seconds = 0.0

    def _embed(self, texts: list[str]) -> list[list[float]]:
        body = json.dumps({"model": "embed", "input": texts, "metadata": self.meta}).encode()
        req = urllib.request.Request(gateway() + "/v1/embeddings", data=body, method="POST",
                                     headers={"Authorization": f"Bearer {env('LITELLM_MASTER_KEY')}",
                                              "Content-Type": "application/json"})
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=_num("REQUEST_TIMEOUT_S", "120", float)) as r:
            data = json.loads(r.read())["data"]
        self.calls += 1
        self.seconds += time.perf_counter() - t0
        return [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]

    def encode(self, texts, normalize_embeddings: bool = True, convert_to_numpy: bool = True, **_ignored):
        texts = [str(t) for t in texts]
        vecs: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            vecs.extend(self._embed(texts[i:i + self.batch_size]))
        arr = np.asarray(vecs, dtype=np.float32)
        if normalize_embeddings:
            arr = arr / np.clip(np.linalg.norm(arr, axis=1, keepdims=True), 1e-12, None)
        return arr
