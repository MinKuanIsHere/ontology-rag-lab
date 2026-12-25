"""Shared pieces of the pilot: paths, the frozen questions, chunk mapping, list scoring, trace totals.

Standard library only, so it runs in every container and on the host.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
QUESTIONS = HERE / "questions.jsonl"
HASH_FILE = HERE / "questions.sha256"
OUT = ROOT / "work/pilot"
TRACE = OUT / "traces.jsonl"
CAP_TOKENS = 3_000_000
TYPES = ("direct_lookup", "hidden_link", "aggregation", "constraint")
LIST_THRESHOLD = 0.8


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def dump_jsonl(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def squash(s: str) -> str:
    """Same whitespace-insensitive form as scripts/answer_and_score.py."""
    return "".join(s.split())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_frozen() -> str:
    """Every step that runs a method calls this first: the questions must equal the recorded hash."""
    if not HASH_FILE.exists():
        raise SystemExit("questions are not frozen: no questions.sha256")
    want, got = HASH_FILE.read_text().split()[0], sha256(QUESTIONS)
    if want != got:
        raise SystemExit(f"questions.jsonl changed after freezing: {got} != {want}")
    return got


def chunks_with_fact(fact: str, doc_id: str, chunks: list[dict]) -> list[str]:
    return [c["chunk_id"] for c in chunks if c["doc_id"] == doc_id and squash(fact) in squash(c["text"])]


def questions() -> list[dict]:
    """Questions in the shape scripts/answer_and_score.py expects, with gold chunks filled in."""
    chunks = load_jsonl(ROOT / "data/chunks.jsonl")
    rows = load_jsonl(QUESTIONS)
    for q in rows:
        for e in q["evidence"]:
            e["chunk_ids"] = chunks_with_fact(e["fact"], e["doc_id"], chunks)
        q["gold_chunks"] = sorted({c for e in q["evidence"] for c in e["chunk_ids"]})
    return rows


# ---------------------------------------------------------------- list scoring (type 3)
def norm_words(s: str) -> str:
    """Lowercase; anything but letters and digits becomes one space."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def split_items(answer_line: str) -> list[str]:
    """Items are separated by ';' (the format the prompt asks for). If there is no ';', commas
    outside brackets separate. Markdown, numbering and a trailing full stop are removed."""
    line = answer_line.replace("**", "").strip()
    parts = line.split(";") if ";" in line else re.split(r",(?![^(]*\))", line)
    out = []
    for p in parts:
        p = re.sub(r"^\s*(?:and\s+|\d+[.)]\s*|[-*]\s*)", "", p).strip().rstrip(".").strip()
        if p and norm_words(p) and norm_words(p) != "insufficient information":
            out.append(p)
    return out


def score_list(answer_line: str, gold_items: list[dict]) -> dict:
    """Name-matching rule (fixed before scoring): an item matches a gold name when one of the gold
    name's aliases occurs in the item as whole words, after norm_words(). Each gold name counts once;
    a second item for a gold name already found is a duplicate and is ignored; an item that matches no
    gold name is wrong. Precision = names found / (names found + wrong items); recall = names found /
    gold names. Correct when both are at least LIST_THRESHOLD."""
    found, wrong = [], []
    for item in split_items(answer_line):
        padded = f" {norm_words(item)} "
        hits = [g["name"] for g in gold_items if any(f" {norm_words(a)} " in padded for a in g["aliases"])]
        if not hits:
            wrong.append(item)
        for h in hits:
            if h not in found:
                found.append(h)
    listed = len(found) + len(wrong)
    precision = len(found) / listed if listed else 0.0
    recall = len(found) / len(gold_items)
    return {"list_found": found, "list_wrong": wrong, "precision": round(precision, 3), "recall": round(recall, 3),
            "strict": int(precision >= LIST_THRESHOLD and recall >= LIST_THRESHOLD)}


# ---------------------------------------------------------------- token accounting
def trace_rows(path: Path = TRACE) -> list[dict]:
    return load_jsonl(path) if path.exists() else []


def tokens(row: dict) -> int:
    return (row.get("prompt_tokens") or 0) + (row.get("completion_tokens") or 0)


def usage_table(rows: list[dict]) -> dict:
    out: dict = defaultdict(lambda: {"calls": 0, "failed": 0, "prompt": 0, "completion": 0, "seconds": 0.0})
    for r in rows:
        t = out[(r.get("condition") or "-", r.get("step") or r.get("model_alias") or "-")]
        t["calls"] += 1
        t["failed"] += 0 if r["ok"] else 1
        t["prompt"] += r.get("prompt_tokens") or 0
        t["completion"] += r.get("completion_tokens") or 0
        t["seconds"] += r.get("latency_s") or 0
    return dict(out)


def total_tokens() -> int:
    return sum(tokens(r) for r in trace_rows())


def guard(next_step_tokens: int, label: str) -> None:
    used = total_tokens()
    print(f"[cap] used {used:,} of {CAP_TOKENS:,}; {label} projected {next_step_tokens:,}", flush=True)
    if used + next_step_tokens > CAP_TOKENS:
        raise SystemExit(f"[cap] {label} would exceed the pilot cap; stopping")


if __name__ == "__main__":
    for (cond, step), t in sorted(usage_table(trace_rows()).items()):
        print(f"{cond:<12}{step:<22}calls {t['calls']:>5} failed {t['failed']:>3} prompt {t['prompt']:>9,} "
              f"completion {t['completion']:>8,} seconds {t['seconds']:>8.1f}")
    print(f"total {total_tokens():,} of {CAP_TOKENS:,}")
