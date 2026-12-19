"""Pipeline C (ontology KG + chunk) and its ablations C-free and C-nochunk, using the authors'
code (tiagocrz/KGs_for_Vertical_AI @ a1d324d, in /opt/kgs) without editing it.

Run-time replacements (README 4.3): the module LLM `gpt41_nano` -> gateway alias; `chunk_document`
-> the shared 44 chunks; `build_embeddings` in g_retriever -> bge-m3 through the gateway (node
vectors cached per graph; same values). The two merge functions are wrapped only to keep a copy
of the per-chunk extraction, which gives entity -> chunk provenance and lets C-nochunk reuse C's
extraction.

Retrieval follows g_retriever.retrieve() step by step with the authors' functions (top-50 nodes ->
prizes -> PCST -> textualize_subgraph -> format_graph_context) so that the intermediate results
can be logged. Our additions: each context line gets an ID for citation, and lines are ordered by
the best query similarity of their two end nodes, which only matters for the 1,000-token cap.
Derived chunk ranking (for Hit@k / MRR): a chunk's score is the sum of the query similarities of
all selected subgraph nodes that link to it (its own chunk node, and entities extracted from it).
A hub entity adds the same amount to every chunk it appears in, so it does not decide the order.

Usage (kg container):
  python3 adapters/run_c.py build [C C-free]          # extract graphs (LLM), save CSVs + provenance
  python3 adapters/run_c.py retrieve [--qids ...]      # C, C-free, C-nochunk retrieval records
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.append("/opt/kgs")

import numpy as np  # noqa: E402
from langchain_core.documents import Document  # noqa: E402

from adapters.openai_compat import ApiEncoder, chat_model  # noqa: E402
from src import common  # noqa: E402

KG_DIR = common.STUDY / "work/kg"
SRC_TXT = common.STUDY / "data/chunks.jsonl"  # must exist for abuild_kg's input check; the shared chunks replace its content
ONTOLOGY = common.STUDY / "data/ontology_clean.ttl"
TOPK = int(common.experiment()["design"].get("c_seed_nodes_topk", 50))
CHUNK_RE = re.compile(r"^Chunk_(\d+):")
VARIANTS = {"C": {"alias": "extract-c", "ontology": ONTOLOGY}, "C-free": {"alias": "extract-cfree", "ontology": None}}


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bk = _load("kgs_build_kg", "/opt/kgs/src/build_kg.py")
gr = _load("kgs_g_retriever", "/opt/kgs/src/g_retriever.py")
CHUNKS = common.chunks()
# Pilot mode: C_PILOT_CHUNKS="d001#0,d002#1" builds only those chunks into work/kg_pilot/ (never work/kg/).
PILOT = [c for c in os.environ.get("C_PILOT_CHUNKS", "").split(",") if c]
if PILOT:
    CHUNKS = [c for c in CHUNKS if c["chunk_id"] in PILOT]
    assert len(CHUNKS) == len(PILOT), "unknown chunk id in C_PILOT_CHUNKS"
    KG_DIR = common.STUDY / "work/kg_pilot"
CHUNK_ID = [c["chunk_id"] for c in CHUNKS]
_captured: list = []
_failed: list = []
EXTRACT_CONCURRENCY = int(os.environ.get("C_EXTRACT_CONCURRENCY", "12"))


async def _bounded_aconvert(self, documents, config=None):
    """Same per-document calls as LLMGraphTransformer.aconvert_to_graph_documents, but at most
    EXTRACT_CONCURRENCY at a time (the original gathers every chunk at once, which overloaded the
    API with 813 chunks). A chunk that still fails after 3 attempts yields an empty graph and is
    recorded in the build stats."""
    from langchain_community.graphs.graph_document import GraphDocument

    sem = asyncio.Semaphore(EXTRACT_CONCURRENCY)

    async def one(i, doc):
        async with sem:
            last = None
            for _ in range(3):
                try:
                    return await self.aprocess_response(doc, config)
                except Exception as e:  # recorded below; the chunk is retried, then left empty
                    last = e
            _failed.append({"chunk": CHUNK_ID[i], "error": f"{type(last).__name__}: {str(last)[:200]}"})
            return GraphDocument(nodes=[], relationships=[], source=doc)

    return await asyncio.gather(*(one(i, d) for i, d in enumerate(documents)))


from langchain_experimental.graph_transformers import LLMGraphTransformer  # noqa: E402

LLMGraphTransformer.aconvert_to_graph_documents = _bounded_aconvert


def _shared_chunks(document, chunk_size=None, chunk_overlap=None):
    return [Document(page_content=c["text"], metadata={"chunk_id": c["chunk_id"]}) for c in CHUNKS]


def _capture(fn):
    def wrapper(graph_documents):
        _captured.clear()
        _captured.extend(graph_documents)
        return fn(graph_documents)
    return wrapper


_orig_merge_with_chunks = bk.merge_graph_documents_with_chunks
_orig_merge = bk.merge_graph_documents
bk.chunk_document = _shared_chunks
bk.merge_graph_documents_with_chunks = _capture(_orig_merge_with_chunks)
bk.merge_graph_documents = _capture(_orig_merge)


def provenance(per_chunk_docs) -> dict:
    nodes, rels = defaultdict(set), defaultdict(set)
    for i, doc in enumerate(per_chunk_docs):
        for n in doc.nodes:
            nodes[n.id].add(i)
        for r in doc.relationships:
            rels[f"{r.source.id}\t{r.type}\t{r.target.id}"].add(i)
    return {"nodes": {k: sorted(v) for k, v in nodes.items()}, "rels": {k: sorted(v) for k, v in rels.items()},
            "per_chunk": [{"chunk": CHUNK_ID[i], "nodes": len(d.nodes), "rels": len(d.relationships)}
                          for i, d in enumerate(per_chunk_docs)]}


def build(variant: str) -> dict:
    spec = VARIANTS[variant]
    bk.gpt41_nano = chat_model(spec["alias"], max_tokens=16384)
    _failed.clear()
    KG_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())  # lets cost analysis skip earlier (pilot) calls
    merged = asyncio.run(bk.abuild_kg(input_path=str(SRC_TXT),
                                      ontology_path=str(spec["ontology"]) if spec["ontology"] else None,
                                      include_chunks=True, visualize=False))
    seconds = time.perf_counter() - t0
    per_chunk = list(_captured)
    bk.save_graph_to_csv(merged, output_file=str(KG_DIR / f"{variant}.csv"))
    prov = provenance(per_chunk)
    stats = {"variant": variant, "seconds": round(seconds, 1), "started_utc": started, "chunks": len(per_chunk),
             "nodes": len(merged[0].nodes), "relationships": len(merged[0].relationships),
             "empty_chunks": sum(1 for p in prov["per_chunk"] if p["nodes"] == 0),
             "failed_chunks": list(_failed), "extract_concurrency": EXTRACT_CONCURRENCY}
    if variant == "C":
        nochunk = _orig_merge(per_chunk)
        bk.save_graph_to_csv(nochunk, output_file=str(KG_DIR / "C-nochunk.csv"))
        (KG_DIR / "C-nochunk.provenance.json").write_text(json.dumps(prov, ensure_ascii=False), encoding="utf-8")
        stats["nochunk_nodes"] = len(nochunk[0].nodes)
    (KG_DIR / f"{variant}.provenance.json").write_text(json.dumps(prov, ensure_ascii=False), encoding="utf-8")
    (KG_DIR / f"{variant}.stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def build_meta() -> dict:
    """C + meta: C's graph plus Article / Outlet / Date / Category nodes and typed edges
    (publishedBy, publishedOn, inCategory, hasChunk), built from data/articles.jsonl, no LLM."""
    import csv

    articles = {a["doc_id"]: a for a in common.load_jsonl(common.STUDY / "data/articles.jsonl")}
    nodes, edges = gr.read_kg_csv(str(KG_DIR / "C.csv"))
    prov = json.loads((KG_DIR / "C.provenance.json").read_text(encoding="utf-8"))
    chunk_node = {}
    for _, r in nodes.iterrows():
        m = CHUNK_RE.match(str(r["node_attr"]))
        if m:
            chunk_node[int(m.group(1))] = int(r["node_id"])
    next_id = int(nodes["node_id"].max()) + 1
    new_nodes, new_edges, ids = [], [], {}

    def node(attr: str, ntype: str) -> int:
        nonlocal next_id
        key = (attr, ntype)
        if key not in ids:
            ids[key] = next_id
            new_nodes.append((next_id, attr, ntype))
            next_id += 1
        return ids[key]

    def add_prov(attr: str, idx: list[int]) -> None:
        prov["nodes"][attr] = sorted(set(prov["nodes"].get(attr, [])) | set(idx))

    by_doc = defaultdict(list)
    for i, c in enumerate(CHUNKS):
        by_doc[c["doc_id"]].append(i)
    for doc, a in articles.items():
        idx = by_doc[doc]
        art = node("Article: " + a["title"].replace('"', "'"), "Article")
        out = node(a["source"], "Outlet")
        day = node(a["published_at"][:10], "Date")
        cat = node(a["category"], "Category")
        for attr in ("Article: " + a["title"].replace('"', "'"), a["source"], a["published_at"][:10], a["category"]):
            add_prov(attr, idx)
        new_edges += [(art, "publishedBy", out), (art, "publishedOn", day), (art, "inCategory", cat)]
        for rel, target_attr in (("publishedBy", a["source"]), ("publishedOn", a["published_at"][:10]),
                                 ("inCategory", a["category"])):
            key = f"Article: {a['title'].replace(chr(34), chr(39))}\t{rel}\t{target_attr}"
            prov["rels"][key] = sorted(set(prov["rels"].get(key, [])) | set(idx))
        new_edges += [(art, "hasChunk", chunk_node[i]) for i in idx if i in chunk_node]
    path = KG_DIR / "C+meta.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n")
        f.write("node_id,node_attr,node_type\n")
        for _, r in nodes.iterrows():
            w.writerow([int(r["node_id"]), str(r["node_attr"]), str(r["node_type"])])
        for nid, attr, ntype in new_nodes:
            w.writerow([nid, attr, ntype])
        f.write("\nsrc,edge_attr,dst,is_chunk_relation\n")
        for _, r in edges.iterrows():
            w.writerow([int(r["src"]), str(r["edge_attr"]), int(r["dst"]), int(r["is_chunk_relation"])])
        for s, rel, d in new_edges:
            w.writerow([s, rel, d, 1 if rel == "hasChunk" else 0])
    (KG_DIR / "C+meta.provenance.json").write_text(json.dumps(prov, ensure_ascii=False), encoding="utf-8")
    stats = {"variant": "C+meta", "added_nodes": len(new_nodes), "added_edges": len(new_edges),
             "nodes": len(nodes) + len(new_nodes), "edges": len(edges) + len(new_edges)}
    (KG_DIR / "C+meta.stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def node_chunks(attr: str, prov: dict) -> list[str]:
    m = CHUNK_RE.match(attr)
    if m:
        return [CHUNK_ID[int(m.group(1))]]
    return [CHUNK_ID[i] for i in prov["nodes"].get(attr, [])]


def retrieve(variant: str, questions: list[dict]) -> list[dict]:
    csv = KG_DIR / f"{variant}.csv"
    prov = json.loads((KG_DIR / f"{variant}.provenance.json").read_text(encoding="utf-8"))
    data, nodes, edges = gr.load_graph(str(csv))
    attrs = nodes["node_attr"].astype(str).tolist()
    enc_index = ApiEncoder(meta={"phase": "index", "condition": variant, "step": "embed_nodes"})
    t0 = time.perf_counter()
    node_emb = enc_index.encode(attrs, normalize_embeddings=True, convert_to_numpy=True)
    embed_nodes_s = time.perf_counter() - t0
    rows = []
    for q in questions:
        steps = common.Steps()
        steps.items.append({"name": "embed_nodes (cached per graph)", "duration_s": round(embed_nodes_s, 4),
                            "detail": {"nodes": len(attrs)}})
        enc = ApiEncoder(meta={"phase": "query", "condition": variant, "qid": q["id"], "step": "embed_query"})
        with steps.step("embed_query"):
            q_vec = enc.encode([q["question"]], normalize_embeddings=True, convert_to_numpy=True)[0]
        with steps.step("top50_nodes") as rec:
            node_topk, sims = gr.cosine_topk(node_emb, q_vec, TOPK)
            rec["detail"]["top5"] = [(attrs[i][:60], round(float(sims[i]), 4)) for i in node_topk[:5]]
        with steps.step("pcst") as rec:
            und, costs = gr.build_undirected_edges(data.edge_index.numpy())
            costs = np.full_like(costs, 1.0, dtype=np.float64)
            prizes = gr.make_prizes(data.num_nodes, node_topk, sims, 1.0)
            sel_nodes, sel_edges = gr.pcst(und, prizes, costs, root=-1, num_clusters=1, pruning="strong")
            rec["detail"].update({"selected_nodes": int(len(sel_nodes)), "selected_edges": int(len(sel_edges))})
        with steps.step("textualize"):
            ctx = gr.textualize_subgraph(nodes, edges, sel_nodes, sel_edges, und)
            lines = gr.format_graph_context(ctx).split("\n") if "EDGES:\n" in ctx else []
            lines = [l for l in lines if l.strip()]
        sel = set(tuple(und[e]) for e in sel_edges.tolist())
        edge_rows = [(int(r["src_idx"]), str(r["edge_attr"]), int(r["dst_idx"])) for _, r in edges.iterrows()
                     if (min(int(r["src_idx"]), int(r["dst_idx"])), max(int(r["src_idx"]), int(r["dst_idx"]))) in sel]
        if len(edge_rows) != len(lines):
            raise SystemExit(f"{variant} {q['id']}: {len(edge_rows)} edges vs {len(lines)} context lines")
        items = []
        for k, ((u, rel, v), line) in enumerate(zip(edge_rows, lines)):
            if rel == "CONTAINS_ENTITY":
                src = node_chunks(attrs[u], prov)
            else:
                src = [CHUNK_ID[i] for i in prov["rels"].get(f"{attrs[u]}\t{rel}\t{attrs[v]}", [])]
                src = src or common.dedupe(node_chunks(attrs[u], prov) + node_chunks(attrs[v], prov))
            items.append({"id": f"e{k + 1}", "text": line, "source_chunks": src,
                          "_rel": max(float(sims[u]), float(sims[v]))})
        items.sort(key=lambda it: -it.pop("_rel"))
        ranked_nodes = sorted((int(n) for n in sel_nodes), key=lambda n: -float(sims[n]))
        chunk_score: dict[str, float] = defaultdict(float)
        for n in ranked_nodes:
            for c in node_chunks(attrs[n], prov):
                chunk_score[c] += float(sims[n])
        order = {c: i for i, c in enumerate(CHUNK_ID)}
        ranked = sorted(chunk_score, key=lambda c: (-chunk_score[c], order[c]))
        rows.append({"condition": variant, "qid": q["id"], "question": q["question"], "ranked_chunks": ranked,
                     "rank_source": "derived", "items": items, "steps": steps.items,
                     "subgraph": {"nodes": [{"attr": attrs[n][:200], "type": str(nodes.loc[n, "node_type"]),
                                             "sim": round(float(sims[n]), 4)} for n in ranked_nodes],
                                  "edges": [[u, rel, v] for u, rel, v in edge_rows]}})
    return rows


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "build":
        for v in [a for a in sys.argv[2:] if a in VARIANTS] or list(VARIANTS):
            print("build:", build(v), flush=True)
        if "C+meta" in sys.argv[2:]:
            print("build:", build_meta(), flush=True)
    elif cmd == "retrieve":
        qs = common.select_questions(sys.argv)
        variants = [a for a in sys.argv[2:] if a in ("C", "C-free", "C-nochunk", "C+meta")]
        for v in variants or [v for v in ("C", "C-free", "C-nochunk", "C+meta") if (KG_DIR / f"{v}.csv").exists()]:
            print("wrote", common.write_retrieval(v, retrieve(v, qs)), flush=True)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
