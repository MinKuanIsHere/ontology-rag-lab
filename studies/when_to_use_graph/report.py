"""Write the pilot's tables from the stored answers and the gateway trace (host, no model call).

  questions.md   the 20 questions, gold answers and evidence, with no outcomes (read this one first)
  work/pilot/tables.md   per-question outcomes, evidence reached, variation over runs, cost, full-study
                         projection; copied into results.md together with the reading of the results
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402

METHODS = ("A+", "A+filter", "B-local", "C", "B-global")
LABEL = {"direct_lookup": "1 direct lookup", "hidden_link": "2 hidden link", "aggregation": "3 aggregation",
         "constraint": "4 date / outlet"}
FULL_Q, FULL_PER_TYPE, FULL_RUNS, FULL_CAP = 160, 40, 3, 20_000_000


def questions_md(qs: list[dict]) -> str:
    out = ["# Pilot questions", "", "Written from the article texts and metadata only, and frozen before any method ran on them.",
           f"SHA-256 of `questions.jsonl`: `{pilot.sha256(pilot.QUESTIONS)}`.",
           "Outcomes are kept in a separate file (`results.md`), so the questions can be judged on their own.", ""]
    for t in pilot.TYPES:
        out += [f"## Type {LABEL[t]}", ""]
        for q in (q for q in qs if q["type"] == t):
            out += [f"**{q['id']}.** {q['question']}", "", f"- Gold answer: {q['answer']}"]
            if "linking_entity" in q:
                out.append(f"- Linking entity (not named in the question): {q['linking_entity'][0]}")
            if "constraint" in q:
                c = q["constraint"]
                out.append(f"- Constraint: outlet {', '.join(c['sources'])}; from {c['date_from'] or '-'} to {c['date_to'] or '-'}")
            out.append("- Evidence:")
            out += [f"  - `{e['doc_id']}` ({', '.join(e['chunk_ids'][:3])}{' ...' if len(e['chunk_ids']) > 3 else ''}): \"{e['fact']}\""
                    for e in q["evidence"]]
            if "completeness" in q:
                out.append(f"- Left out of the gold list: {q['completeness']['excluded']}")
            out += [f"- Why this type: {q['why']}", ""]
    return "\n".join(out)


def cell(rows: list[dict]) -> str:
    if not rows:
        return "not run"
    s = "/".join("1" if r["strict"] else "0" for r in rows)
    if "precision" in rows[0]:
        s += " (P " + "/".join(f"{r['precision']:.2f}" for r in rows) + "; R " + "/".join(f"{r['recall']:.2f}" for r in rows) + ")"
    return s


def costs(trace: list[dict], n_q: dict) -> dict:
    """Tokens per question and method. `study` rows only: condition tags are set by the pilot scripts; calls made
    inside the graphrag package carry no tag and are told apart by model alias."""
    c = defaultdict(int)
    for r in trace:
        cond, step, alias, qid = r.get("condition"), r.get("step"), r.get("model_alias"), r.get("qid") or ""
        if step == "model_check" or qid.startswith("m"):
            continue
        if alias == "embed-b":
            key = "B-local retrieval"
        elif alias == "extract-b":
            key = "B-global"
        elif step == "embed_nodes":
            key = "C node embedding"
        elif step == "generate":
            key = f"{cond} generation"
        elif cond in ("A", "A+"):
            key = "A+ retrieval"
        else:
            key = f"{cond} retrieval"
        c[key] += pilot.tokens(r)
    return {k: (v, v / n_q[k] if n_q.get(k) else None) for k, v in c.items()}


def main() -> None:
    pilot.assert_frozen()
    qs = pilot.questions()
    (pilot.HERE / "questions.md").write_text(questions_md(qs), encoding="utf-8")
    rows = pilot.load_jsonl(pilot.OUT / "answers.jsonl")
    g_path = pilot.OUT / "answers_global.jsonl"
    rows += pilot.load_jsonl(g_path) if g_path.exists() else []
    by = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["run"]):
        by[(r["qid"], r["condition"])].append(r)
    trace = pilot.trace_rows()
    out = ["## Outcomes per question", "",
           "1 = correct, 0 = wrong; three values are three generation runs. P / R = list precision / recall (type 3).", "",
           "| Question | Type | " + " | ".join(METHODS) + " |", "|---|---|" + "---|" * len(METHODS)]
    for q in qs:
        cells = [("n/a" if m == "A+filter" and q["type"] != "constraint" else cell(by[(q["id"], m)])) for m in METHODS]
        out.append(f"| {q['id']} | {LABEL[q['type']]} | " + " | ".join(cells) + " |")
    out += ["", "## Evidence facts that reached the context (verbatim)", "", "| Question | " + " | ".join(METHODS) + " |",
            "|---|" + "---|" * len(METHODS)]
    for q in qs:
        cells = []
        for m in METHODS:
            r = by[(q["id"], m)][:1]
            cells.append(f"{sum(r[0]['facts_reached'])}/{len(r[0]['facts_reached'])}" if r else "-")
        out.append(f"| {q['id']} | " + " | ".join(cells) + " |")
    changed = sorted({(r["qid"], r["condition"], str(r["facts_reached_exact"]), str(r["facts_reached"])) for r in rows
                      if r["facts_reached_exact"] != r["facts_reached"]})
    out += ["", "Straight double quotes and apostrophes count as the same character. Changed against the exact comparison: "
            + ("; ".join(f"{q} {m} {a} -> {b}" for q, m, a, b in changed) if changed else "none") + "."]
    out += ["", "## Variation over three generation runs", "", "| Method | Questions with the same score in all runs | "
            "Questions with the same answer line | Questions with the same full answer |", "|---|---|---|---|"]
    for m in ("A+", "B-local"):
        g = [by[(q["id"], m)] for q in qs]
        same = lambda key: sum(len({key(r) for r in rs}) == 1 for rs in g)  # noqa: E731
        out.append(f"| {m} | {same(lambda r: r['strict'])}/20 | {same(lambda r: pilot.norm_words(r['answer_line']))}/20 | "
                   f"{same(lambda r: r['answer'])}/20 |")

    n_ans = defaultdict(int)
    for r in rows:
        n_ans[r["condition"]] += 1
    n_q = {"A+ retrieval": 20, "B-local retrieval": 23, "C retrieval": 20, "A+filter retrieval": 5, "B-global": n_ans["B-global"],
           **{f"{m} generation": n_ans[m] for m in METHODS if m != "B-global"}}
    cost = costs(trace, n_q)
    out += ["", "## Measured tokens", "", "| Item | Tokens | Per question (or per answer) |", "|---|---|---|"]
    out += [f"| {k} | {v:,} | {f'{p:,.0f}' if p else 'fixed per retrieval run'} |" for k, (v, p) in sorted(cost.items())]
    out += [f"| All calls in the pilot, checks included | {pilot.total_tokens():,} | |", "",
            "## Measured time per question (seconds, median)", "", "| Method | Retrieval | Generation |", "|---|---|---|"]
    for m in METHODS[:-1]:
        rs = [r for r in rows if r["condition"] == m]
        ret = median(sum(s["duration_s"] for s in r["retrieval_steps"] if "embed_nodes" not in s["name"]) for r in rs if r["run"] == 1)
        out.append(f"| {m} | {ret:.2f} | {median(r['gen_latency_s'] for r in rs):.2f} |")
    g = [r for r in rows if r["condition"] == "B-global"]
    if g:
        out.append(f"| B-global (map and reduce together) | - | {median(r['seconds'] for r in g):.1f} |")
        out += ["", "## B-global: projected and measured tokens", "", "| Question | Level | Projected | Measured | Ratio | Map calls | Empty map answers |",
                "|---|---|---|---|---|---|---|"]
        out += [f"| {r['qid']} | {r['level']} | {r['projected_tokens']:,} | {r['trace_tokens']:,} | {r['trace_tokens'] / r['projected_tokens']:.2f} | "
                f"{r['map_batches']} | {r['map_empty']} |" for r in g]

    per = lambda k: cost.get(k, (0, 0))[1] or 0  # noqa: E731
    nodes = cost.get("C node embedding", (0,))[0]
    simple = {"A+": FULL_Q * (per("A+ retrieval") + FULL_RUNS * per("A+ generation")),
              "A+filter (type 4 only)": FULL_PER_TYPE * (per("A+filter retrieval") + FULL_RUNS * per("A+filter generation")),
              "B-local": FULL_Q * (per("B-local retrieval") + FULL_RUNS * per("B-local generation")),
              "C, all questions in one retrieval run": nodes + FULL_Q * (per("C retrieval") + FULL_RUNS * per("C generation"))}
    base = sum(simple.values())
    left = FULL_CAP - pilot.total_tokens()  # the pilot counts towards the study's cap
    out += ["", f"## Projection for the full study ({FULL_Q} questions, {FULL_RUNS} runs)", "",
            f"Cap {FULL_CAP:,}, minus the pilot: {left:,} left. \"Fits\" below means within what is left.", "",
            "| Item | Tokens |", "|---|---|"] + [f"| {k} | {v:,.0f} |" for k, v in simple.items()] + [f"| Subtotal without B-global | {base:,.0f} |"]
    if g:
        level = g[0]["level"]
        proj = json.loads((pilot.OUT / "global_projection.json").read_text())
        ratio = mean(r["trace_tokens"] / r["projected_tokens"] for r in g)
        out += ["", f"B-global options, scaled by the measured / projected ratio at level {level} ({ratio:.2f}):", "",
                "| Community level | Tokens per question | 160 q x 3 runs | Total | 160 q x 1 run | Total | 40 type 3 q x 3 runs | Total | 40 type 3 q x 1 run | Total |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for lv, p in proj.items():
            one = p["total"] * ratio
            cells = []
            for n in (FULL_Q * 3, FULL_Q, FULL_PER_TYPE * 3, FULL_PER_TYPE):
                total = base + n * one
                cells += [f"{n * one / 1e6:.1f}M", f"{total / 1e6:.1f}M {'fits' if total <= left else 'over'}"]
            out.append(f"| {lv} | {one:,.0f} | " + " | ".join(cells) + " |")
    text = "\n".join(out) + "\n"
    (pilot.OUT / "tables.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
