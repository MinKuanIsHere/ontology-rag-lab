"""Where B-global and A-wide lose the names of the lists. Made after the results were known.

For each list question: the share of gold names that occur in the text a method read, in its map notes with a score
above 0, and in its final answer. A name counts when it, an alias or a member of a group occurs as whole words. That can be a chance mention,
so the first two shares are upper limits.

Needs the run data and the GraphRAG index in work/ (not published). No model call. Graphrag container, no network:
  python3 studies/when_to_use_graph/formal/name_counts.py     writes name_counts.md
"""
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_common as fc  # noqa: E402
import full_global as fg  # noqa: E402
import pilot  # noqa: E402

OUT = fc.HERE / "name_counts.md"
ENOUGH = 0.8


def share(gold_items: list[dict], text: str) -> float:
    padded = f" {pilot.norm_words(text)} "
    names = lambda g: [*g["aliases"], *g.get("members", [])]  # noqa: E731
    return mean(any(f" {pilot.norm_words(n)} " in padded for n in names(g)) for g in gold_items)


def notes(map_answers: list) -> str:
    return "\n".join(p["answer"] for batch in map_answers for p in batch if p.get("score", 0) > 0)


def main() -> None:
    questions = {q["id"]: q for q in pilot.load_jsonl(fc.QUESTIONS) if q["type"] == "aggregation"}
    recall = {(r["method"], r["qid"]): r["recall"] for r in pilot.load_jsonl(fc.HERE / "answers.jsonl") if r["type"] == "aggregation"}
    reports = "\n".join(fg.tables_of(fg.b_engine(), ""))  # the same tables for every question
    chunks = fg.load_chunks()
    rows = {"B-global": {}, "A-wide": {}}
    for r in fc.stored(fc.ANSWERS_GLOBAL):
        read = reports if r["condition"] == "B-global" else "\n".join(chunks[c]["text"] for c in r["chunks"])
        gold = questions[r["qid"]]["gold_items"]
        rows[r["condition"]][r["qid"]] = (share(gold, read), share(gold, notes(r["map_answers"])), recall[r["condition"], r["qid"]])
    out = ["# Gold names in what B-global and A-wide read, noted and answered", "",
           "Made by `name_counts.py` after the results were known. The first two shares are upper limits, because a name can occur by chance.",
           "The counts describe where names are missing. They do not prove a cause.", "",
           "| Method | Mean share of gold names in the text read | in the map notes | in the final answer (recall) | Lists with at least 80% of the names in the text read |",
           "|---|---|---|---|---|"]
    for m, by in rows.items():
        read, noted, answered = zip(*by.values())
        out.append(f"| {m} | {mean(read):.3f} | {mean(noted):.3f} | {mean(answered):.3f} | {sum(x >= ENOUGH for x in read)} of {len(by)} |")
    out += ["", "Per question, in the order read / noted / answered:", "", "| Question | B-global | A-wide |", "|---|---|---|"]
    cell = lambda t: " / ".join(f"{x:.2f}" for x in t)  # noqa: E731
    out += [f"| {i} | {cell(rows['B-global'][i])} | {cell(rows['A-wide'][i])} |" for i in questions]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[5:9]))


if __name__ == "__main__":
    fc.assert_frozen()
    main()
