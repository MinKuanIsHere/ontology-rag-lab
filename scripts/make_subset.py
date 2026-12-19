"""Build and freeze the study subset from MultiHop-RAG (README 4.2).

Steps (seed from experiment.json):
  1. questions: N per type, sampled from MultiHopRAG.json; IDs m01..m80
  2. articles: every evidence article of the sampled questions + distractors to the total; IDs d000..
     ordered by (published date, url)
  3. chunks: article body split into chunk_tokens / chunk_overlap (tiktoken), each prefixed with the
     metadata header; IDs <doc>#<k>
  4. gold: each evidence fact -> chunks of its article whose text contains the fact (whitespace
     removed, as in the official evaluation); a fact split across a boundary -> chunks containing
     its first or its second half
  5. ontology sample: articles for the ontology learner, stratified by category
  6. hashes of every output in data/subset.sha256 (gate `subset_frozen`); gate `gold_mapped`

Usage (lab container, from the repository root):
  python3 scripts/make_subset.py
"""
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import tiktoken

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "data/source/multihop-rag"
DATA = STUDY / "data"
EXP = json.loads((STUDY / "experiment.json").read_text(encoding="utf-8"))
D = EXP["design"]
ENC = tiktoken.get_encoding("cl100k_base")


def norm(s: str) -> str:
    return "".join(s.split())


def header(a: dict) -> str:
    return D["metadata_header"].format(source=a["source"], published_date=a["published_at"][:10],
                                       category=a["category"], title=a["title"])


def main() -> None:
    if (DATA / "subset.sha256").exists() and "--force" not in sys.argv:
        raise SystemExit("subset already frozen (data/subset.sha256 exists)")
    rng = random.Random(EXP["seed"])
    queries = json.loads((SRC / "MultiHopRAG.json").read_text(encoding="utf-8"))
    corpus = json.loads((SRC / "corpus.json").read_text(encoding="utf-8"))
    by_url = {a["url"]: a for a in corpus}

    picked = []
    for qtype in D["question_types"]:
        pool = [q for q in queries if q["question_type"] == qtype]
        picked += rng.sample(pool, D["questions_per_type"])

    evidence_urls = sorted({e["url"] for q in picked for e in q["evidence_list"]})
    missing = [u for u in evidence_urls if u not in by_url]
    if missing:
        raise SystemExit(f"{len(missing)} evidence URLs not in corpus")
    rest = sorted(u for u in by_url if u not in set(evidence_urls))
    distractors = rng.sample(rest, D["articles_total"] - len(evidence_urls))
    urls = sorted(evidence_urls + distractors, key=lambda u: (by_url[u]["published_at"], u))
    doc_id = {u: f"d{i:03d}" for i, u in enumerate(urls)}

    articles, chunks = [], []
    step = D["chunk_tokens"] - D["chunk_overlap"]
    for u in urls:
        a = by_url[u]
        articles.append({"doc_id": doc_id[u], "title": a["title"], "author": a["author"], "source": a["source"],
                         "published_at": a["published_at"], "category": a["category"], "url": u,
                         "evidence": u in evidence_urls, "body_tokens": len(ENC.encode(a["body"]))})
        toks = ENC.encode(a["body"])
        for k, start in enumerate(range(0, max(len(toks), 1), step)):
            body = ENC.decode(toks[start:start + D["chunk_tokens"]])
            chunks.append({"chunk_id": f"{doc_id[u]}#{k}", "index": len(chunks), "doc_id": doc_id[u],
                           "header": header(a), "body": body, "text": header(a) + "\n" + body,
                           "n_tokens": len(ENC.encode(header(a) + "\n" + body))})
            if start + D["chunk_tokens"] >= len(toks):
                break
    chunks_by_doc = defaultdict(list)
    for c in chunks:
        chunks_by_doc[c["doc_id"]].append(c)

    dataset, unmapped = [], []
    for i, q in enumerate(picked, start=1):
        ev = []
        for e in q["evidence_list"]:
            f = norm(e["fact"])
            cands = chunks_by_doc[doc_id[e["url"]]]
            hit = [c["chunk_id"] for c in cands if f in norm(c["body"])]
            how = "whole"
            if not hit and len(f) >= 40:
                h1, h2 = f[: len(f) // 2], f[len(f) // 2:]
                hit = [c["chunk_id"] for c in cands if h1 in norm(c["body"]) or h2 in norm(c["body"])]
                how = "split"
            if not hit:
                unmapped.append((f"m{i:02d}", e["fact"][:80]))
                how = "unmapped"
            ev.append({"fact": e["fact"], "doc_id": doc_id[e["url"]], "source": e["source"],
                       "published_at": e["published_at"], "chunk_ids": hit, "match": how})
        dataset.append({"id": f"m{i:02d}", "type": q["question_type"].replace("_query", ""),
                        "question": q["query"], "answer": q["answer"], "evidence": ev,
                        "gold_chunks": sorted({c for x in ev for c in x["chunk_ids"]}),
                        "evidence_docs": sorted({x["doc_id"] for x in ev}), "expected": 1})

    by_cat = defaultdict(list)
    for a in articles:
        by_cat[a["category"]].append(a["doc_id"])
    n = D["ontology_sample_articles"]
    quota = {c: max(1, round(n * len(v) / len(articles))) for c, v in by_cat.items()}
    while sum(quota.values()) > n:
        quota[max(quota, key=quota.get)] -= 1
    while sum(quota.values()) < n:
        quota[max(by_cat, key=lambda c: len(by_cat[c]) - quota[c])] += 1
    onto_sample = sorted(d for c, v in sorted(by_cat.items()) for d in rng.sample(sorted(v), quota[c]))

    DATA.mkdir(parents=True, exist_ok=True)
    outs = {"dataset.jsonl": dataset, "articles.jsonl": articles, "chunks.jsonl": chunks}
    for name, rows in outs.items():
        (DATA / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (DATA / "ontology_sample.json").write_text(json.dumps({"doc_ids": onto_sample, "quota": quota}, indent=2) + "\n",
                                               encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [f"{hashlib.sha256((DATA / f).read_bytes()).hexdigest()}  {f}" for f in
             ["dataset.jsonl", "articles.jsonl", "chunks.jsonl", "ontology_sample.json"]]
    (DATA / "subset.sha256").write_text("\n".join(lines) + f"\nfrozen {stamp}\n", encoding="utf-8")

    print(f"questions {len(dataset)} {Counter(d['type'] for d in dataset)}")
    print(f"articles {len(articles)} (evidence {len(evidence_urls)}, distractors {len(distractors)}); "
          f"categories {Counter(a['category'] for a in articles)}")
    print(f"chunks {len(chunks)}; tokens {sum(c['n_tokens'] for c in chunks)}; "
          f"max chunk {max(c['n_tokens'] for c in chunks)}")
    m = Counter(x["match"] for d in dataset for x in d["evidence"])
    print(f"evidence facts {sum(m.values())}: {dict(m)}; gold chunks per non-null question: "
          f"{Counter(len(d['gold_chunks']) for d in dataset if d['type'] != 'null')}")
    print(f"ontology sample ({len(onto_sample)}): {onto_sample} quota {quota}")
    print("gold_mapped:", "PASS" if not unmapped else f"FAIL {unmapped}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
