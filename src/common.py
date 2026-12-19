"""Shared data access and the retrieval-record format used by every pipeline.

Each pipeline writes work/retrieval/<condition>.jsonl, one line per question:
  {"condition", "qid", "question",
   "ranked_chunks": [chunk IDs, best first],      # for Hit@k / MRR
   "rank_source": "score" | "derived",
   "items": [{"id", "text", "source_chunks": [...]}],   # context items in the pipeline's own order
   "steps": [{"name", "duration_s", "detail"}]}         # non-model steps timed by the harness
Model calls are logged separately by the gateway (results/traces.jsonl).
"""
from __future__ import annotations

import json
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDY = ROOT  # data/, work/, results/ and experiment.json live at the repository root
RETRIEVAL_DIR = STUDY / "work/retrieval"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def chunks() -> list[dict]:
    return load_jsonl(STUDY / "data/chunks.jsonl")


def dataset() -> list[dict]:
    return load_jsonl(STUDY / "data/dataset.jsonl")


def experiment() -> dict:
    return json.loads((STUDY / "experiment.json").read_text(encoding="utf-8"))


def select_questions(argv: list[str]) -> list[dict]:
    """--qids q01,q07 selects questions; default all 20."""
    data = dataset()
    for i, a in enumerate(argv):
        if a == "--qids" and i + 1 < len(argv):
            wanted = argv[i + 1].split(",")
            return [d for d in data if d["id"] in wanted]
    return data


class Steps:
    """Collects timed non-model steps for one question."""

    def __init__(self):
        self.items: list[dict] = []

    @contextmanager
    def step(self, name: str, **detail):
        t0 = time.perf_counter()
        rec = {"name": name, "detail": detail}
        try:
            yield rec
        finally:
            rec["duration_s"] = round(time.perf_counter() - t0, 4)
            self.items.append(rec)


def dedupe(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def write_retrieval(condition: str, rows: list[dict]) -> Path:
    RETRIEVAL_DIR.mkdir(parents=True, exist_ok=True)
    path = RETRIEVAL_DIR / f"{condition}.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path
