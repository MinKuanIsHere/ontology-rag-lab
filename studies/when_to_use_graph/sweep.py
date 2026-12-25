"""Sweep all 150 article texts for a pattern and print every matching sentence.

Used while writing the questions, to list every article that could contribute to a gold answer.
Reads the article metadata and the source corpus only (no graph, no retrieval output).

Usage: python3 studies/when_to_use_graph/sweep.py REGEX [REGEX that must also match the sentence]
       [--count]   only print the number of matching sentences per article
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SENT_RE = re.compile(r"(?<=[.!?”\"])\s+|\n+")


def articles() -> list[dict]:
    rows = [json.loads(l) for l in (ROOT / "data/articles.jsonl").read_text(encoding="utf-8").splitlines()]
    corpus = {a["title"]: a["body"] for a in
              json.loads((ROOT / "data/source/multihop-rag/corpus.json").read_text(encoding="utf-8"))}
    return [{**r, "body": corpus[r["title"]]} for r in rows]


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pats = [re.compile(a) for a in args]
    arts = articles()
    n_art = n_sent = 0
    for a in arts:
        hits = [s.strip() for s in SENT_RE.split(a["title"] + "\n" + a["body"]) if all(p.search(s) for p in pats)]
        if not hits:
            continue
        n_art += 1
        n_sent += len(hits)
        print(f"## {a['doc_id']} {a['source']} {a['published_at'][:10]} | {a['title'][:80]} | {len(hits)}")
        if "--count" not in sys.argv:
            print("\n".join("  - " + h for h in hits))
    print(f"scanned {len(arts)} articles; {n_sent} sentences in {n_art} articles")


if __name__ == "__main__":
    main()
