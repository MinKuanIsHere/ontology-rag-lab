"""Write questions.md, list_differences.md and tables.md from questions.jsonl, title_picks.jsonl and replaced.jsonl.

Run: python3 studies/when_to_use_graph/formal/render.py
"""
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import check  # noqa: E402
import pilot  # noqa: E402

NAMES = {"direct_lookup": "Type 1: direct lookup", "hidden_link": "Type 2: hidden link", "aggregation": "Type 3: aggregation", "constraint": "Type 4: date or outlet constraint"}


def cell(s) -> str:
    return " ".join(str(s).split()).replace("|", "\\|")


def table(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(cell(c) for c in r) + " |" for r in rows)])


def quote(e: dict, key: str = "fact") -> str:
    return f"{e['doc_id']}: \"{cell(e[key])}\""


def show(q: dict) -> str:
    lines = [f"### {q['id']}", "", q["question"], ""]
    if q["type"] == "aggregation":
        for g in q["gold_items"]:
            lines.append(f"- {g['name']}")
        if q["optional_items"]:
            lines += ["", "Optional: " + "; ".join(f"{o['name']} ({o['reason']})" if o["reason"] else o["name"] for o in q["optional_items"])]
        lines += ["", "Quotes:", "", *(f"- {quote(e)}" for e in q["evidence"])]
        return "\n".join(lines)
    lines.append(f"- Answer: **{q['answer']}**" + (f" (also: {'; '.join(q['aliases'])})" if q["aliases"] else ""))
    if q["type"] == "hidden_link":
        lines += [f"- Hidden: {q['hidden'][0]}", f"- Clue, {quote(q['evidence'][0])}", f"- Fact, {quote(q['evidence'][1])}",
                  f"- Second half alone: {q['second_half']}"]
    else:
        lines.append(f"- Fact, {quote(q['evidence'][0])}")
    if q["type"] == "constraint":
        lines.append(f"- Articles left by the constraint: {q['articles_left']}")
    if "decoy" in q:
        lines.append(f"- Decoy, {quote(q['decoy'], 'quote')} (answer: {q['decoy']['answer']})")
    if q["type"] == "hidden_link":
        lines.append(f"- Search rank of the clue: {q['bm25']['clue_rank']}; of the fact: {q['bm25']['answer_rank']}")
    return "\n".join(lines)


def questions_md(qs: list[dict]) -> str:
    out = ["# The questions of the full study", "", "Generated from `questions.jsonl` by `render.py`. Do not edit by hand."]
    for t, name in NAMES.items():
        out += ["", f"## {name}", ""] + ["\n\n".join(show(q) for q in qs if q["type"] == t)]
    return "\n".join(out) + "\n"


def differences_md(qs: list[dict]) -> str:
    out = ["# Type 3: names that were checked against the gold lists", "",
           "Two searches gave the names. In the first, the model read each of the 150 articles and named what belongs to each question (`model`).",
           "In the second, we read every name that no list held, and searched for well-known members of closed categories (`own`; a few `own` names come from the first check).",
           "Every name was checked in the text. `add` means gold, `optional` counts neither for nor against an answer, `reject` counts as wrong.",
           "Generated from `questions.jsonl` by `render.py`."]
    for q in (q for q in qs if q["type"] == "aggregation"):
        m = q["sweeps"]["model"]
        out += ["", f"## {q['id']}", "", q["question"], ""]
        if q["sweeps"]["rejected"]:
            out += [f"Not counted after the pattern search: {q['sweeps']['rejected']}", ""]
        if m["names_that_differ"]:
            out += [table(["Name", "Articles", "Decision", "Quote", "Reason", "Found by"],
                          [[r["name"], " ".join(r["articles"]), r["decision"], quote(r, "quote"), r["reason"], r["found_by"]] for r in m["names_that_differ"]])]
        else:
            out += ["No name differs."]
        if m["gold_items_the_model_missed"]:
            out += ["", "Items the model missed, kept because of the quote:", "", *(f"- {r['name']}. {quote(r, 'quote')}" for r in m["gold_items_the_model_missed"])]
    return "\n".join(out) + "\n"


def tables_md(qs: list[dict], picks: list[dict], gone: list[dict], meta: list[dict]) -> str:
    source = {m["doc_id"]: check.outlet_names(m["source"])[0] for m in meta}
    category = {m["doc_id"]: m["category"] for m in meta}
    answer_doc = {q["id"]: q["evidence"][-1]["doc_id"] for q in qs}
    short = [t for t in NAMES if t != "aggregation"]
    of = {t: [q for q in qs if q["type"] == t] for t in NAMES}

    def count(title, key):
        by = {t: Counter(key(answer_doc[q["id"]]) for q in of[t]) for t in short}
        names = sorted({n for c in by.values() for n in c}, key=lambda n: -sum(c[n] for c in by.values()))
        return ["", f"## {title}", "", "Counted by the article that holds the answer.", "", table([title, *(NAMES[t].split(":")[0] for t in short)], [[n, *(by[t][n] for t in short)] for n in names])]

    areas = Counter(q["area"] for q in of["aggregation"])
    out = ["# Counts and checks", "", "Generated by `render.py`.", "", table(["Type", "Questions", "Articles used"],
           [[NAMES[t], len(of[t]), len({e["doc_id"] for q in of[t] for e in q["evidence"]})] for t in NAMES])]
    out += count("Category", category.get) + count("Outlet", source.get)
    out += ["", "## Type 3 by area", "", table(["Area", "Questions"], [[a, n] for a, n in areas.most_common()])]
    out += ["", "## Topics", ""] + [f"- {NAMES[t]}: " + ", ".join(f"{n} ({c})" if c > 1 else n for n, c in Counter(q["topic"] for q in of[t]).most_common()) for t in NAMES]
    pick = {p["id"]: p for p in picks}
    out += ["", "## Type 2: search ranks and title test", "", "Clue must be in the top 20, fact below it. The title test shows the article the model named from the 150 titles.", "",
            table(["Question", "Hidden", "Clue rank", "Fact rank", "Article with the fact", "Title pick"],
                  [[q["id"], q["hidden"][0], q["bm25"]["clue_rank"], q["bm25"]["answer_rank"], pick[q["id"]]["answer_article"], pick[q["id"]]["pick"]] for q in of["hidden_link"]])]
    out += ["", "## Questions that a model test removed", "", table(["Question", "Type", "Reason", "Text", "Answer", "Model without articles", "Title pick"],
            [[g["id"], NAMES[g["type"]].split(":")[0], " and ".join(g["reasons"]), g["question"], g["answer"], g["memory_answer"], g["title_pick"]] for g in gone])]
    return "\n".join(out) + "\n"


def main() -> None:
    qs, picks, gone = (pilot.load_jsonl(HERE / f"{n}.jsonl") for n in ("questions", "title_picks", "replaced"))
    meta = pilot.load_jsonl(pilot.ROOT / "data/articles.jsonl")
    for name, text in (("questions", questions_md(qs)), ("list_differences", differences_md(qs)), ("tables", tables_md(qs, picks, gone, meta))):
        (HERE / f"{name}.md").write_text(text)


if __name__ == "__main__":
    main()
