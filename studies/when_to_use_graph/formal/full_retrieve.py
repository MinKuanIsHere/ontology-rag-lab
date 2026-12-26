"""Retrieval of the full run, with the finished study's code unchanged on the copied indexes.

  lab container:       full_retrieve.py aplus     A+ and A (cosine order of all chunks, used again by A-wide)
                       full_retrieve.py filter    A+filter, type 4
  graphrag container:  full_retrieve.py blocal    B-local
  kg container:        full_retrieve.py c         C

Every finished question is stored at once in work/pilot/full/retrieval/; a second start continues.
A, A+ and A+filter store the chunk order only: the text of an item is the chunk itself.
"""
import hashlib
import sys
import time
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_common as fc  # noqa: E402
import pilot  # noqa: E402

N_CHUNKS = 813
BLOCAL_BATCH = 20


def lean(row: dict) -> dict:
    return {k: v for k, v in row.items() if k != "items"}


def each(todo: list[dict], method: str, work) -> None:
    """One question at a time. A failed question is recorded and stays open for the next start."""
    failed = 0
    for i, q in enumerate(todo, 1):
        try:
            work(q)
        except (Exception, SystemExit) as e:  # run_c reports an inconsistent graph context with SystemExit
            failed += 1
            fc.record_failure(method, q["id"], "retrieval", f"{type(e).__name__}: {e}")
            if failed >= 5:
                raise SystemExit("5 questions failed; stopping") from e
        if i % 20 == 0 or i == len(todo):
            print(f"{method}: {i}/{len(todo)}", flush=True)


def check_collection(run_vector):
    client = run_vector.QdrantClient(url="http://qdrant:6333")
    n = client.count(run_vector.COLLECTION, exact=True).count
    if n != N_CHUNKS:
        raise SystemExit(f"unexpected point count {n}; not rebuilding")
    return client


def aplus() -> None:
    from scripts import run_vector
    from src import common

    check_collection(run_vector)
    sys.argv = sys.argv[:1]  # run_vector reads argv; it must never see --reindex
    common.write_retrieval = lambda cond, rows: [fc.append(fc.RETRIEVAL / f"{cond}.jsonl", lean(r)) for r in rows] and cond

    def work(q):
        common.select_questions = lambda _argv: [q]
        run_vector.main()

    todo = fc.missing(fc.RETRIEVAL / "A+.jsonl", "A+")
    with fc.one_step_at_a_time("A+ retrieval", len(todo) * 11_900):
        each(todo, "A+", work)


def filtered() -> None:
    from filters import allowed_docs, parse_filter
    from scripts import run_vector
    from src import common, llm

    client = check_collection(run_vector)
    prompt = (pilot.HERE / "prompts/filter_v1.txt").read_text(encoding="utf-8")
    articles = common.load_jsonl(common.STUDY / "data/articles.jsonl")
    outlets = "\n".join(sorted({a["source"] for a in articles}))
    chunks = {c["chunk_id"]: c for c in common.chunks()}
    n_cand = int(common.experiment()["design"]["rerank_candidates"])

    def work(q):
        """The pilot's steps (retrieve.filtered), without its comparison with the expected filter:
        that needs an answer field, so it is made when the report is written."""
        meta = {"phase": "query", "condition": "A+filter", "qid": q["id"]}
        steps = common.Steps()
        with steps.step("parse_filter") as rec:
            reply = llm.chat("gen", [{"role": "user", "content": prompt.format(outlets=outlets, question=q["question"])}],
                             meta={**meta, "step": "parse_filter"}, max_tokens=4096)["text"]
            f = parse_filter(reply)
            keep = allowed_docs(f, articles) if f else set()
            fallback = not keep  # unreadable or empty filter: search everything
            rec["detail"].update({"reply": reply, "filter": f, "articles_kept": len(keep), "fallback": fallback})
        with steps.step("embed_query"):
            qvec = llm.embed([q["question"]], meta={**meta, "step": "embed_query"})[0]
        with steps.step("qdrant_search", exact=True):
            hits = client.query_points(run_vector.COLLECTION, query=qvec, limit=len(chunks),
                                       search_params=run_vector.models.SearchParams(exact=True), with_payload=True).points
        order = [h.payload["chunk_id"] for h in hits]
        if not fallback:
            order = [c for c in order if chunks[c]["doc_id"] in keep]
        cand = order[:n_cand]
        with steps.step("rerank", candidates=len(cand)):
            scored = llm.rerank(q["question"], [chunks[c]["text"] for c in cand], meta={**meta, "step": "rerank"})
        order = [cand[i] for i, _ in sorted(scored, key=lambda x: -x[1])] + order[n_cand:]
        fc.append(fc.RETRIEVAL / "A+filter.jsonl",
                  {"condition": "A+filter", "qid": q["id"], "question": q["question"], "ranked_chunks": order,
                   "rank_source": "score", "filter": f, "filter_fallback": fallback, "articles_kept": len(keep),
                   "steps": steps.items})

    todo = fc.missing(fc.RETRIEVAL / "A+filter.jsonl", "A+filter")
    with fc.one_step_at_a_time("A+filter retrieval", len(todo) * 11_000):
        each(todo, "A+filter", work)


def blocal() -> None:
    from adapters import run_graphrag

    todo = fc.missing(fc.RETRIEVAL / "B-local.jsonl", "B-local")
    with fc.one_step_at_a_time("B-local retrieval", len(todo) * 60):
        for i in range(0, len(todo), BLOCAL_BATCH):  # the library tables are read again for every batch
            for r in run_graphrag.retrieve(todo[i:i + BLOCAL_BATCH]):
                fc.append(fc.RETRIEVAL / "B-local.jsonl", {**r, "condition": "B-local"})
            print(f"B-local: {min(i + BLOCAL_BATCH, len(todo))}/{len(todo)}", flush=True)


def caching_encoder(base, folder: Path, tries: int = 4):
    """The study's encoder with two additions: a failed call is tried again, and the vectors of the graph
    nodes are kept on disk batch by batch, so that the 17,420 nodes are paid for once."""
    import numpy as np

    class Encoder(base):
        def _embed(self, texts):
            part = None
            if self.meta["step"] == "embed_nodes":
                key = hashlib.sha256("\x00".join(texts).encode()).hexdigest()[:24]
                part = folder / f"{key}.npy"
                if part.exists():
                    return np.load(part).tolist()
            for attempt in range(tries):
                try:
                    vecs = super()._embed(texts)
                    break
                except OSError:  # urllib and socket errors
                    if attempt == tries - 1:
                        raise
                    time.sleep(2 ** attempt)
            if part:
                folder.mkdir(parents=True, exist_ok=True)
                tmp = part.with_suffix(".tmp.npy")
                np.save(tmp, np.asarray(vecs, dtype=np.float64))
                tmp.rename(part)
            return vecs

    return Encoder


def c_graph() -> None:
    from adapters import run_c

    folder = fc.OUT / "node_vectors"
    run_c.ApiEncoder = caching_encoder(run_c.ApiEncoder, folder)
    run_c.gr.load_graph = lru_cache(maxsize=1)(run_c.gr.load_graph)  # read-only in run_c.retrieve
    todo = fc.missing(fc.RETRIEVAL / "C.jsonl", "C")
    parts = len(list(folder.glob("*.npy"))) if folder.exists() else 0
    nodes = max(0, 273 - parts) * 2_317  # 632,278 tokens in 273 calls

    def work(q):
        fc.append(fc.RETRIEVAL / "C.jsonl", run_c.retrieve("C", [q])[0])

    with fc.one_step_at_a_time("C retrieval", nodes + len(todo) * 60):
        each(todo, "C", work)


if __name__ == "__main__":
    fc.assert_frozen()
    {"aplus": aplus, "filter": filtered, "blocal": blocal, "c": c_graph}[sys.argv[1]]()
