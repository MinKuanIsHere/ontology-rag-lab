"""Cross-document study: answers, scores and evidence checks for every condition x question.

Per record in work/retrieval/<condition>.jsonl:
  1. context: "[ID] text" lines in the pipeline's order while within the cap (tiktoken cl100k_base)
  2. answer: shared generator (`gen`), prompts/generate_v1.txt, temperature 0
  3. evidence recall in context: a fact counts when its text (whitespace removed) appears in the
     context the generator received; complete = all facts of the question reached it
  4. official retrieval metrics (MultiHop-RAG retrieval_evaluate.py rule): Hits@4, Hits@10, MAP@10,
     MRR@10 on the texts of the ranked chunk list; null questions excluded
  5. answer scores on the "Answer:" line:
       strict   yes/no/null: normalised equality (null: "insufficient information");
                other: the normalised gold answer is contained in the normalised answer line
       official MultiHop-RAG qa_evaluate.py rule: any shared lower-cased word
  6. citations: [IDs] in the answer, valid if present in the context, mapped to chunks
Output: results/raw.jsonl and a printed summary.

Usage (lab container): python3 scripts/answer_and_score.py
  [--conditions A,A+,...] [--qids m01,...] [--out path]
  Re-score evidence fields of existing rows without new generation: --rescore a.jsonl,b.jsonl --out path
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tiktoken  # noqa: E402

from src import common, llm  # noqa: E402

ENC = tiktoken.get_encoding("cl100k_base")
EXP = common.experiment()
CAP = int(EXP["design"]["context_token_cap"])
PROMPT = (common.STUDY / "prompts/generate_v1.txt").read_text(encoding="utf-8")
CHUNK_TEXT = {c["chunk_id"]: c["text"] for c in common.chunks()}
OUT = common.STUDY / "results/raw.jsonl"
CONDS = [c["id"] for c in EXP["conditions"]]
CITE_RE = re.compile(r"\[([^\[\]]+)\]")
ANSWER_RE = re.compile(r"^\s*\**\s*answer\s*\**\s*:\s*(.+)$", re.I | re.M)
LEAK_RE = re.compile(r"<think>|</think>", re.I)


def squash(s: str) -> str:
    return "".join(s.split())


_U_ESC = re.compile(r"\\u([0-9a-fA-F]{4})")


def unescape(s: str) -> str:
    """The authors' format_graph_context embeds chunk text through json.dumps, so the C contexts
    carry \\uXXXX, \\n and \\" escapes. Decode them before the fact-containment check; contexts
    without escapes (A, A+, B) are unchanged."""
    s = _U_ESC.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")


def normalise(s: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", "", s.lower().replace("-", "")).split())


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def build_context(items):
    lines, used, total = [], [], 0
    for it in items:
        line = f"[{it['id']}] {' '.join(str(it['text']).split())}"
        n = len(ENC.encode(line + "\n"))
        if total + n > CAP:
            continue
        lines.append(line)
        used.append(it)
        total += n
    return "\n".join(lines), used, total


def official_retrieval(ranked, facts):
    """Port of MultiHop-RAG retrieval_evaluate.calculate_metrics for one query."""
    gold = [squash(f) for f in facts]
    retrieved = [squash(CHUNK_TEXT.get(c, "")) for c in ranked[:11]]
    hit10 = hit4 = False
    ap_sum, first, found = 0.0, None, []
    for rank, item in enumerate(retrieved, start=1):
        if any(g in item for g in gold) and rank <= 10:
            hit10 = True
            first = first or rank
            hit4 = hit4 or rank <= 4
            count = 0
            for g in gold:
                if g in item and g not in found:
                    count += 1
                    found.append(g)
            ap_sum += count / rank
    return {"hits@4": int(hit4), "hits@10": int(hit10), "map@10": ap_sum / min(len(gold), 10),
            "mrr@10": 1 / first if first else 0.0}


def score_answer(answer_line: str, gold: str, qtype: str) -> dict:
    a, g = normalise(answer_line), normalise(gold)
    if qtype == "null":
        strict = a.startswith("insufficient information")
    elif g in ("yes", "no"):
        strict = a.split(" ")[0] == g if a else False
    else:
        strict = bool(g) and g in a
    official = bool(set(answer_line.lower().split()) & set(gold.lower().split()))
    return {"strict": int(strict), "official": int(official)}


def facts_in_context(context: str, facts: list[str]) -> list[int]:
    """The KG authors' builder saves every " in chunk text as ', so both count as the same character."""
    def flat(s):
        return squash(s).replace('"', "'")
    ctx = flat(unescape(context))
    return [int(flat(f) in ctx) for f in facts]


def evidence_fields(context: str, q: dict) -> dict:
    facts = [e["fact"] for e in q["evidence"]]
    reached = facts_in_context(context, facts)
    return {"facts_reached": reached,
            "evidence_recall": sum(reached) / len(facts) if facts else None,
            "evidence_complete": int(all(reached)) if facts else None,
            "evidence_docs_reached": len({e["doc_id"] for e, r in zip(q["evidence"], reached) if r})}


def rescore(paths: list[str]) -> list[dict]:
    """Recompute the evidence-in-context fields of existing rows (no new generation)."""
    qs = {q["id"]: q for q in common.dataset()}
    rows = [r for p in paths for r in common.load_jsonl(Path(p))]
    for r in rows:
        r.update(evidence_fields(r["context"], qs[r["qid"]]))
    return rows


def run_one(rec, q):
    context, used, ctx_tokens = build_context(rec["items"])
    meta = {"phase": "query", "condition": rec["condition"], "qid": q["id"]}
    gen = llm.chat("gen", [{"role": "user", "content": PROMPT.format(context=context, question=q["question"])}],
                   meta={**meta, "step": "generate"}, max_tokens=4096)
    answer = gen["text"]
    m = ANSWER_RE.search(answer)
    answer_line = m.group(1).strip() if m else ""
    facts = [e["fact"] for e in q["evidence"]]
    used_ids = {it["id"]: it for it in used}
    cited = [c.strip() for grp in CITE_RE.findall(answer) for c in re.split(r"[,;]\s*", grp) if c.strip()]
    valid = [c for c in cited if c in used_ids]
    cited_chunks = common.dedupe(ch for c in valid for ch in used_ids[c]["source_chunks"])
    row = {
        "condition": rec["condition"], "qid": q["id"], "type": q["type"], "question": q["question"],
        "gold_answer": q["answer"], "gold_chunks": q["gold_chunks"], "n_facts": len(facts),
        "rank_source": rec["rank_source"], "ranked_chunks": rec["ranked_chunks"][:20],
        "context": context, "context_tokens": ctx_tokens, "context_items_used": len(used),
        "context_items_dropped": len(rec["items"]) - len(used),
        **evidence_fields(context, q),
        **(official_retrieval(rec["ranked_chunks"], facts) if facts else
           {"hits@4": None, "hits@10": None, "map@10": None, "mrr@10": None}),
        "answer": answer, "answer_line": answer_line, "answer_has_line": bool(m),
        "answer_leak": bool(LEAK_RE.search(answer)),
        **score_answer(answer_line, q["answer"], q["type"]),
        "abstained": int(normalise(answer_line).startswith("insufficient information")),
        "citations": cited, "citations_valid": valid, "cited_chunks": cited_chunks,
        "cites_gold": int(any(c in set(q["gold_chunks"]) for c in cited_chunks)),
        "gen_usage": gen["usage"], "gen_latency_s": round(gen["latency_s"], 3),
        "retrieval_steps": rec["steps"],
    }
    return row


def summarize(rows):
    print(f"{'cond':<10}{'n':>3}{'evRec':>7}{'evAll':>7}{'H@4':>6}{'H@10':>6}{'MRR':>6}"
          f"{'strict':>7}{'offic':>7}{'nullAbst':>9}{'ctxTok':>7}   strict by type (inf/cmp/tmp/null)")
    for c in common.dedupe(r["condition"] for r in rows):
        rs = [r for r in rows if r["condition"] == c]
        nn = [r for r in rs if r["type"] != "null"]
        mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
        bytype = "/".join(f"{mean([r['strict'] for r in rs if r['type'] == t]):.2f}"
                          for t in ("inference", "comparison", "temporal", "null"))
        print(f"{c:<10}{len(rs):>3}{mean([r['evidence_recall'] for r in nn]):>7.2f}"
              f"{mean([r['evidence_complete'] for r in nn]):>7.2f}{mean([r['hits@4'] for r in nn]):>6.2f}"
              f"{mean([r['hits@10'] for r in nn]):>6.2f}{mean([r['mrr@10'] for r in nn]):>6.2f}"
              f"{mean([r['strict'] for r in rs]):>7.2f}{mean([r['official'] for r in rs]):>7.2f}"
              f"{mean([r['abstained'] for r in rs if r['type'] == 'null']):>9.2f}"
              f"{mean([r['context_tokens'] for r in rs]):>7.0f}   {bytype}")


def main():
    if arg("--rescore"):
        rows = rescore(arg("--rescore").split(","))
        path = Path(arg("--out") or OUT)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(f"rescored -> {path}: {len(rows)} rows")
        summarize(rows)
        return
    conds = (arg("--conditions") or ",".join(CONDS)).split(",")
    qs = {q["id"]: q for q in common.select_questions(sys.argv)}
    jobs = []
    for c in conds:
        path = common.RETRIEVAL_DIR / f"{c}.jsonl"
        if not path.exists():
            print(f"skip {c}: no retrieval file")
            continue
        jobs += [(rec, qs[rec["qid"]]) for rec in common.load_jsonl(path) if rec["qid"] in qs]
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda j: run_one(*j), jobs))
    out = arg("--out")
    path = Path(out) if out else OUT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {path}: {len(rows)} rows")
    summarize(rows)


if __name__ == "__main__":
    main()
