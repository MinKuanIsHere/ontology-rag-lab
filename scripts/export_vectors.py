"""Vector-space data for the explorer: a 2-D PCA of the 813 chunk vectors stored in Qdrant, with the
80 question vectors projected onto the same axes.

Question vectors are embedded once through the gateway (phase "explorer", not part of any condition)
and cached in work/explorer/question_vectors.json. Output: work/explorer/space.json.

Usage (lab container): python3 scripts/export_vectors.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import common, config, llm  # noqa: E402

OUT_DIR = common.STUDY / "work/explorer"
COLLECTION = common.experiment()["design"]["qdrant_collection"]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    client = QdrantClient(url=config.load().get("QDRANT_URL", "http://qdrant:6333"))
    pts, offset = [], None
    while True:
        batch, offset = client.scroll(COLLECTION, limit=256, offset=offset, with_vectors=True, with_payload=["chunk_id"])
        pts += batch
        if offset is None:
            break
    pts.sort(key=lambda p: p.id)
    ids = [p.payload["chunk_id"] for p in pts]
    X = np.array([p.vector for p in pts], dtype=np.float64)

    qcache = OUT_DIR / "question_vectors.json"
    qs = common.dataset()
    if qcache.exists():
        qv = json.loads(qcache.read_text())
    else:
        qv = {}
        for q in qs:
            qv[q["id"]] = llm.embed([q["question"]], meta={"phase": "explorer", "qid": q["id"], "step": "embed_question"})[0]
        qcache.write_text(json.dumps(qv))
    Q = np.array([qv[q["id"]] for q in qs], dtype=np.float64)

    mu = X.mean(axis=0)
    _, s, vt = np.linalg.svd(X - mu, full_matrices=False)
    axes = vt[:2]
    explained = (s[:2] ** 2 / (s ** 2).sum()).round(4).tolist()
    xc, qc = (X - mu) @ axes.T, (Q - mu) @ axes.T
    out = {"method": "PCA on the 813 bge-m3 chunk vectors (Qdrant collection %s); questions projected" % COLLECTION,
           "explained_variance": explained,
           "chunks": [{"id": i, "x": round(float(a), 4), "y": round(float(b), 4)} for i, (a, b) in zip(ids, xc)],
           "questions": [{"id": q["id"], "x": round(float(a), 4), "y": round(float(b), 4)} for q, (a, b) in zip(qs, qc)]}
    (OUT_DIR / "space.json").write_text(json.dumps(out), encoding="utf-8")
    print({"chunks": len(ids), "questions": len(qs), "explained_variance": explained})


if __name__ == "__main__":
    main()
