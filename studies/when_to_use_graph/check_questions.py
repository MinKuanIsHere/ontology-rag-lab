"""Checks on the pilot questions. Run before freezing; `--freeze` records the SHA-256 if all pass.

  python3 studies/when_to_use_graph/check_questions.py [--freeze]
"""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402
from sweep import articles  # noqa: E402


def main() -> None:
    qs = pilot.questions()
    arts = {a["doc_id"]: a for a in articles()}
    bad = []

    def check(ok: bool, qid: str, msg: str) -> None:
        if not ok:
            bad.append(f"{qid}: {msg}")

    counts = Counter(q["type"] for q in qs)
    check(counts == {t: 5 for t in pilot.TYPES}, "all", f"type counts {dict(counts)}")
    check(len({q["id"] for q in qs}) == 20, "all", "ids are not 20 unique values")
    n_facts = 0
    for q in qs:
        docs = {e["doc_id"] for e in q["evidence"]}
        for e in q["evidence"]:
            n_facts += 1
            a = arts[e["doc_id"]]
            check(e["fact"] in a["body"] or e["fact"] in a["title"], q["id"], f"not verbatim in {e['doc_id']}: {e['fact'][:60]}")
            check(bool(e["chunk_ids"]), q["id"], f"no chunk holds the fact from {e['doc_id']}: {e['fact'][:60]}")
        joined = " ".join(e["fact"] for e in q["evidence"])
        if q["type"] == "aggregation":
            check(len(docs) >= 2, q["id"], "aggregation evidence is in one article")
            text = pilot.norm_words(" ".join(arts[d]["title"] + " " + arts[d]["source"] + " " + arts[d]["body"] for d in docs))
            for g in q["gold_items"]:
                check(any(f" {pilot.norm_words(x)} " in f" {text} " for x in g["aliases"]), q["id"], f"gold item not in evidence articles: {g['name']}")
            check(pilot.score_list(q["answer"], q["gold_items"])["strict"] == 1, q["id"], "gold answer does not score as correct")
        else:
            check(q["answer"].lower() in joined.lower(), q["id"], "answer is not in the evidence text")
        if q["type"] == "hidden_link":
            check(len(docs) >= 2, q["id"], "evidence is in one article")
            for name in q["linking_entity"]:
                check(not re.search(rf"\b{re.escape(name)}\b", q["question"], re.I), q["id"], f"question names {name}")
            for e in q["evidence"]:
                a = arts[e["doc_id"]]
                check(any(n.lower() in (a["title"] + a["body"]).lower() for n in q["linking_entity"]), q["id"], f"link absent from {e['doc_id']}")
        if q["type"] in ("direct_lookup", "constraint"):
            check(len(docs) == 1, q["id"], "expected one evidence article")
        if q["type"] == "constraint":
            c, a = q["constraint"], arts[next(iter(docs))]
            day = a["published_at"][:10]
            check(any(s == a["source"] for s in c["sources"]), q["id"], "evidence article breaks the outlet constraint")
            check((c["date_from"] or day) <= day <= (c["date_to"] or day), q["id"], "evidence article breaks the date constraint")
    # p15's gold list is defined on titles, so it can be recomputed exactly
    outlets = {a["source"] for a in arts.values() if "Swift" in a["title"] and "Kelce" in a["title"]}
    p15 = next(q for q in qs if q["id"] == "p15")
    check(outlets == {g["name"] for g in p15["gold_items"]}, "p15", f"outlets by title filter: {sorted(outlets)}")

    print(f"{len(qs)} questions {dict(counts)}; {n_facts} evidence facts")
    print("FAILED\n  " + "\n  ".join(bad) if bad else "all checks passed")
    if bad:
        raise SystemExit(1)
    digest = pilot.sha256(pilot.QUESTIONS)
    if "--freeze" in sys.argv:
        if pilot.HASH_FILE.exists():
            raise SystemExit(f"already frozen: {pilot.HASH_FILE.read_text().strip()}")
        pilot.HASH_FILE.write_text(f"{digest}  questions.jsonl\n")
    print(f"sha256 {digest}  frozen={pilot.HASH_FILE.exists()}")


if __name__ == "__main__":
    main()
