"""The three checks that ask a language model: memory test, title test, list sweep. No retrieval is run.

Prompts are the files in prompts/. Requests are written to a file, sent by send.py inside the gateway
container, and read back:
    python3 model_checks.py memory|titles|sweep QUESTIONS.jsonl NAME     # writes NAME.in.jsonl, prints the projected tokens
    dc.sh exec -T gateway python3 - NAME < send.py                       # writes NAME.out.jsonl
"""
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import check  # noqa: E402
import pilot  # noqa: E402

CALLS = pilot.OUT / "formal/calls"
CAP = 3_775_252  # tokens in the trace, the pilot included
PER_TITLE_CALL = 5
_MARK = re.compile(r"ANSWER\s*:\s*\**\s*(.*)", re.I)
_Q = re.compile(r"^\W*Q(\d+)\W*[:\-–.)]\W*(.*)$", re.M)


def prompt(name: str) -> str:
    return (Path(__file__).resolve().parent / "prompts" / f"{name}.txt").read_text(encoding="utf-8")


def answer_line(text: str) -> str:
    marked = _MARK.findall(text)
    return (marked[-1] if marked else text).strip().strip("*").strip()


def title_prompt(questions: list[dict], meta: list[dict]) -> str:
    titles = "\n".join(f"{m['doc_id']} | {m['source']} | {m['published_at'][:10]} | {m['title']}" for m in meta)
    asked = "\n".join(f"Q{i}. {q['question']}" for i, q in enumerate(questions, 1))
    return prompt("titles").replace("{titles}", titles).replace("{questions}", asked)


def parse_picks(text: str, n: int) -> list[str | None]:
    picks: list[str | None] = [None] * n
    for number, rest in _Q.findall(text):
        doc = re.search(r"d\d{3}", rest)
        if doc and 1 <= int(number) <= n:
            picks[int(number) - 1] = doc[0]
    return picks


def short_list_question(question: str) -> str:
    return question.removeprefix("Across all the articles, ").removesuffix(" List all of them.")


def sweep_prompt(questions: list[dict], article: str) -> str:
    asked = "\n".join(f"Q{i}. {short_list_question(q['question'])}" for i, q in enumerate(questions, 1))
    return prompt("sweep").replace("{questions}", asked).replace("{article}", article)


def parse_sweep(text: str, n: int) -> dict[int, list[str]]:
    out = {}
    for number, rest in _Q.findall(text):
        names = [x.strip(" .*") for x in rest.split(";")]
        names = [x for x in names if x and x.lower() not in ("none", "n/a", "-")]
        if names and 1 <= int(number) <= n:
            out[int(number)] = names
    return out


def new_names(names: list[str], q: dict) -> list[str]:
    """Names that match neither a gold item nor an optional item."""
    known = [n for e in [*q["gold_items"], *q["optional_items"]] for n in [e["name"], *e["aliases"], *e.get("members", [])]]
    return [n for n in names if not any(check.has(n, k) for k in known)]


def requests(kind: str, qs: list[dict]) -> list[dict]:
    texts, meta, _, _ = check.load()
    if kind == "memory":
        return [{"id": q["id"], "prompt": prompt("memory").replace("{question}", q["question"])} for q in qs]
    if kind == "titles":
        qs = [q for q in qs if q["type"] == "hidden_link"]
        parts = [qs[i:i + PER_TITLE_CALL] for i in range(0, len(qs), PER_TITLE_CALL)]
        return [{"id": "+".join(q["id"] for q in p), "prompt": title_prompt(p, meta)} for p in parts]
    qs = [q for q in qs if q["type"] == "aggregation"]
    return [{"id": d, "questions": [q["id"] for q in qs], "prompt": sweep_prompt(qs, t)} for d, t in texts.items()]


def main() -> None:
    kind, source, name = sys.argv[1:4]
    rows = requests(kind, pilot.load_jsonl(Path(source)))
    for r in rows:
        r["step"] = f"formal_{kind}"
    out = pilot.dump_jsonl(CALLS / f"{name}.in.jsonl", rows)
    projected = int(sum(len(r["prompt"]) for r in rows) / 4.2) + 500 * len(rows)
    used = pilot.total_tokens()
    print(json.dumps({"calls": len(rows), "projected_tokens": projected, "used": used, "left": CAP - used, "file": out.name}))
    if used + projected > CAP:
        sys.exit("this batch would pass the token cap")


if __name__ == "__main__":
    main()
