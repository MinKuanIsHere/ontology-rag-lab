"""Second keyword search over the type 2 questions, with simple stemming and without stop words.

It shows how much the selection of the questions depends on the settings in bm25.py. Made after the questions
were written; it changed nothing in the set. Prints each question whose answer chunk is in the top 20.

Run: python3 studies/when_to_use_graph/formal/bm25_stemmed.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bm25  # noqa: E402
import pilot  # noqa: E402

STOP = set("a an the of in on at to for and or by with from as is was were are be been has have had it its he she "
           "they his her their that this which who whom what when where how did does do not one than".split())


def tokens(s: str) -> list[str]:
    """Stop words go first, then the endings are cut."""
    return [re.sub(r"(ing|ed|es|s)$", "", t) for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]


def main() -> None:
    chunks = pilot.load_jsonl(pilot.ROOT / "data/chunks.jsonl")
    index = bm25.Index(chunks, tokens)
    questions = [q for q in pilot.load_jsonl(HERE / "questions.jsonl") if q["type"] == "hidden_link"]
    found = 0
    for q in questions:
        order = index.order(q["question"])
        rank = {e["role"]: bm25.best_rank(order, set(pilot.chunks_with_fact(e["fact"], e["doc_id"], chunks))) for e in q["evidence"]}
        if rank["answer"] <= bm25.TOP:
            found += 1
            print(f"{q['id']}: answer chunk at rank {rank['answer']}, clue chunk at rank {rank['clue']}")
    print(f"{found} of {len(questions)} questions have the answer chunk in the top {bm25.TOP}")


if __name__ == "__main__":
    main()
