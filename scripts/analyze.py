"""Summary statistics, pre-specified comparisons, validity gates and costs for the cross-document study.

Inputs: results/raw.jsonl (answers + scores), work/retrieval/*.jsonl, results/traces.jsonl, data/*.
Outputs: results/summary.json, results/summary.md.

Usage (host or lab container): python3 scripts/analyze.py
"""
import gzip
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STUDY / "scripts"))
from stats import fmt_p, mcnemar_exact, percentile, wilson  # noqa: E402

EXP = json.loads((STUDY / "experiment.json").read_text(encoding="utf-8"))
CONDS = [c["id"] for c in EXP["conditions"]]
CAP = EXP["design"]["context_token_cap"]
TYPES = ["inference", "comparison", "temporal", "null"]
C_STATS = json.loads((STUDY / "work/kg/C.stats.json").read_text())        # started_utc: skips the C pilot calls
B_STATS = json.loads((STUDY / "work/graphrag/index_stats.json").read_text())  # finished_utc: later embed-b calls are queries
LEARN_STATS = json.loads((STUDY / "work/ontology/learn_stats.json").read_text())


def load(p: Path) -> list[dict]:
    gz = p.with_name(p.name + ".gz")  # the published trace is gzipped (over GitHub's 100 MB file limit)
    text = p.read_text(encoding="utf-8") if p.exists() else gzip.decompress(gz.read_bytes()).decode("utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def rate(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None, "ci": [lo, hi]}


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def main() -> None:
    rows = load(STUDY / "results/raw.jsonl")
    qs = {q["id"]: q for q in load(STUDY / "data/dataset.jsonl")}
    chunks = load(STUDY / "data/chunks.jsonl")
    by = {(r["condition"], r["qid"]): r for r in rows}
    out: dict = {"n_questions": len(qs), "conditions": CONDS}

    # ---- per-condition metrics
    per = {}
    for c in CONDS:
        rs = [r for r in rows if r["condition"] == c]
        nn = [r for r in rs if r["type"] != "null"]
        correct = [r for r in rs if r["strict"]]
        steps = [sum(s["duration_s"] for s in r["retrieval_steps"] if "cached" not in s["name"]) for r in rs]
        gl = [r["gen_latency_s"] for r in rs]
        per[c] = {
            "strict": rate(sum(r["strict"] for r in rs), len(rs)),
            "official": rate(sum(r["official"] for r in rs), len(rs)),
            "strict_by_type": {t: rate(sum(r["strict"] for r in rs if r["type"] == t),
                                       sum(1 for r in rs if r["type"] == t)) for t in TYPES},
            "evidence_recall": mean([r["evidence_recall"] for r in nn]),
            "evidence_recall_by_type": {t: mean([r["evidence_recall"] for r in nn if r["type"] == t]) for t in TYPES[:3]},
            "evidence_complete": rate(sum(r["evidence_complete"] for r in nn), len(nn)),
            "hits@4": mean([r["hits@4"] for r in nn]), "hits@10": mean([r["hits@10"] for r in nn]),
            "map@10": mean([r["map@10"] for r in nn]), "mrr@10": mean([r["mrr@10"] for r in nn]),
            "null_abstain": rate(sum(r["abstained"] for r in rs if r["type"] == "null"),
                                 sum(1 for r in rs if r["type"] == "null")),
            "false_abstain": rate(sum(r["abstained"] for r in nn), len(nn)),
            "cites_gold_when_correct_nonnull": rate(sum(r["cites_gold"] for r in correct if r["type"] != "null"),
                                                    sum(1 for r in correct if r["type"] != "null")),
            "has_valid_citation": rate(sum(bool(r["citations_valid"]) for r in rs), len(rs)),
            "context_tokens_mean": mean([r["context_tokens"] for r in rs]),
            "query_retrieval_s_median": percentile(steps, 50),
            "gen_latency_s_median": percentile(gl, 50),
            "gen_prompt_tokens_mean": mean([r["gen_usage"]["prompt_tokens"] for r in rs]),
            "gen_completion_tokens_mean": mean([r["gen_usage"]["completion_tokens"] for r in rs]),
            "gen_reasoning_tokens_mean": mean([(r["gen_usage"].get("completion_tokens_details") or {}).get("reasoning_tokens") or 0 for r in rs]),
        }
    out["per_condition"] = per

    # ---- majority-answer baseline (predict the most frequent gold answer of each type)
    maj = {}
    for t in TYPES:
        golds = [q["answer"].strip().lower() for q in qs.values() if q["type"] == t]
        top, k = Counter(golds).most_common(1)[0]
        maj[t] = {"answer": top, "k": k, "n": len(golds)}
    out["majority_baseline"] = {"by_type": maj, "overall": rate(sum(v["k"] for v in maj.values()), len(qs))}

    # ---- pre-specified comparisons: exact McNemar, Holm within each family
    fams = {}
    for metric, key, subset in [("strict accuracy", "strict", None), ("evidence complete", "evidence_complete", "nonnull")]:
        res = []
        for a, b in EXP["comparisons"]:
            ids = [q for q in qs if subset is None or qs[q]["type"] != "null"]
            xa = [by[(a, q)][key] for q in ids]
            xb = [by[(b, q)][key] for q in ids]
            only_a = sum(1 for x, y in zip(xa, xb) if x and not y)
            only_b = sum(1 for x, y in zip(xa, xb) if y and not x)
            res.append({"a": a, "b": b, "n": len(ids), "rate_a": sum(xa) / len(ids), "rate_b": sum(xb) / len(ids),
                        "only_a": only_a, "only_b": only_b, "p": mcnemar_exact(only_a, only_b)})
        for r, p in zip(res, holm([r["p"] for r in res])):
            r["p_holm"] = p
            r["p_fmt"], r["p_holm_fmt"] = fmt_p(r["p"]), fmt_p(p)
            r["significant_holm_0.05"] = p < 0.05
        fams[metric] = res
    out["comparisons"] = fams

    # ---- costs from the gateway traces
    tr = load(STUDY / "results/traces.jsonl")

    def agg(sel):
        xs = [t for t in tr if sel(t)]
        return {"calls": len(xs), "failed": sum(1 for t in xs if not t["ok"]),
                "prompt_tokens": sum(t.get("prompt_tokens") or 0 for t in xs),
                "completion_tokens": sum(t.get("completion_tokens") or 0 for t in xs),
                "reasoning_tokens": sum(t.get("reasoning_tokens") or 0 for t in xs),
                "first": min((t["ts"] for t in xs), default=None), "last": max((t["ts"] for t in xs), default=None)}

    stats_c = C_STATS
    stats_cf = json.loads((STUDY / "work/kg/C-free.stats.json").read_text())
    out["indexing"] = {
        "A/A+": {"embed": agg(lambda t: t["model_alias"] == "embed" and t.get("condition") == "A" and t.get("phase") == "index")},
        "B": {"extract+summaries+reports": agg(lambda t: t["model_alias"] == "extract-b"),
              "embed": agg(lambda t: t["model_alias"] == "embed-b" and t["ts"] < B_STATS["finished_utc"]),
              "wall_s": B_STATS["seconds"]},
        "C (shared by C-nochunk, C+meta)": {"extract": agg(lambda t: t["model_alias"] == "extract-c"
                                                           and t["ts"] >= C_STATS["started_utc"]),
                                            "wall_s": stats_c["seconds"], "failed_chunks": len(stats_c["failed_chunks"])},
        "C-free": {"extract": agg(lambda t: t["model_alias"] == "extract-cfree"), "wall_s": stats_cf["seconds"],
                   "failed_chunks": len(stats_cf["failed_chunks"])},
        "ontology learner (C only)": {"extract": agg(lambda t: t["model_alias"] == "extract-onto"), "wall_s": LEARN_STATS["seconds"]},
        "node embeddings at first query": {c: agg(lambda t, c=c: t["model_alias"] == "embed" and t.get("condition") == c
                                                  and t.get("phase") == "index")
                                           for c in ("C", "C-free", "C-nochunk", "C+meta")},
    }

    # ---- validity gates
    gates = {}
    sums = {}
    for line in (STUDY / "data/subset.sha256").read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 64:
            sums[parts[1]] = parts[0] == hashlib.sha256((STUDY / "data" / parts[1]).read_bytes()).hexdigest()
    gates["subset_frozen"] = {"pass": all(sums.values()) and len(sums) == 4, "detail": sums}
    nonnull = [q for q in qs.values() if q["type"] != "null"]
    gates["gold_mapped"] = {"pass": all(q["gold_chunks"] for q in nonnull),
                            "detail": f"{sum(1 for q in nonnull if q['gold_chunks'])}/{len(nonnull)} non-null questions mapped"}
    missing = [(c, q) for c in CONDS for q in qs if (c, q) not in by]
    ret_counts = {c: len(load(STUDY / f"work/retrieval/{c}.jsonl")) for c in CONDS}
    gates["complete"] = {"pass": not missing and len(rows) == len(CONDS) * len(qs)
                         and all(v == len(qs) for v in ret_counts.values()),
                         "detail": {"rows": len(rows), "missing": missing[:10], "retrieval_records": ret_counts}}
    no_prov, reports = Counter(), Counter()
    for c in CONDS:
        for rec in load(STUDY / f"work/retrieval/{c}.jsonl"):
            for it in rec["items"]:
                if it["id"].startswith("rep"):
                    reports[c] += 1
                elif not it["source_chunks"]:
                    no_prov[c] += 1
    gates["provenance"] = {"pass": not no_prov, "detail": {"items_without_chunk": dict(no_prov),
                           "community_reports_excluded": dict(reports),
                           "note": "B community reports summarise a whole community and have no single-chunk "
                                   "provenance; a citation of a report never counts as citing a gold chunk."}}
    over = [(r["condition"], r["qid"], r["context_tokens"]) for r in rows if r["context_tokens"] > CAP]
    gates["context_cap"] = {"pass": not over, "detail": {"over_cap": over[:10], "max": max(r["context_tokens"] for r in rows)}}
    bad = [(r["condition"], r["qid"]) for r in rows if not r["answer_has_line"] or r["answer_leak"]]
    gates["answers_clean"] = {"pass": not bad, "detail": {"bad": bad}}
    # random pick: same number of chunks as A put in context, seed 42, 200 draws per question
    rng = random.Random(EXP.get("seed", 42))
    squash = lambda s: "".join(s.split())
    texts = [squash(c["text"]) for c in chunks]
    rand = []
    for q in nonnull:
        k = by[("A", q["id"])]["context_items_used"]
        facts = [squash(e["fact"]) for e in q["evidence"]]
        hits = 0
        for _ in range(200):
            pick = "".join(rng.sample(texts, k))
            hits += sum(f in pick for f in facts) / len(facts)
        rand.append(hits / 200)
    gates["baseline_sane"] = {"pass": per["A"]["evidence_recall"] > mean(rand),
                              "detail": {"A_evidence_recall": per["A"]["evidence_recall"], "random_same_size": mean(rand)}}
    nolog = [t for t in tr if t["ok"] and (t.get("latency_s") is None or t.get("prompt_tokens") is None)]
    gates["costs_logged"] = {"pass": not nolog, "detail": {"calls": len(tr), "ok_calls_missing_latency_or_tokens": len(nolog),
                                                           "failed_calls": sum(1 for t in tr if not t["ok"])}}
    out["validity_gates"] = gates

    # ---- error causes: every strict miss, classified mechanically by answer kind x evidence in context
    def cause(r):
        ev = "all facts" if r["evidence_complete"] else ("some facts" if r["evidence_recall"] else "no fact")
        return f"{'abstained' if r['abstained'] else 'wrong answer'}, {ev} in context"
    causes = {c: {r["qid"]: cause(r) for r in rows if r["condition"] == c and not r["strict"]} for c in CONDS}
    (STUDY / "results/error_causes.json").write_text(json.dumps(causes, indent=2) + "\n", encoding="utf-8")
    out["error_causes"] = {c: dict(Counter(v.values()).most_common()) for c, v in causes.items()}

    (STUDY / "results/summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (STUDY / "results/summary.md").write_text(to_md(out), encoding="utf-8")
    print(to_md(out))


def f(x, d=2):
    return "-" if x is None else f"{x:.{d}f}"


def fr(r):
    return f"{r['rate']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]" if r["n"] else "-"


def to_md(o) -> str:
    L = ["# Summary (generated by scripts/analyze.py)", "",
         "## Validity gates", "", "| Gate | Pass | Detail |", "|---|---|---|"]
    for g, v in o["validity_gates"].items():
        L.append(f"| {g} | {'PASS' if v['pass'] else 'FAIL'} | {json.dumps(v['detail'], ensure_ascii=False)[:300]} |")
    L += ["", "## Answers (strict accuracy, Wilson 95% CI; n = 80, 20 per type)", "",
          "| Condition | Strict | Official | Inference | Comparison | Temporal | Null (abstain) |", "|---|---|---|---|---|---|---|"]
    for c, p in o["per_condition"].items():
        bt = p["strict_by_type"]
        L.append(f"| {c} | {fr(p['strict'])} | {f(p['official']['rate'])} | {f(bt['inference']['rate'])} | "
                 f"{f(bt['comparison']['rate'])} | {f(bt['temporal']['rate'])} | {f(bt['null']['rate'])} |")
    mb = o["majority_baseline"]
    L.append(f"| majority answer | {fr(mb['overall'])} | | " + " | ".join(
        f"{v['k'] / v['n']:.2f} ('{v['answer'][:20]}')" for v in mb["by_type"].values()) + " |")
    L += ["", "## Retrieval (non-null questions, n = 60)", "",
          "| Condition | Evidence recall in context | All facts in context | Hits@4 | Hits@10 | MAP@10 | MRR@10 |",
          "|---|---|---|---|---|---|---|"]
    for c, p in o["per_condition"].items():
        L.append(f"| {c} | {f(p['evidence_recall'])} | {fr(p['evidence_complete'])} | {f(p['hits@4'])} | "
                 f"{f(p['hits@10'])} | {f(p['map@10'])} | {f(p['mrr@10'])} |")
    L += ["", "## Citations and abstention", "",
          "| Condition | Valid citation | Cites gold when correct (non-null) | Abstains on null | Abstains on answerable |",
          "|---|---|---|---|---|"]
    for c, p in o["per_condition"].items():
        L.append(f"| {c} | {f(p['has_valid_citation']['rate'])} | {fr(p['cites_gold_when_correct_nonnull'])} | "
                 f"{f(p['null_abstain']['rate'])} | {f(p['false_abstain']['rate'])} |")
    for fam, res in o["comparisons"].items():
        L += ["", f"## Pre-specified comparisons: {fam} (exact McNemar, Holm over 6)", "",
              "| A | B | rate A | rate B | only A | only B | p | p (Holm) |", "|---|---|---|---|---|---|---|---|"]
        for r in res:
            L.append(f"| {r['a']} | {r['b']} | {r['rate_a']:.2f} | {r['rate_b']:.2f} | {r['only_a']} | {r['only_b']} | "
                     f"{r['p_fmt']} | {r['p_holm_fmt']} |")
    L += ["", "## Error causes (strict misses; full list in results/error_causes.json)", ""]
    for c, v in o["error_causes"].items():
        L.append(f"- **{c}** ({sum(v.values())} misses): " + "; ".join(f"{k} {n}" for k, n in v.items()))
    L += ["", "## Query cost (medians / means per question)", "",
          "| Condition | Context tokens | Retrieval s (median) | Generation s (median) | Gen prompt tok | Gen completion tok | of which reasoning |",
          "|---|---|---|---|---|---|---|"]
    for c, p in o["per_condition"].items():
        L.append(f"| {c} | {f(p['context_tokens_mean'], 0)} | {f(p['query_retrieval_s_median'])} | {f(p['gen_latency_s_median'])} | "
                 f"{f(p['gen_prompt_tokens_mean'], 0)} | {f(p['gen_completion_tokens_mean'], 0)} | {f(p['gen_reasoning_tokens_mean'], 0)} |")
    L += ["", "## Indexing cost", "", "```", json.dumps(o["indexing"], indent=1), "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
