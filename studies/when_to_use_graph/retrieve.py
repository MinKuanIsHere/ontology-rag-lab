"""Retrieval for the pilot, using the finished study's code unchanged on the copied indexes.

  lab container:       retrieve.py aplus     A+ (also A)      retrieve.py filter    A+filter, type 4 only
  graphrag container:  retrieve.py blocal    B-local
  kg container:        retrieve.py c         C (old and new questions in one run: every run re-embeds all graph nodes)

Each run also retrieves OLD_QIDS, three questions of the finished study, for the comparison in compare_old.py.
Records go to work/pilot/retrieval/, never to work/retrieval/.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402

from src import common  # noqa: E402

OLD_QIDS = ("m01", "m21", "m41")  # the first inference, comparison and temporal question
OUT_DIR = pilot.OUT / "retrieval"


def all_questions(_argv=None) -> list[dict]:
    old = {q["id"]: q for q in common.dataset()}
    return [old[i] for i in OLD_QIDS] + pilot.questions()


def aplus() -> None:
    from scripts import run_vector

    pilot.guard(200_000, "A+ retrieval")
    common.RETRIEVAL_DIR = OUT_DIR
    common.select_questions = all_questions
    client = run_vector.QdrantClient(url="http://qdrant:6333")
    n = client.count(run_vector.COLLECTION, exact=True).count
    print(f"collection {run_vector.COLLECTION}: {n} points")
    if n != 813:
        raise SystemExit("unexpected point count; not rebuilding")
    sys.argv = sys.argv[:1]  # run_vector reads argv; make sure it never sees --reindex
    run_vector.main()


def filtered() -> None:
    from scripts import run_vector
    from filters import allowed_docs, parse_filter, same_filter
    from src import llm

    pilot.guard(60_000, "A+filter retrieval")
    prompt = (pilot.HERE / "prompts/filter_v1.txt").read_text(encoding="utf-8")
    articles = common.load_jsonl(common.STUDY / "data/articles.jsonl")
    outlets = "\n".join(sorted({a["source"] for a in articles}))
    chunks = {c["chunk_id"]: c for c in common.chunks()}
    client = run_vector.QdrantClient(url="http://qdrant:6333")
    n_cand = int(common.experiment()["design"]["rerank_candidates"])
    rows, correct = [], 0
    for q in [q for q in pilot.questions() if q["type"] == "constraint"]:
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
        # an exact ranking of every point, cut to the allowed articles, equals a filtered exact search
        order = [h.payload["chunk_id"] for h in hits]
        if not fallback:
            order = [c for c in order if chunks[c]["doc_id"] in keep]
        cand = order[:n_cand]
        with steps.step("rerank", candidates=len(cand)):
            scored = llm.rerank(q["question"], [chunks[c]["text"] for c in cand], meta={**meta, "step": "rerank"})
        order = [cand[i] for i, _ in sorted(scored, key=lambda x: -x[1])] + order[n_cand:]
        ok = same_filter(q["constraint"], f)
        correct += ok
        print(q["id"], "filter", f, "expected", q["constraint"], "correct", ok, "articles", len(keep))
        rows.append({"condition": "A+filter", "qid": q["id"], "question": q["question"], "ranked_chunks": order,
                     "rank_source": "score", "filter": f, "filter_correct": ok, "filter_fallback": fallback,
                     "items": [{"id": c, "text": chunks[c]["text"], "source_chunks": [c]} for c in order],
                     "steps": steps.items})
    pilot.dump_jsonl(OUT_DIR / "A+filter.jsonl", rows)
    print(f"filter parsed correctly: {correct}/{len(rows)}")


def blocal() -> None:
    from adapters import run_graphrag

    pilot.guard(20_000, "B-local retrieval")
    rows = run_graphrag.retrieve(all_questions())
    pilot.dump_jsonl(OUT_DIR / "B-local.jsonl", [{**r, "condition": "B-local"} for r in rows])


def c_graph() -> None:
    from adapters import run_c

    pilot.guard(700_000, "C retrieval (embeds all graph nodes once)")
    pilot.dump_jsonl(OUT_DIR / "C.jsonl", run_c.retrieve("C", all_questions()))


if __name__ == "__main__":
    pilot.assert_frozen()
    t0 = time.perf_counter()
    {"aplus": aplus, "filter": filtered, "blocal": blocal, "c": c_graph}[sys.argv[1]]()
    print(f"done in {time.perf_counter() - t0:.0f} s; tokens so far {pilot.total_tokens():,}")
