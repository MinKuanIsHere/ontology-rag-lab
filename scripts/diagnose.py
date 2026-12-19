"""Mechanism diagnostics: why the graph conditions did not beat vector retrieval.

Outputs results/diagnostics.json. Inputs: results/raw.jsonl, work/retrieval/*.jsonl, work/kg/C.provenance.json, data/*.
Usage: python3 scripts/diagnose.py
"""
import json
import re
import statistics as st
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
CHUNK_LINE = re.compile(r"Chunk_(\d+): '")  # anywhere in the line: C + meta also has "Article -- hasChunk -- Chunk_n: '...'"
ENTITY = re.compile(r"-- CONTAINS_ENTITY -- (.*)\)$")


LINE_ID = re.compile(r"^\[([^\]]+)\] ", re.M)


def used_items(raw_row, ret_row):
    # build_context skips items that do not fit and continues, so "used" is not a prefix:
    # read the IDs of the lines that are actually in the context.
    ids = set(LINE_ID.findall(raw_row["context"]))
    used = [it for it in ret_row["items"] if it["id"] in ids]
    assert len(used) == raw_row["context_items_used"], (raw_row["condition"], raw_row["qid"])
    return used


def load(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def mean(xs):
    return round(st.mean(xs), 3) if xs else None


def main():
    qs = {q["id"]: q for q in load(STUDY / "data/dataset.jsonl")}
    nonnull = [q for q in qs.values() if q["type"] != "null"]
    arts = {a["doc_id"]: a for a in load(STUDY / "data/articles.jsonl")}
    chunk_ids = [c["chunk_id"] for c in load(STUDY / "data/chunks.jsonl")]
    raw = {(r["condition"], r["qid"]): r for r in load(STUDY / "results/raw.jsonl")}
    ret = {c: {r["qid"]: r for r in load(STUDY / f"work/retrieval/{c}.jsonl")}
           for c in ("A", "A+", "C", "C-free", "C+meta")}
    out = {}

    # 1. the questions name their sources
    named_any = [any(arts[e["doc_id"]]["source"].lower() in q["question"].lower() for e in q["evidence"]) for q in nonnull]
    named_all = [all(arts[e["doc_id"]]["source"].lower() in q["question"].lower() for e in q["evidence"]) for q in nonnull]
    out["questions"] = {"nonnull": len(nonnull), "name_any_gold_outlet": mean(named_any), "name_all_gold_outlets": mean(named_all)}

    # 2. context composition: what the 3,000 tokens are spent on

    comp = {}
    for c in ("C", "C-free", "C+meta"):
        d = {k: [] for k in ("chunk_text_char_share", "chunk_lines", "distinct_chunks", "duplicate_chunk_lines",
                             "gold_chunk_in_subgraph", "gold_chunk_in_context", "articles_in_context",
                             "chunk_nodes_among_top50", "context_chunks_in_A_top10", "lines_on_most_common_entity")}
        for q in nonnull:
            rec, gold = ret[c][q["id"]], set(q["gold_chunks"])
            used = used_items(raw[(c, q["id"])], rec)
            lines = [it["text"] for it in used]
            cl = [it for it in used if CHUNK_LINE.search(it["text"])]
            ids = [chunk_ids[int(CHUNK_LINE.search(it["text"]).group(1))] for it in cl]
            all_ids = {chunk_ids[int(m.group(1))] for it in rec["items"] if (m := CHUNK_LINE.search(it["text"]))}
            d["chunk_text_char_share"].append(sum(len(it["text"]) for it in cl) / max(1, sum(map(len, lines))))
            d["chunk_lines"].append(len(cl))
            d["distinct_chunks"].append(len(set(ids)))
            d["duplicate_chunk_lines"].append(len(ids) - len(set(ids)))
            d["gold_chunk_in_subgraph"].append(int(bool(gold & all_ids)))
            d["gold_chunk_in_context"].append(int(bool(gold & set(ids))))
            d["articles_in_context"].append(len({i.split("#")[0] for i in ids}))
            top = sorted(rec["subgraph"]["nodes"], key=lambda n: -n["sim"])[:50]
            d["chunk_nodes_among_top50"].append(sum(n["attr"].startswith("Chunk_") for n in top) / max(1, len(top)))
            if ids:
                d["context_chunks_in_A_top10"].append(len(set(ids) & set(ret["A"][q["id"]]["ranked_chunks"][:10])) / len(set(ids)))
            ents = [m.group(1) for it in cl if (m := ENTITY.search(it["text"]))]
            if ents:
                d["lines_on_most_common_entity"].append(Counter(ents).most_common(1)[0][1] / len(ents))
        comp[c] = {k: mean(v) for k, v in d.items()}
    for c in ("A", "A+"):
        ids = [[it["source_chunks"][0] for it in used_items(raw[(c, q["id"])], ret[c][q["id"]])] for q in nonnull]
        comp[c] = {"distinct_chunks": mean([len(set(x)) for x in ids]),
                   "gold_chunk_in_context": mean([int(bool(set(q["gold_chunks"]) & set(x))) for q, x in zip(nonnull, ids)]),
                   "articles_in_context": mean([len({i.split("#")[0] for i in x}) for x in ids])}
    out["context_composition"] = comp

    # 3. cross-article links in the C graph
    prov = json.loads((STUDY / "work/kg/C.provenance.json").read_text(encoding="utf-8"))
    docdeg = {k: len({chunk_ids[i].split("#")[0] for i in v}) for k, v in prov["nodes"].items()}
    out["graph_C"] = {"entity_nodes": len(docdeg),
                      "entities_in_2plus_articles": sum(1 for v in docdeg.values() if v >= 2),
                      "share_in_2plus_articles": round(sum(1 for v in docdeg.values() if v >= 2) / len(docdeg), 3),
                      "top_cross_article_entities": sorted(docdeg.items(), key=lambda x: -x[1])[:12]}

    # 4. multi-article evidence on inference + comparison questions
    multi = {}
    for c in ("A", "A+", "B", "C", "C-free", "C+meta"):
        rs = [raw[(c, q["id"])] for q in nonnull if q["type"] in ("inference", "comparison")]
        multi[c] = {"evidence_from_2plus_articles": mean([int(r["evidence_docs_reached"] >= 2) for r in rs]),
                    "articles_with_evidence_mean": mean([r["evidence_docs_reached"] for r in rs])}
    out["multi_article_evidence"] = multi

    (STUDY / "results/diagnostics.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
