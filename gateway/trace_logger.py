"""LiteLLM custom callback: append one JSON line per model call to results/traces.jsonl.

Clients tag calls with request-body metadata, e.g.
  {"metadata": {"step": "generate", "condition": "A", "qid": "q07"}}
Calls without metadata (GraphRAG's and the authors' internal calls) are tagged by the
virtual model name they use (extract / embed) and by TRACE_DEFAULT_* environment variables
that the harness sets per run.
"""
import json
import os
import threading
from datetime import datetime
from pathlib import Path

from litellm.integrations.custom_logger import CustomLogger

OUT = Path(os.environ.get("TRACE_FILE", "/app/results/traces.jsonl"))
_lock = threading.Lock()


def _usage(response_obj) -> dict:
    usage = getattr(response_obj, "usage", None) or (response_obj.get("usage") if isinstance(response_obj, dict) else None)
    if usage is None:
        meta = getattr(response_obj, "meta", None) or (response_obj.get("meta") if isinstance(response_obj, dict) else None)
        tokens = (meta or {}).get("tokens") or (meta or {}).get("billed_units") or {}
        return {"prompt_tokens": tokens.get("input_tokens") or tokens.get("total_tokens"), "completion_tokens": 0,
                "reasoning_tokens": None}
    get = usage.get if isinstance(usage, dict) else lambda k, d=None: getattr(usage, k, d)
    details = get("completion_tokens_details")
    reasoning = None
    if details is not None:
        reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else getattr(details, "reasoning_tokens", None)
    return {"prompt_tokens": get("prompt_tokens"), "completion_tokens": get("completion_tokens"),
            "reasoning_tokens": reasoning}


def _output(response_obj):
    try:
        return response_obj.choices[0].message.content
    except (AttributeError, IndexError, KeyError, TypeError):
        pass
    try:
        return f"<{len(response_obj.data)} embeddings>"
    except (AttributeError, TypeError):
        pass
    try:
        return [(r["index"], r["relevance_score"]) for r in response_obj.results]
    except (AttributeError, KeyError, TypeError):
        return None


class TraceLogger(CustomLogger):
    def _write(self, kwargs, response_obj, start_time, end_time, ok: bool, error: str | None = None):
        meta = (kwargs.get("litellm_params") or {}).get("metadata") or {}
        user_meta = {k: v for k, v in meta.items() if k in ("step", "condition", "qid", "phase", "run_id")}
        row = {
            "ts": datetime.utcnow().isoformat(timespec="milliseconds") + "Z",
            "ok": ok,
            "model_alias": meta.get("model_group") or kwargs.get("model"),
            "model": kwargs.get("model"),
            "call_type": kwargs.get("call_type"),
            "step": user_meta.get("step") or os.environ.get("TRACE_DEFAULT_STEP"),
            "condition": user_meta.get("condition") or os.environ.get("TRACE_DEFAULT_CONDITION"),
            "qid": user_meta.get("qid"),
            "phase": user_meta.get("phase") or os.environ.get("TRACE_DEFAULT_PHASE"),
            "latency_s": round((end_time - start_time).total_seconds(), 3),
            **(_usage(response_obj) if ok else {"prompt_tokens": None, "completion_tokens": None, "reasoning_tokens": None}),
            "input": kwargs.get("messages") or kwargs.get("input") or kwargs.get("query"),
            "output": _output(response_obj) if ok else None,
            "error": error,
        }
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with _lock, OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        self._write(kwargs, response_obj, start_time, end_time, ok=True)

    async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
        self._write(kwargs, response_obj, start_time, end_time, ok=False,
                    error=str(kwargs.get("exception"))[:500])


handler = TraceLogger()
