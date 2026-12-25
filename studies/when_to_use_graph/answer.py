"""Answers and scores for A+, A+filter, B-local and C (lab container), with the study's generator code.

  answer.py A+,B-local,C,A+filter   generate and score -> work/pilot/answers.jsonl (methods already there are skipped)
  answer.py --rescore               score stored answers again, no model call

A+ and B-local are generated RUNS times on the same retrieval record; C and A+filter once.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402

RUNS = {"A+": 3, "B-local": 3, "C": 1, "A+filter": 1}
ANSWERS = pilot.OUT / "answers.jsonl"


def score(row: dict, q: dict) -> dict:
    """Types 1, 2, 4 keep the study's strict rule (set by run_one); type 3 uses the list rule.
    The evidence fields are replaced by the quote-corrected ones."""
    from evidence import corrected_fields

    row.update(corrected_fields(row["context"], q))
    if q["type"] == "aggregation":
        row.update(pilot.score_list(row["answer_line"], q["gold_items"]))
    return row


def generate(conditions: list[str]) -> list[dict]:
    from scripts import answer_and_score as aas

    list_prompt = (pilot.HERE / "prompts/generate_list_v1.txt").read_text(encoding="utf-8")
    short_prompt = aas.PROMPT
    qs = {q["id"]: q for q in pilot.questions()}
    jobs = []
    for cond in conditions:
        runs = RUNS[cond]
        recs = [r for r in pilot.load_jsonl(pilot.OUT / f"retrieval/{cond}.jsonl") if r["qid"] in qs]
        jobs += [(rec, qs[rec["qid"]], run) for rec in recs for run in range(1, runs + 1)]
    pilot.guard(len(jobs) * 4_500, f"{len(jobs)} answers")
    rows = []
    for prompt, wanted in ((short_prompt, False), (list_prompt, True)):
        aas.PROMPT = prompt  # run_one reads the module's prompt; one prompt at a time, so threads agree
        batch = [j for j in jobs if (j[1]["type"] == "aggregation") == wanted]
        with ThreadPoolExecutor(6) as ex:
            out = ex.map(lambda j: {**aas.run_one(j[0], j[1]), "run": j[2]}, batch)
            rows += [score(r, qs[r["qid"]]) for r in out]
    return rows


def main() -> None:
    digest = pilot.assert_frozen()
    if "--rescore" in sys.argv:
        qs = {q["id"]: q for q in pilot.questions()}
        rows = [score(r, qs[r["qid"]]) for r in pilot.load_jsonl(ANSWERS)]
    else:
        rows = pilot.load_jsonl(ANSWERS) if ANSWERS.exists() else []
        todo = [c for c in sys.argv[1].split(",") if c not in {r["condition"] for r in rows}]
        rows += generate(todo)
    for r in rows:
        r["questions_sha256"] = digest
    pilot.dump_jsonl(ANSWERS, rows)
    print(f"{len(rows)} answers; without an answer line: {sum(not r['answer_has_line'] for r in rows)}; "
          f"over the context cap: {sum(r['context_tokens'] > 3000 for r in rows)}; tokens so far {pilot.total_tokens():,}")


if __name__ == "__main__":
    main()
