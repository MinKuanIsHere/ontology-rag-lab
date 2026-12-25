"""B-global: Microsoft GraphRAG global search (native map-reduce) on the stored community reports.

graphrag container:
  global_search.py project                     offline: tokens one query reads at each community level
  global_search.py run LEVEL p11[,p12,...]      run questions, one at a time, and compare with the projection
  global_search.py rescore                     offline: recompute the evidence fields of stored answers

All library defaults are kept (12,000-token report batches, static community selection, shuffle seed).
The only addition is the answer-format request at the end of the reduce prompt; the map step is untouched.
"""
import asyncio
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402
import pandas as pd  # noqa: E402

from src import common  # noqa: E402

GR_DIR = common.STUDY / "work/graphrag"
PROJECTION = pilot.OUT / "global_projection.json"
ANSWERS = pilot.OUT / "answers_global.jsonl"
# Completion tokens assumed per map call and per reduce call: the average per call while indexing
# (8,970,609 completion tokens / 9,756 calls in results/summary.md), reasoning included.
EST_COMPLETION = 920
ANSWER_RE = re.compile(r"^\s*\**\s*answer\s*\**\s*:\s*\**\s*(.+)$", re.I | re.M)


def engine(level: int, qtype: str):
    from graphrag.config.load_config import load_config
    from graphrag.query.factory import get_global_search_engine
    from graphrag.query.indexer_adapters import (read_indexer_communities, read_indexer_entities,
                                                 read_indexer_reports)

    config = load_config(root_dir=GR_DIR)
    t = {n: pd.read_parquet(GR_DIR / f"output/{n}.parquet") for n in ("entities", "communities", "community_reports")}
    suffix = "global_format_list_v1.txt" if qtype == "aggregation" else "global_format_short_v1.txt"
    reduce_prompt = ((GR_DIR / config.global_search.reduce_prompt).read_text(encoding="utf-8") + "\n\n"
                     + (pilot.HERE / "prompts" / suffix).read_text(encoding="utf-8"))
    return get_global_search_engine(
        config=config,
        reports=read_indexer_reports(t["community_reports"], t["communities"], level),
        entities=read_indexer_entities(t["entities"], t["communities"], level),
        communities=read_indexer_communities(t["communities"], t["community_reports"]),
        response_type="multiple paragraphs",
        map_system_prompt=(GR_DIR / config.global_search.map_prompt).read_text(encoding="utf-8"),
        reduce_system_prompt=reduce_prompt,
    )


def projection(eng, question: str) -> dict:
    ctx = asyncio.run(eng.context_builder.build_context(query=question, **eng.context_builder_params))
    n = lambda s: len(eng.tokenizer.encode(s))  # noqa: E731
    map_prompt = sum(n(eng.map_system_prompt.format(context_data=c, max_length=eng.map_max_length)) + n(question)
                     for c in ctx.context_chunks)
    batches = len(ctx.context_chunks)
    report_tokens = sum(n(c) for c in ctx.context_chunks)
    completion = EST_COMPLETION * (batches + 1)
    # the reduce step reads the map answers, at most max_data_tokens of them
    reduce_prompt = n(eng.reduce_system_prompt) + n(question) + min(EST_COMPLETION * batches, eng.max_data_tokens)
    return {"reports": len(eng.context_builder.community_reports), "batches": batches, "report_tokens": report_tokens,
            "map_prompt": map_prompt, "reduce_prompt": reduce_prompt, "completion": completion,
            "total": map_prompt + reduce_prompt + completion}


def project() -> None:
    q = next(q for q in pilot.questions() if q["type"] == "aggregation")
    levels = sorted(int(x) for x in pd.read_parquet(GR_DIR / "output/community_reports.parquet")["level"].unique())
    out = {}
    print(f"{'level':>5}{'reports':>9}{'batches':>9}{'report tok':>12}{'map prompt':>12}{'reduce':>8}{'completion':>12}{'per question':>14}")
    for level in levels:
        p = out[level] = projection(engine(level, "aggregation"), q["question"])
        print(f"{level:>5}{p['reports']:>9}{p['batches']:>9}{p['report_tokens']:>12,}{p['map_prompt']:>12,}"
              f"{p['reduce_prompt']:>8,}{p['completion']:>12,}{p['total']:>14,}")
    PROJECTION.write_text(json.dumps(out, indent=2), encoding="utf-8")


def run(level: int, qids: list[str]) -> None:
    from evidence import corrected_fields
    from scripts.answer_and_score import score_answer

    projected = json.loads(PROJECTION.read_text())[str(level)]["total"]
    rows = pilot.load_jsonl(ANSWERS) if ANSWERS.exists() else []
    measured_max = max([r["trace_tokens"] for r in rows if r["level"] == level], default=projected)
    qs = {q["id"]: q for q in pilot.questions()}
    for qid in qids:
        q = qs[qid]
        if any(r["qid"] == qid for r in rows):
            print(f"{qid}: already answered, skipped")
            continue
        pilot.guard(int(max(projected, measured_max) * 1.1), f"B-global {qid} at level {level}")
        eng = engine(level, q["type"])
        n0, started, t0 = len(pilot.trace_rows()), datetime.now(timezone.utc).isoformat(), time.perf_counter()
        res = asyncio.run(eng.search(query=q["question"]))
        seconds = time.perf_counter() - t0
        time.sleep(2)  # the gateway writes its log line after replying
        calls = pilot.trace_rows()[n0:]
        used = sum(map(pilot.tokens, calls))
        measured_max = max(measured_max, used)
        answer = res.response if isinstance(res.response, str) else json.dumps(res.response)
        m = ANSWER_RE.search(answer)
        line = m.group(1).strip() if m else ""
        maps = [r.response for r in res.map_responses]
        row = {"condition": "B-global", "level": level, "qid": qid, "type": q["type"], "run": 1, "question": q["question"],
               "gold_answer": q["answer"], "answer": answer, "answer_line": line, "answer_has_line": bool(m),
               "started_utc": started, "seconds": round(seconds, 1), "trace_tokens": used, "trace_calls": len(calls),
               "trace_failed": sum(not c["ok"] for c in calls), "projected_tokens": projected,
               "map_batches": len(maps), "map_empty": sum(not x or x == [{"answer": "", "score": 0}] for x in maps),
               "map_points_scored": sum(p["score"] > 0 for x in maps for p in x),
               "library_tokens": {"prompt": res.prompt_tokens_categories, "output": res.output_tokens_categories},
               "reduce_context": res.reduce_context_text,
               **corrected_fields("\n".join(res.context_text), q)}
        row.update(pilot.score_list(line, q["gold_items"]) if q["type"] == "aggregation"
                   else score_answer(line, q["answer"], q["type"]))
        rows.append(row)
        pilot.dump_jsonl(ANSWERS, rows)
        print(f"{qid} {seconds:.0f} s; calls {len(calls)} (failed {row['trace_failed']}); empty map answers "
              f"{row['map_empty']}/{len(maps)}; tokens {used:,} vs projected {projected:,} ({used / projected:.2f}x); "
              f"strict {row['strict']}\n   {line[:300]}", flush=True)
    print(f"tokens so far {pilot.total_tokens():,}")


def rescore() -> None:
    """Recompute the evidence fields. The map context depends only on the level, so it is rebuilt offline."""
    from evidence import corrected_fields

    rows, qs, contexts = pilot.load_jsonl(ANSWERS), {q["id"]: q for q in pilot.questions()}, {}
    for r in rows:
        if r["level"] not in contexts:
            eng = engine(r["level"], r["type"])
            res = asyncio.run(eng.context_builder.build_context(query="", **eng.context_builder_params))
            contexts[r["level"]] = "\n".join(res.context_chunks)
        r.update(corrected_fields(contexts[r["level"]], qs[r["qid"]]))
    pilot.dump_jsonl(ANSWERS, rows)
    print(f"rescored {len(rows)} B-global answers")


if __name__ == "__main__":
    pilot.assert_frozen()
    if sys.argv[1] == "project":
        project()
    elif sys.argv[1] == "rescore":
        rescore()
    else:
        run(int(sys.argv[2]), sys.argv[3].split(","))
