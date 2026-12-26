"""From stored raw answers to scores and tables. No model call.

  full_report.py lines     coverage and answers without an answer line; loads no gold field (host)
  full_report.py score     raw answers -> formal/answers.jsonl (lab container; refuses while answers are missing)
  full_report.py doubtful  answers to read again -> work/pilot/full/to_read.md (host)
  full_report.py tables    formal/answers.jsonl + formal/doubtful.jsonl -> formal/full_tables.md (host)

`tables` needs the committed files only, so anybody can rebuild the tables.
"""
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_analysis as fa  # noqa: E402
import full_common as fc  # noqa: E402
import pilot  # noqa: E402
import scoring  # noqa: E402

SCORED = fc.HERE / "answers.jsonl"
DOUBTFUL = fc.HERE / "doubtful.jsonl"
TABLES = fc.HERE / "full_tables.md"
ORDER = ("A+", "A+filter", "B-local", "C", "B-global", "A-wide")
LABEL = {"direct_lookup": "1 direct lookup", "hidden_link": "2 hidden link", "aggregation": "3 list across articles",
         "constraint": "4 date or outlet limit"}


def raw_rows() -> list[dict]:
    return fc.stored(fc.ANSWERS) + fc.stored(fc.ANSWERS_GLOBAL)


def lines() -> None:
    rows = raw_rows()
    for m in ORDER:
        rs = [r for r in rows if r["condition"] == m]
        want = {q["id"] for q in fc.questions_of(m)}
        without = [r["qid"] for r in rs if not r["answer_has_line"]]
        print(f"{m:<9} answers {len(rs):>3} of {len(want):>3}  twice {len(rs) - len({r['qid'] for r in rs})}  "
              f"without an answer line {len(without)} {without}  finish {dict(Counter(r.get('finish_reason') for r in rs))}")


# ---------------------------------------------------------------- scoring
def tokens_by_question(trace: list[dict], questions: list[dict]) -> dict[tuple[str, str], int]:
    """(method, question) -> tokens of the calls the study's scripts made. A is the plain vector ranking, one
    query embedding that A+ and A-wide both need. GraphRAG's own query embeddings carry no question id and are
    matched by their text."""
    ids, by_text, out = {q["id"] for q in questions}, {q["question"]: q["id"] for q in questions}, Counter()
    for r in trace:
        if r.get("model_alias") == "embed-b":
            text = r["input"] if isinstance(r["input"], str) else r["input"][0]
            text = text["content"] if isinstance(text, dict) else text
            if text in by_text:
                out["B-local", by_text[text]] += pilot.tokens(r)
        elif r.get("qid") in ids and r.get("condition") in ("A", *ORDER):
            out[r["condition"], r["qid"]] += pilot.tokens(r)
    return out


def retrieval_seconds(rec: dict) -> float:
    return sum(s["duration_s"] for s in rec["steps"] if "cached" not in s["name"])


def expected_filter(constraint: dict) -> dict:
    return {"sources": constraint.get("outlets", []), "date_from": constraint.get("date_from"), "date_to": constraint.get("date_to")}


def score_all() -> None:
    from evidence import corrected_fields
    from filters import allowed_docs, same_filter

    digest = fc.assert_frozen()
    raw = {(r["condition"], r["qid"]): r for r in raw_rows()}
    short = {m: [q["id"] for q in fc.questions_of(m) if (m, q["id"]) not in raw] for m in ORDER}
    short = {m: ids for m, ids in short.items() if ids}
    pair_gap = set(short.get("B-global", [])) == set(short.get("A-wide", []))
    if short and not ("--cap-reached" in sys.argv and set(short) == {"B-global", "A-wide"} and pair_gap):
        raise SystemExit(f"answers are missing, nothing scored: {short}")
    last = max(r["stored_utc"] for r in raw.values())
    fc.append(fc.OUT / "scoring.jsonl", {"last_answer_stored": last, "scoring_started": fc.now(), "answers": len(raw), "missing": short})

    chunks = pilot.load_jsonl(pilot.ROOT / "data/chunks.jsonl")
    articles = pilot.load_jsonl(pilot.ROOT / "data/articles.jsonl")
    qs = {q["id"]: q for q in pilot.load_jsonl(fc.QUESTIONS)}
    recs = {(m, r["qid"]): r for m in ("A", "A+", "A+filter", "B-local", "C") for r in fc.stored(fc.RETRIEVAL / f"{m}.jsonl")}
    used = tokens_by_question(pilot.trace_rows(), list(qs.values()))
    rows = []
    for (method, qid), r in sorted(raw.items(), key=lambda x: (ORDER.index(x[0][0]), list(qs).index(x[0][1]))):
        q = qs[qid]
        if r["questions_sha256"] != digest:
            raise SystemExit(f"{method} {qid} was answered with another question file")
        row = {"qid": qid, "type": q["type"], "method": method, "question": q["question"], "answer_line": r["answer_line"],
               "has_answer_line": int(r["answer_has_line"]), "score": scoring.score(q, r["answer_line"])}
        if q["type"] == "aggregation":
            s = scoring.score_list(r["answer_line"], q["gold_items"], q["optional_items"])
            row.update({k: s[k] for k in ("precision", "recall", "list_found", "list_wrong", "list_optional")})
        if method == "A-wide":
            row["evidence"] = [int(bool(set(pilot.chunks_with_fact(e["fact"], e["doc_id"], chunks)) & set(r["chunks"]))) for e in q["evidence"]]
        elif method != "B-global":
            row["evidence"] = corrected_fields(r["context"], q)["facts_reached"]
        if q["type"] == "hidden_link":
            row.update({f"{e['role']}_reached": hit for e, hit in zip(q["evidence"], row["evidence"])})
        if method == "A+filter":
            f = recs[method, qid]["filter"]
            row["filter_as_expected"] = int(same_filter(expected_filter(q["constraint"]), f))
            row["filter_same_articles"] = int(bool(f) and allowed_docs(f, articles) == allowed_docs(expected_filter(q["constraint"]), articles))
        if method in ("B-global", "A-wide"):
            ranking = method == "A-wide"
            row["tokens"] = r["trace_tokens"] + (used["A", qid] if ranking else 0)
            row["seconds"] = round(r["seconds"] + (retrieval_seconds(recs["A", qid]) if ranking else 0), 2)
            row.update({"table_tokens": r["table_tokens"], "batches": r["map_batches"], "empty_map_answers": r["map_empty"],
                        "chunks_read": len(r["chunks"]) if ranking else None})
        else:
            row["tokens"] = used[method, qid] + (used["A", qid] if method == "A+" else 0)
            row["seconds"] = round(retrieval_seconds(recs[method, qid]) + r["gen_latency_s"], 2)
            row["context_tokens"] = r["context_tokens"]
        row["questions_sha256"] = digest
        rows.append(row)
    pilot.dump_jsonl(SCORED, rows)
    print(f"scored {len(rows)} answers; last answer stored {last}")


# ---------------------------------------------------------------- doubtful scores
def near_miss(row: dict, n_gold: int) -> bool:
    """A failed list that would pass if one of its wrong items counted as right, either as a further gold item
    or as an optional one."""
    found, wrong = len(row["list_found"]), len(row["list_wrong"])
    if row["score"] or not wrong:
        return False
    ok = lambda f, w: f + w > 0 and f / (f + w) >= scoring.THRESHOLD and f / n_gold >= scoring.THRESHOLD  # noqa: E731
    return ok(min(found + 1, n_gold), wrong - 1) or ok(found, wrong - 1)


def to_read() -> None:
    rows, qs = pilot.load_jsonl(SCORED), {q["id"]: q for q in pilot.load_jsonl(fc.QUESTIONS)}
    out = []
    for qid, q in qs.items():
        mine = [r for r in rows if r["qid"] == qid and not r["score"]]
        if q["type"] == "aggregation":
            mine = [r for r in mine if near_miss(r, len(q["gold_items"]))]
        if not mine:
            continue
        gold = "; ".join(g["name"] for g in q["gold_items"]) if q["type"] == "aggregation" else f"{q['answer']} {q['aliases']}"
        out += [f"{qid} {q['type']}: {q['question']}", f"  gold: {gold}"]
        for r in mine:
            extra = f"   wrong: {r['list_wrong']}  P {r['precision']} R {r['recall']}" if q["type"] == "aggregation" else ""
            out.append(f"  {r['method']:<9}{r['answer_line'][:400]}{extra}")
    path = fc.OUT / "to_read.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"{sum(l.startswith('  ') and not l.startswith('  gold') for l in out)} answers -> {path.relative_to(pilot.ROOT)}")


# ---------------------------------------------------------------- tables
def table(head: list[str], body: list[list]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in body), ""]


def signed(x) -> str:
    return f"{float(x):+.3f}"


def interval(ci) -> str:
    return f"[{ci[0]:.3f}, {ci[1]:.3f}]"


def p_text(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def decision_rows(rows: list[dict], decisions: dict) -> list[list]:
    body = []
    for t, d in decisions.items():
        c = d["tests"][d["shown"], "A+"]
        body.append([LABEL[t], f"**{d['verdict']}**", f"{d['shown']} minus A+: {signed(c['difference'])} [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}]",
                     f"{d['cost_ratio']:.2f}"])
    return body


def test_rows(tests: dict) -> list[list]:
    return [[f"{c['a']} minus {c['b']}", c["n"], f"{c['correct_a']} / {c['correct_b']}", f"{c['only_a']} / {c['only_b']}",
             signed(c["difference"]), f"[{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}]", p_text(c["p"]), p_text(c["p_holm"]),
             "yes" if c["passes"] else "no"] for c in tests.values()]


def build(rows: list[dict], doubtful: list[dict]) -> str:
    types = [t for t in pilot.TYPES if any(r["type"] == t for r in rows)]
    decisions = {t: fa.decide(rows, t) for t in types}
    pick = lambda t, m: [r for r in rows if r["type"] == t and r["method"] == m]  # noqa: E731
    present = lambda t: [m for m in ORDER if pick(t, m)]  # noqa: E731
    out = ["# Tables of the full study", "", "Built from `answers.jsonl` and `doubtful.jsonl` by `full_report.py tables`, without a model call.", "",
           "## Decision", "", "The accuracy difference is that of the graph method that did best against A+. Cost ratio: its median tokens "
           "per question divided by those of A+, without building the index.", ""]
    out += table(["Question type", "Recommendation", "Accuracy difference [95% interval]", "Cost ratio"], decision_rows(rows, decisions))

    out += ["## Accuracy and cost per question", ""]
    body = []
    for t in types:
        for m in present(t):
            a, rs = fa.accuracy(rows, t, m), pick(t, m)
            pr = [f"{mean(r[k] for r in rs):.3f}" for k in ("precision", "recall")] if t == "aggregation" else ["", ""]
            body.append([LABEL[t], m, f"{a['k']}/{a['n']}", f"{a['k'] / a['n']:.3f} {interval(a['ci'])}", *pr,
                         f"{median(r['tokens'] for r in rs):,.0f}", f"{median(r['seconds'] for r in rs):.1f}"])
    out += table(["Type", "Method", "Correct", "Accuracy [95% Wilson]", "Mean precision", "Mean recall", "Tokens (median)", "Seconds (median)"], body)

    out += ["## Tests", "", "Exact McNemar test on paired questions, Holm correction within each type. Interval: percentile bootstrap, "
            "10,000 resamples. Clear gain: at least 0.20 more accurate and corrected p below 0.05.", ""]
    head = ["Comparison", "Questions", "Correct", "Only the first / only the second correct", "Difference", "95% interval", "p", "p (Holm)", "Clear gain"]
    for t in types:
        out += [f"### Type {LABEL[t]}", ""] + table(head, test_rows(decisions[t]["tests"]))
        if decisions[t]["extra"]:
            out += ["Corrected apart; these can only take a recommendation away:", ""] + table(head, test_rows(decisions[t]["extra"]))
            c = fa.compare(rows, t, "A-wide", "A+")
            out += [f"A-wide minus A+, for reading only: {signed(c['difference'])} [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}].", ""]

    link = [m for m in present("hidden_link")]
    if link:
        out += ["## Type 2: what reached the context", "", "Correct answers / questions in each case.", ""]
        cases = [("both", 1, 1), ("clue only", 1, 0), ("answer only", 0, 1), ("neither", 0, 0)]
        body = []
        for m in link:
            rs = pick("hidden_link", m)
            cell = lambda c, a: (lambda x: f"{sum(r['score'] for r in x)} / {len(x)}")([r for r in rs if (r["clue_reached"], r["answer_reached"]) == (c, a)])  # noqa: E731
            body.append([m, sum(r["clue_reached"] for r in rs), sum(r["answer_reached"] for r in rs), *(cell(c, a) for _, c, a in cases)])
        out += table(["Method", "Clue reached", "Answer sentence reached", *(n for n, _, _ in cases)], body)

    out += ["## Evidence sentences that reached the context", "", "Mean share per question. Not defined for B-global, which reads summaries. "
            "A-wide is checked by chunk, the others by sentence.", ""]
    out += table(["Method", *(LABEL[t] for t in types)],
                 [[m, *(f"{mean(mean(r['evidence']) for r in pick(t, m)):.3f}" if pick(t, m) else "" for t in types)] for m in ORDER if m != "B-global"])

    pairs = [(b, a) for b in pick("aggregation", "B-global") for a in pick("aggregation", "A-wide") if a["qid"] == b["qid"]]
    if pairs:
        out += ["## Token parity of B-global and A-wide", ""]
        out += table(["Question", "B-global table tokens", "A-wide table tokens", "Difference", "Batches", "Chunks read by A-wide", "Empty map answers"],
                     [[b["qid"], f"{b['table_tokens']:,}", f"{a['table_tokens']:,}", f"{100 * (a['table_tokens'] - b['table_tokens']) / b['table_tokens']:+.3f}%",
                       f"{b['batches']} / {a['batches']}", a["chunks_read"], f"{b['empty_map_answers']} / {a['empty_map_answers']}"] for b, a in pairs])

    out += ["## Coverage", ""]
    body = []
    for m in ORDER:
        rs = [r for r in rows if r["method"] == m]
        body.append([m, len(rs), sum(not r["has_answer_line"] for r in rs),
                     f"{sum(r['empty_map_answers'] for r in rs)} of {sum(r['batches'] for r in rs)}" if m in ("B-global", "A-wide") and rs else ""])
    out += table(["Method", "Answers", "Without an answer line (count as wrong)", "Empty or unreadable map answers"], body)
    fs = pick("constraint", "A+filter")
    if fs:
        out += [f"The model read the filter as expected on {sum(r['filter_as_expected'] for r in fs)} of {len(fs)} questions; "
                f"on {sum(r['filter_same_articles'] for r in fs)} the filter left the same articles as the expected one.", ""]

    out += ["## Doubtful scores", "", "No score was changed.", ""]
    if doubtful:
        now = {(r["qid"], r["method"]): r["score"] for r in rows}
        line = {(r["qid"], r["method"]): r["answer_line"] for r in rows}
        out += table(["Question", "Method", "Score", "Answer line", "Reason"],
                     [[d["qid"], d["method"], now[d["qid"], d["method"]], line[d["qid"], d["method"]][:200].replace("|", "/"), d["reason"]] for d in doubtful])
        other = {t: fa.decide(fa.flip(rows, doubtful), t) for t in types}
        changed = [f"{LABEL[t]}: \"{decisions[t]['verdict']}\" would become \"{other[t]['verdict']}\"" for t in types
                   if other[t]["verdict"] != decisions[t]["verdict"]]
        out += ["With all of them scored the other way: " + ("; ".join(changed) if changed else "no decision changes") + ".", ""]
    else:
        out += ["None.", ""]

    out += ["## Every question", "", "1 = correct, 0 = wrong.", ""]
    by = {(r["qid"], r["method"]): r["score"] for r in rows}
    seen = dict.fromkeys((r["qid"], r["type"]) for r in rows)
    out += table(["Question", "Type", *ORDER], [[q, LABEL[t], *(by.get((q, m), "") for m in ORDER)] for q, t in seen])
    return "\n".join(out)


def tables() -> None:
    TABLES.write_text(build(pilot.load_jsonl(SCORED), fc.stored(DOUBTFUL)), encoding="utf-8")
    print(f"wrote {TABLES.name}")


if __name__ == "__main__":
    fc.assert_frozen()
    {"lines": lines, "score": score_all, "doubtful": to_read, "tables": tables}[sys.argv[1]]()
