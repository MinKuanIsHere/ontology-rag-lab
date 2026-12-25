"""Check questions.jsonl against every rule a script can check. Prints each failure; exit code 1 if any.

Run: python3 studies/when_to_use_graph/formal/check.py [questions.jsonl]
"""
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bm25  # noqa: E402
import pilot  # noqa: E402
import scoring  # noqa: E402

QUESTIONS = HERE / "questions.jsonl"
PER_TYPE = 40
SHORT = ("direct_lookup", "hidden_link", "constraint")
AREAS = {"sports": 10, "technology": 10, "other": 8}
SIMILAR = 0.7


words = lru_cache(maxsize=None)(scoring.words)
squash = lru_cache(maxsize=None)(pilot.squash)


def has(text: str, phrase: str) -> bool:
    """The phrase occurs in the text as whole words, under the scoring rules' normal form."""
    return bool(words(phrase)) and f" {words(phrase)} " in f" {words(text)} "


def quoted(text: str, fact: str) -> bool:
    return squash(fact) in squash(text)


def names_of(item: dict) -> list[str]:
    """How the articles write an item: `in_text` where the scoring aliases are too loose for counting articles."""
    return item.get("in_text") or [item["name"], *item["aliases"], *item.get("members", [])]


def articles_left(constraint: dict, meta: list[dict]) -> list[str]:
    return [m["doc_id"] for m in meta
            if (not constraint.get("outlets") or m["source"] in constraint["outlets"])
            and constraint.get("date_from", "") <= m["published_at"][:10] <= constraint.get("date_to", "9999")]


def outlet_names(source: str) -> list[str]:
    """'The Roar | Sports Writers Blog' may be called 'The Roar' or 'Roar' in a question."""
    short = re.split(r" \| | - |: | English", source)[0]
    return [short, re.sub(r"^The ", "", short)]


def check_short(q: dict, texts: dict[str, str]) -> list[str]:
    errors = []
    fact = q["evidence"][-1]
    if not any(has(fact["fact"], a) for a in [q["answer"], *q["aliases"]]):
        errors.append(f"answer {q['answer']!r} is not in the evidence")
    if len(q["answer"].split()) > 8:
        errors.append("answer is not short")
    if has(q["question"], q["answer"]):
        errors.append("the question contains the answer")
    return errors


def check_decoy(q: dict, texts: dict[str, str]) -> list[str]:
    decoy = q.get("decoy") or {}
    if not decoy.get("quote"):
        return ["no decoy"]
    errors = []
    if not quoted(texts[decoy["doc_id"]], decoy["quote"]):
        errors.append("decoy quote is not in its article")
    if any(has(decoy["answer"], a) for a in [q["answer"], *q["aliases"]]):
        errors.append("decoy gives the gold answer")
    return errors


def check_hidden_link(q: dict, texts: dict[str, str], ranks: dict) -> list[str]:
    clue, fact = q["evidence"]
    errors = check_decoy(q, texts)
    errors += [f"the question names {n!r}" for n in q["hidden"] if has(q["question"], n)]
    if clue["doc_id"] == fact["doc_id"]:
        errors.append("clue and answer are in the same article")
    if not all(any(has(texts[e["doc_id"]], n) for n in q["hidden"]) for e in (clue, fact)):
        errors.append("an article does not name the hidden entity")
    errors += [f"the clue article contains the answer {a!r}" for a in [q["answer"], *q["aliases"]] if has(texts[clue["doc_id"]], a)]
    if not q["clue_terms"]:
        errors.append("no clue terms")
    errors += [f"the answer article contains the clue term {t!r}" for t in q["clue_terms"] if has(texts[fact["doc_id"]], t)]
    errors += [f"the question lacks the clue term {t!r}" for t in q["clue_terms"] if not has(q["question"], t)]
    if not q["second_half"]:
        errors.append("no second half")
    if ranks["clue_rank"] > bm25.TOP:
        errors.append(f"clue rank {ranks['clue_rank']} is below the top {bm25.TOP}")
    if ranks["answer_rank"] <= bm25.TOP:
        errors.append(f"answer rank {ranks['answer_rank']} is in the top {bm25.TOP}")
    if q.get("bm25") != ranks:
        errors.append("recorded ranks differ from the computed ranks")
    pick = q.get("title_test", {}).get("pick")
    if pick not in texts:
        errors.append("the title test is missing")
    elif pick == fact["doc_id"] or (any(has(texts[pick], n) for n in q["hidden"]) and any(has(texts[pick], a) for a in [q["answer"], *q["aliases"]])):
        errors.append(f"the title test named {pick}, which holds the answer")
    return errors


def check_list(q: dict, texts: dict[str, str]) -> list[str]:
    errors, gold = [], q["gold_items"]
    if not 4 <= len(gold) <= 10:
        errors.append(f"{len(gold)} gold items")
    if q["area"] not in AREAS:
        errors.append(f"unknown area {q['area']!r}")
    named = {d: [g["name"] for g in gold if any(has(t, n) for n in names_of(g))] for d, t in texts.items()}
    errors += [f"{d} names {len(n)} of {len(gold)} items" for d, n in named.items() if 2 * len(n) > len(gold)]
    if len({e["doc_id"] for e in q["evidence"]}) < 3:
        errors.append("evidence from fewer than 3 articles")
    errors += [f"no quote names {g['name']!r}" for g in gold
               if not any(has(e["fact"], n) for e in q["evidence"] for n in names_of(g))]
    line = "; ".join(g["name"] for g in gold)
    if not scoring.score(q, line):
        errors.append("the gold list itself does not score as correct")
    return errors


def check_constraint(q: dict, texts: dict[str, str], meta: list[dict]) -> list[str]:
    errors = check_decoy(q, texts)
    left = articles_left(q["constraint"], meta)
    if len(left) < 4 or q["articles_left"] != len(left):
        errors.append(f"the constraint leaves {len(left)} articles, recorded {q['articles_left']}")
    if q["evidence"][0]["doc_id"] not in left:
        errors.append("the evidence is outside the constraint")
    if (q.get("decoy") or {}).get("doc_id") in left:
        errors.append("the decoy is inside the constraint")
    if not all(any(has(q["question"], n) for n in outlet_names(o)) for o in q["constraint"].get("outlets", [])):
        errors.append("the question does not state the outlet")
    if (q["constraint"].get("date_from") or q["constraint"].get("date_to")) and not re.search(r"20\d\d", q["question"]):
        errors.append("the question does not state the dates")
    return errors


@lru_cache(maxsize=None)
def token_set(s: str) -> frozenset:
    return frozenset(bm25.tokens(s))


def similar(a: str, b: str) -> float:
    x, y = token_set(a), token_set(b)
    return len(x & y) / len(x | y)


def check_set(qs: list[dict], meta: list[dict], old: list[str]) -> list[str]:
    errors = []
    by_type = {t: [q for q in qs if q["type"] == t] for t in pilot.TYPES}
    errors += [f"{t}: {len(r)} questions" for t, r in by_type.items() if len(r) > PER_TYPE]
    errors += [f"id {i} is used {n} times" for i, n in Counter(q["id"] for q in qs).items() if n > 1]
    for i, q in enumerate(qs):
        errors += [f"{q['id']} is close to an older question: {o[:80]}" for o in old if similar(q["question"], o) >= SIMILAR]
        errors += [f"{q['id']} is close to {p['id']}" for p in qs[:i] if similar(q["question"], p["question"]) >= SIMILAR]
    used = Counter(d for q in qs if q["type"] in SHORT for d in {e["doc_id"] for e in q["evidence"]})
    errors += [f"{d} is used by {n} questions" for d, n in used.items() if n > 4]
    category = {m["doc_id"]: m["category"] for m in meta}
    direct = {q["evidence"][0]["doc_id"] for q in by_type["direct_lookup"]}
    if len(direct) < 30:
        errors.append(f"direct lookup uses {len(direct)} articles")
    missing = set(category.values()) - {category[d] for d in direct}
    if missing:
        errors.append(f"direct lookup misses {sorted(missing)}")
    errors += [f"hidden entity {x!r} in {n} questions" for x, n in Counter(q["hidden"][0] for q in by_type["hidden_link"]).items() if n > 3]
    errors += [f"list subject {t!r} in {n} questions" for t, n in Counter(q["subject"] for q in by_type["aggregation"]).items() if n > 4]
    areas = Counter(q["area"] for q in by_type["aggregation"])
    errors += [f"only {areas[a]} list questions on {a}" for a, n in AREAS.items() if areas[a] < n]
    return errors


def check_question(q: dict, texts: dict, meta: list[dict], chunks: list[dict], index: bm25.Index) -> list[str]:
    errors = [f"quote is not in a chunk of {e['doc_id']}: {e['fact'][:60]!r}" for e in q["evidence"]
              if not pilot.chunks_with_fact(e["fact"], e["doc_id"], chunks)]
    if not q["question"].strip().endswith(("?", "List all of them.")):
        errors.append("the question has no question mark")
    if errors:
        return errors
    if q.get("memory_test", {}).get("correct") != 0:
        errors.append("the memory test is missing or correct")
    if q["type"] in SHORT:
        errors += check_short(q, texts)
    if q["type"] == "direct_lookup":
        source = next(m["source"] for m in meta if m["doc_id"] == q["evidence"][0]["doc_id"])
        if not any(has(q["question"], n) for n in outlet_names(source)):
            errors.append(f"the question does not name the outlet {source!r}")
    elif q["type"] == "hidden_link":
        errors += check_hidden_link(q, texts, ranks(q, chunks, index))
        top = set(index.order(q["question"])[:bm25.TOP])
        errors += [f"chunk {c['chunk_id']} in the top {bm25.TOP} names the hidden entity and the answer" for c in chunks
                   if c["chunk_id"] in top and any(has(c["text"], n) for n in q["hidden"])
                   and any(has(c["text"], a) for a in [q["answer"], *q["aliases"]])]
    elif q["type"] == "aggregation":
        errors += check_list(q, texts)
        if not q.get("sweeps", {}).get("patterns") or "model" not in q.get("sweeps", {}):
            errors.append("the record of both sweeps is missing")
    else:
        errors += check_constraint(q, texts, meta)
    return errors


def ranks(q: dict, chunks: list[dict], index: bm25.Index) -> dict:
    order = index.order(q["question"])
    clue, fact = (set(pilot.chunks_with_fact(e["fact"], e["doc_id"], chunks)) for e in q["evidence"])
    return {"clue_rank": bm25.best_rank(order, clue), "answer_rank": bm25.best_rank(order, fact)}


def load() -> tuple[dict, list[dict], list[dict], bm25.Index]:
    chunks = pilot.load_jsonl(pilot.ROOT / "data/chunks.jsonl")
    meta = pilot.load_jsonl(pilot.ROOT / "data/articles.jsonl")
    texts = {m["doc_id"]: "" for m in meta}
    for c in chunks:
        texts[c["doc_id"]] += c["body"] + "\n"
    return texts, meta, chunks, bm25.Index(chunks)


def main() -> None:
    qs = pilot.load_jsonl(Path(sys.argv[1]) if len(sys.argv) > 1 else QUESTIONS)
    texts, meta, chunks, index = load()
    old = [q["question"] for p in (pilot.QUESTIONS, pilot.ROOT / "data/dataset.jsonl") for q in pilot.load_jsonl(p)]
    failures = [f"{q['id']}: {e}" for q in qs for e in check_question(q, texts, meta, chunks, index)]
    failures += check_set(qs, meta, old)
    print("\n".join(failures) or "every rule holds")
    counts = Counter(q["type"] for q in qs)
    print(f"{len(qs)} questions {dict(counts)}; {len(failures)} failures")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
