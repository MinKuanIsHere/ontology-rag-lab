"""B-global and A-wide for the list questions (graphrag container). Raw answers only; nothing is scored here.

  full_global.py parity      offline: tables of all 40 list questions, token parity
  full_global.py pilot p12   one pilot question through A-wide, to check the format and the token count
  full_global.py pairs       the 40 pairs

Both methods use one engine: GraphRAG's global search with its map prompt, reduce prompt, batch size and
parameters, and the pilot's answer-format text. A-wide only replaces the context builder: the rows of the
tables are raw chunks, taken in order of vector similarity, instead of community reports.
"""
import asyncio
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_common as fc  # noqa: E402
import pilot  # noqa: E402

LEVEL = 1
PILOT_CHECK = fc.OUT / "pilot_check.jsonl"
PARITY = fc.OUT / "parity.jsonl"
MOST_PER_QUESTION = 170_653  # the most expensive B-global question of the pilot at this level
MEAN_PER_QUESTION = 163_600  # the mean of the pilot's five list questions
TRIES = 2


def chunk_tables(chunks: list[dict], tokenizer, params: dict, random_state: int):
    """The library's own table builder on raw chunks: a number as id, the chunk header as title, the chunk body
    as content. There is no weight and no rank to show or to sort by, so rows keep the shuffled order."""
    from graphrag.data_model.community_report import CommunityReport
    from graphrag.query.context_builder.community_context import build_community_context

    rows = [CommunityReport(id=c["chunk_id"], short_id=str(c["index"]), title=c["header"], community_id=c["chunk_id"],
                            summary="", full_content=c["body"], rank=1.0) for c in chunks]  # a rank is needed to be included
    return build_community_context(
        community_reports=rows, entities=None, tokenizer=tokenizer, column_delimiter="|", single_batch=False,
        random_state=random_state,
        **{**params, "include_community_rank": False, "include_community_weight": False})


def count(tokenizer, tables: list[str]) -> int:
    return sum(len(tokenizer.encode(t)) for t in tables)


def largest_fit(n_max: int, budget: int, size, lookahead: int = 8) -> int:
    """Largest n with size(n) <= budget. size() grows with n apart from small steps where the shuffle packs the
    batches differently, so the sizes just above the turning point are tried as well."""
    lo, hi = 0, n_max
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lo, hi = (mid, hi) if size(mid) <= budget else (lo, mid - 1)
    return max([n for n in range(lo + 1, min(n_max, lo + lookahead) + 1) if size(n) <= budget], default=lo)


class ChunkContext:
    """Context builder of A-wide for one question."""

    def __init__(self, ranked: list[dict], budget: int, tokenizer, random_state: int):
        self.tokenizer, self.random_state = tokenizer, random_state
        self.ranked, self.budget = ranked, budget
        self.chunks = None

    async def build_context(self, query: str, conversation_history=None, **params):
        from graphrag.query.context_builder.builders import ContextBuilderResult

        build = lambda n: chunk_tables(self.ranked[:n], self.tokenizer, params, self.random_state)  # noqa: E731
        if self.chunks is None:  # the search for the size belongs to the comparison, not to the method: see run_question
            n = largest_fit(len(self.ranked), self.budget, lambda k: count(self.tokenizer, build(k)[0]))
            self.chunks = [c["chunk_id"] for c in self.ranked[:n]]
        tables, records = build(len(self.chunks))
        return ContextBuilderResult(context_chunks=tables, context_records=records)


def load_chunks() -> dict[str, dict]:
    return {c["chunk_id"]: c for c in pilot.load_jsonl(pilot.ROOT / "data/chunks.jsonl")}


def rankings(path: Path) -> dict[str, list[str]]:
    return {r["qid"]: r["ranked_chunks"] for r in fc.stored(path)}


def b_engine():
    from global_search import engine

    return engine(LEVEL, "aggregation")


def wide_engine(ranked_ids: list[str], budget: int, chunks: dict[str, dict]):
    eng = b_engine()
    eng.context_builder = ChunkContext([chunks[c] for c in ranked_ids], budget, eng.tokenizer,
                                       eng.context_builder.random_state)
    return eng


def tables_of(eng, question: str):
    return asyncio.run(eng.context_builder.build_context(query=question, **eng.context_builder_params)).context_chunks


def parity(budget_only: bool = False) -> int:
    """Without a model call. Returns the tokens of B-global's tables, which are the same for every question."""
    eng = b_engine()
    first = tables_of(eng, "")
    budget = count(eng.tokenizer, first)
    if budget_only:
        return budget
    chunks, ranked = load_chunks(), rankings(fc.RETRIEVAL / "A.jsonl")
    rows = []
    for q in fc.questions_of("A-wide"):
        b = tables_of(eng, q["question"])
        assert b == first, "B-global's tables depend on the question"
        builder = ChunkContext([chunks[c] for c in ranked[q["id"]]], budget, eng.tokenizer, eng.context_builder.random_state)
        res = asyncio.run(builder.build_context(q["question"], **eng.context_builder_params))
        a = count(eng.tokenizer, res.context_chunks)
        rows.append({"qid": q["id"], "b_global_tokens": count(eng.tokenizer, b), "a_wide_tokens": a, "difference": a - budget,
                     "percent": round(100 * (a - budget) / budget, 3), "b_global_batches": len(b),
                     "a_wide_batches": len(res.context_chunks), "chunks": len(builder.chunks),
                     "rows_in_tables": len(res.context_records["reports"])})
        r = rows[-1]
        print(f"{q['id']}  {r['b_global_tokens']:>8,}{a:>9,}{r['percent']:>8.3f}%  batches {len(b)} / {r['a_wide_batches']}"
              f"  chunks {r['chunks']}", flush=True)
    pilot.dump_jsonl(PARITY, rows)
    bad = [r["qid"] for r in rows if abs(r["percent"]) > 1 or abs(r["b_global_batches"] - r["a_wide_batches"]) > 1
           or r["chunks"] != r["rows_in_tables"]]
    print("outside the limits:", bad or "none")
    return budget


def is_empty(points) -> bool:
    return not points or points == [{"answer": "", "score": 0}]


def expected_calls(maps: list) -> int:
    """One call per batch, and the reduce call unless no batch returned a scored point."""
    return len(maps) + any(isinstance(p, dict) and p.get("score", 0) > 0 for m in maps if isinstance(m, list) for p in m)


def ask(eng, q: dict, method: str, digest: str) -> dict:
    from global_search import ANSWER_RE

    offset, started, t0 = fc.trace_size(), fc.now(), time.perf_counter()
    res = asyncio.run(eng.search(query=q["question"]))
    seconds = time.perf_counter() - t0
    maps = [r.response for r in res.map_responses]
    want = expected_calls(maps)
    for _ in range(15):  # the gateway writes its log line after replying
        time.sleep(2)
        calls = fc.trace_since(offset)
        if sum(c["ok"] for c in calls) >= want:
            break
    foreign = [c for c in calls if c["ok"] and c.get("model_alias") != "extract-b"]
    if foreign:
        raise SystemExit("another job called a model during a global question; token count not usable")
    answer = res.response if isinstance(res.response, str) else json.dumps(res.response)
    m = ANSWER_RE.search(answer)
    return {"condition": method, "qid": q["id"], "type": q["type"], "question": q["question"], "answer": answer,
            "answer_line": m.group(1).strip() if m else "", "answer_has_line": bool(m), "started_utc": started,
            "stored_utc": fc.now(), "seconds": round(seconds, 2), "trace_tokens": sum(map(pilot.tokens, calls)),
            "trace_calls": len(calls), "trace_failed": sum(not c["ok"] for c in calls), "expected_calls": want,
            "complete": sum(c["ok"] for c in calls) >= want,
            "table_tokens": count(eng.tokenizer, res.context_text), "map_batches": len(maps),
            "map_empty": sum(map(is_empty, maps)), "map_answers": maps, "reduce_context": res.reduce_context_text,
            "chunks": getattr(eng.context_builder, "chunks", None), "questions_sha256": digest}


def run_question(q: dict, method: str, digest: str, budget: int, chunks: dict, ranked: dict) -> dict:
    """Repeats a question only when one of its calls failed for good; the content of an answer plays no part."""
    for attempt in range(1, TRIES + 1):
        if attempt > 1:
            fc.guard(MOST_PER_QUESTION, f"repeat of {method} {q['id']}")
        eng = b_engine() if method == "B-global" else wide_engine(ranked[q["id"]], budget, chunks)
        tables_of(eng, q["question"])  # untimed: finds the number of chunks for A-wide; nothing new for B-global
        row = {**ask(eng, q, method, digest), "attempt": attempt}
        print(f"{method:<9}{q['id']} {row['seconds']:.0f} s, calls {row['trace_calls']} (failed {row['trace_failed']}), "
              f"empty map answers {row['map_empty']}/{row['map_batches']}, table tokens {row['table_tokens']:,}, "
              f"tokens {row['trace_tokens']:,}, answer line {row['answer_has_line']}", flush=True)
        if row["complete"]:
            return row
        fc.record_failure(method, q["id"], "global search", "a model call failed after its retries", attempt=attempt,
                          trace_tokens=row["trace_tokens"], ok_calls=row["trace_calls"] - row["trace_failed"],
                          expected_calls=row["expected_calls"])
    raise SystemExit(f"{method} {q['id']}: calls failed in {TRIES} attempts; stopping")


def pilot_question(qid: str) -> None:
    q = {k: v for k, v in next(q for q in pilot.load_jsonl(pilot.QUESTIONS) if q["id"] == qid).items() if k in fc.VISIBLE}
    if fc.stored(PILOT_CHECK):
        raise SystemExit("already done")
    with fc.one_step_at_a_time(f"A-wide pilot question {qid}", MOST_PER_QUESTION):
        row = run_question(q, "A-wide", pilot.sha256(pilot.QUESTIONS), parity(budget_only=True), load_chunks(),
                           rankings(pilot.OUT / "retrieval/A.jsonl"))
        fc.append(PILOT_CHECK, row)
    print(row["answer"][:1500])


def pair_order(qids: list[str]) -> list[tuple[str, tuple[str, str]]]:
    """Shuffled questions; the method that goes first alternates."""
    qids = list(qids)
    random.Random(fc.SEED).shuffle(qids)
    return [(qid, ("B-global", "A-wide") if i % 2 == 0 else ("A-wide", "B-global")) for i, qid in enumerate(qids)]


def pairs() -> None:
    digest = fc.assert_frozen()
    qs = {q["id"]: q for q in fc.questions_of("A-wide")}
    rows = fc.stored(fc.ANSWERS_GLOBAL)
    done = {(r["condition"], r["qid"]) for r in rows}
    most = max([MOST_PER_QUESTION, *(r["trace_tokens"] for r in rows)])
    budget, chunks, ranked = parity(budget_only=True), load_chunks(), rankings(fc.RETRIEVAL / "A.jsonl")
    todo = [(qid, [m for m in methods if (m, qid) not in done]) for qid, methods in pair_order(list(qs))]
    todo = [(qid, methods) for qid, methods in todo if methods]
    n = sum(len(methods) for _, methods in todo)
    with fc.one_step_at_a_time(f"{n} answers in pairs", n * MEAN_PER_QUESTION, check=False):  # checked before each pair
        for i, (qid, methods) in enumerate(todo, 1):
            print(f"pair {i}/{len(todo)}", flush=True)
            fc.guard(len(methods) * most, f"pair {qid}")
            for method in methods:
                row = run_question(qs[qid], method, digest, budget, chunks, ranked)
                fc.append(fc.ANSWERS_GLOBAL, row)
                most = max(most, row["trace_tokens"])


if __name__ == "__main__":
    fc.assert_frozen()
    if sys.argv[1] == "parity":
        parity()
    elif sys.argv[1] == "pilot":
        pilot_question(sys.argv[2])
    else:
        pairs()
