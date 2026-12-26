"""Answers of A+, A+filter, B-local and C (lab container). Raw answers only; nothing is scored here.

  full_answer.py A+,B-local,C,A+filter

Same context builder, prompts, model and limits as the pilot. run_one() of the study is not used, because it
scores each answer right after the call and needs an answer field that list questions do not have.
"""
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_common as fc  # noqa: E402
import pilot  # noqa: E402

THREADS = 6


def items_of(rec: dict, chunk_text: dict[str, str]) -> list[dict]:
    if "items" in rec:
        return rec["items"]
    return [{"id": c, "text": chunk_text[c], "source_chunks": [c]} for c in rec["ranked_chunks"]]


def generate(rec: dict, q: dict, digest: str) -> dict:
    from scripts import answer_and_score as aas
    from src import llm

    prompt = (pilot.HERE / "prompts/generate_list_v1.txt").read_text(encoding="utf-8") if q["type"] == "aggregation" else aas.PROMPT
    context, used, ctx_tokens = aas.build_context(items_of(rec, aas.CHUNK_TEXT))
    started = fc.now()
    gen = llm.chat("gen", [{"role": "user", "content": prompt.format(context=context, question=q["question"])}],
                   meta={"phase": "query", "condition": rec["condition"], "qid": q["id"], "step": "generate"}, max_tokens=4096)
    m = aas.ANSWER_RE.search(gen["text"])
    return {"condition": rec["condition"], "qid": q["id"], "type": q["type"], "question": q["question"],
            "answer": gen["text"], "answer_line": m.group(1).strip() if m else "", "answer_has_line": bool(m),
            "finish_reason": gen["raw"]["choices"][0].get("finish_reason"),
            "context": context, "context_tokens": ctx_tokens, "context_item_ids": [it["id"] for it in used],
            "context_items_dropped": len(items_of(rec, aas.CHUNK_TEXT)) - len(used),
            "gen_usage": gen["usage"], "gen_latency_s": round(gen["latency_s"], 3), "started_utc": started,
            "stored_utc": fc.now(), "questions_sha256": digest}


def main() -> None:
    digest = fc.assert_frozen()
    jobs = []
    for method in sys.argv[1].split(","):
        recs = {r["qid"]: r for r in fc.stored(fc.RETRIEVAL / f"{method}.jsonl")}
        todo = fc.missing(fc.ANSWERS, method)
        without = [q["id"] for q in todo if q["id"] not in recs]
        if without:
            print(f"{method}: no retrieval record for {without}")
        jobs += [(recs[q["id"]], q) for q in todo if q["id"] in recs]
    with fc.one_step_at_a_time(f"{len(jobs)} answers of {sys.argv[1]}", len(jobs) * 3_800):
        with ThreadPoolExecutor(THREADS) as pool:
            running = {pool.submit(generate, rec, q, digest): (rec["condition"], q["id"]) for rec, q in jobs}
            for i, done in enumerate(as_completed(running), 1):
                try:
                    fc.append(fc.ANSWERS, done.result())
                except Exception as e:  # recorded; the question stays open for the next start
                    fc.record_failure(*running[done], "generation", f"{type(e).__name__}: {e}")
                if i % 40 == 0 or i == len(jobs):
                    print(f"{i}/{len(jobs)}", flush=True)


if __name__ == "__main__":
    main()
