"""Pipelines A (vector RAG) and A+ (vector RAG + rerank) on Qdrant.

Index: embed the study's shared chunks with bge-m3 (through the gateway) into the Qdrant collection
named by experiment.json design.qdrant_collection (cosine). Retrieval: exact search over all points.
A  = chunks in cosine order.
A+ = top-N candidates (experiment.json design.rerank_candidates) rescored by the reranker,
     followed by the remaining chunks in cosine order.

Usage (lab container): python3 scripts/run_vector.py [--qids q01,q07,q09] [--reindex]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from qdrant_client import QdrantClient, models  # noqa: E402

from src import common, config, llm  # noqa: E402

COLLECTION = common.experiment()["design"]["qdrant_collection"]


def build_index(client: QdrantClient, chunks: list[dict]) -> dict:
    t0 = time.perf_counter()
    vectors = []
    for i in range(0, len(chunks), 8):
        vectors += llm.embed([c["text"] for c in chunks[i:i + 8]],
                             meta={"phase": "index", "condition": "A", "step": "embed_chunks"})
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(COLLECTION, vectors_config=models.VectorParams(size=len(vectors[0]),
                                                                              distance=models.Distance.COSINE))
    client.upsert(COLLECTION, points=[models.PointStruct(id=c["index"], vector=v,
                                                         payload={"chunk_id": c["chunk_id"], "text": c["text"]})
                                      for c, v in zip(chunks, vectors)])
    return {"points": len(chunks), "dim": len(vectors[0]), "seconds": round(time.perf_counter() - t0, 3)}


def main() -> None:
    cfg = config.load()
    design = common.experiment()["design"]
    n_cand = int(design["rerank_candidates"])
    client = QdrantClient(url=cfg.get("QDRANT_URL", "http://qdrant:6333"))
    chunks = common.chunks()
    by_id = {c["chunk_id"]: c for c in chunks}

    if "--reindex" in sys.argv or not client.collection_exists(COLLECTION):
        print("index:", build_index(client, chunks))

    rows_a, rows_ap = [], []
    for q in common.select_questions(sys.argv):
        meta = {"phase": "query", "qid": q["id"]}
        sa = common.Steps()
        with sa.step("embed_query"):
            qvec = llm.embed([q["question"]], meta={**meta, "condition": "A", "step": "embed_query"})[0]
        with sa.step("qdrant_search", exact=True, limit=len(chunks)) as rec:
            hits = client.query_points(COLLECTION, query=qvec, limit=len(chunks),
                                       search_params=models.SearchParams(exact=True), with_payload=True).points
            rec["detail"]["top5"] = [(h.payload["chunk_id"], round(h.score, 4)) for h in hits[:5]]
        cos_order = [h.payload["chunk_id"] for h in hits]
        rows_a.append({"condition": "A", "qid": q["id"], "question": q["question"],
                       "ranked_chunks": cos_order, "rank_source": "score",
                       "scores": {h.payload["chunk_id"]: round(h.score, 5) for h in hits},
                       "items": [{"id": cid, "text": by_id[cid]["text"], "source_chunks": [cid]} for cid in cos_order],
                       "steps": sa.items})

        sp = common.Steps()
        sp.items.extend(sa.items)
        cand = cos_order[:n_cand]
        with sp.step("rerank", candidates=n_cand) as rec:
            scored = llm.rerank(q["question"], [by_id[c]["text"] for c in cand],
                                meta={**meta, "condition": "A+", "step": "rerank"})
            reranked = [cand[i] for i, _ in sorted(scored, key=lambda x: -x[1])]
            rec["detail"]["top5"] = [(cand[i], round(s, 4)) for i, s in sorted(scored, key=lambda x: -x[1])[:5]]
        order = reranked + cos_order[n_cand:]
        rows_ap.append({"condition": "A+", "qid": q["id"], "question": q["question"],
                        "ranked_chunks": order, "rank_source": "score",
                        "scores": {cand[i]: round(s, 5) for i, s in scored},
                        "items": [{"id": cid, "text": by_id[cid]["text"], "source_chunks": [cid]} for cid in order],
                        "steps": sp.items})
    print("wrote", common.write_retrieval("A", rows_a), common.write_retrieval("A+", rows_ap))


if __name__ == "__main__":
    main()
