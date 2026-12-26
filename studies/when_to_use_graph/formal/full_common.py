"""Shared pieces of the full run: frozen questions, token cap, resumable storage, one step at a time.

The steps that call a model get their questions from visible_questions(), which keeps the id, the type
and the question text only. The answer fields are loaded by the scoring script, never by a run step.
"""
from __future__ import annotations

import fcntl
import json
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import pilot  # noqa: E402  (also puts the repository root on the path)

QUESTIONS = HERE / "questions.jsonl"
HASH_FILE = HERE / "questions.sha256"
OUT = pilot.OUT / "full"
RETRIEVAL = OUT / "retrieval"
ANSWERS = OUT / "answers.jsonl"  # A+, A+filter, B-local, C
ANSWERS_GLOBAL = OUT / "answers_global.jsonl"  # B-global, A-wide
FAILURES = OUT / "failures.jsonl"
CAP_TOKENS = 22_000_000
SEED = 20261225
VISIBLE = ("id", "type", "question")
METHODS = {"direct_lookup": ("A+", "B-local", "C"), "hidden_link": ("A+", "B-local", "C"),
           "aggregation": ("A+", "B-local", "C", "B-global", "A-wide"),
           "constraint": ("A+", "B-local", "C", "A+filter")}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def assert_frozen() -> str:
    want, got = HASH_FILE.read_text().split()[0], pilot.sha256(QUESTIONS)
    if want != got:
        raise SystemExit(f"questions.jsonl changed after freezing: {got} != {want}")
    return got


def visible_questions() -> list[dict]:
    assert_frozen()
    return [{k: q[k] for k in VISIBLE} for q in pilot.load_jsonl(QUESTIONS)]


def questions_of(method: str) -> list[dict]:
    return [q for q in visible_questions() if method in METHODS[q["type"]]]


# ---------------------------------------------------------------- storage: one line per finished question
def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def stored(path: Path) -> list[dict]:
    return pilot.load_jsonl(path) if path.exists() else []


def missing(path: Path, method: str) -> list[dict]:
    done = {r["qid"] for r in stored(path) if r["condition"] == method}
    return [q for q in questions_of(method) if q["id"] not in done]


def record_failure(method: str, qid: str, step: str, error: str, **extra) -> None:
    row = {"ts": now(), "condition": method, "qid": qid, "step": step, "error": error[:300], **extra}
    append(FAILURES, row)
    print(f"FAILED {method} {qid} {step}: {error[:300]}", flush=True)


# ---------------------------------------------------------------- tokens
def trace_size() -> int:
    return pilot.TRACE.stat().st_size if pilot.TRACE.exists() else 0


def trace_since(offset: int) -> list[dict]:
    """Complete trace rows written after a byte offset."""
    with pilot.TRACE.open("rb") as f:
        f.seek(offset)
        data = f.read()
    return [json.loads(line) for line in data[:data.rfind(b"\n") + 1].splitlines() if line.strip()]


def total_tokens() -> int:
    total = 0
    with pilot.TRACE.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                total += pilot.tokens(json.loads(line))
    return total


def guard(next_tokens: int, label: str) -> int:
    used = total_tokens()
    print(f"[cap] used {used:,} of {CAP_TOKENS:,}; {label} projected {next_tokens:,}", flush=True)
    if used + next_tokens > CAP_TOKENS:
        raise SystemExit(f"[cap] {label} would pass the cap; stopping")
    return used


@contextmanager
def one_step_at_a_time(label: str, projected: int, check: bool = True):
    """Tokens of the global engine are counted by position in the trace, so two steps must never overlap.
    Also records the projected and the measured tokens of the step."""
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "run.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("another step is running") from None
        before, started = guard(projected, label) if check else total_tokens(), now()
        try:
            yield
        finally:
            after = total_tokens()
            append(OUT / "steps.jsonl", {"step": label, "started": started, "finished": now(), "projected": projected,
                                         "measured": after - before, "total": after})
            print(f"[step] {label}: projected {projected:,}, measured {after - before:,}, total {after:,}", flush=True)
