"""Statistics and decision rules of the full study. Standard library only; works on the rows of answers.jsonl.

A row needs: qid, type, method, score (0 or 1), tokens. The rules were written before any answer was scored.
"""
from __future__ import annotations

import random
import sys
from fractions import Fraction
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_common as fc  # noqa: E402
from scripts.analyze import holm  # noqa: E402
from scripts.stats import mcnemar_exact, percentile, wilson  # noqa: E402

GRAPH = ("B-global", "B-local", "C")
FAMILIES = {"direct_lookup": [("B-local", "A+"), ("C", "A+")], "hidden_link": [("B-local", "A+"), ("C", "A+")],
            "aggregation": [("B-global", "A+"), ("B-global", "A-wide"), ("B-local", "A+"), ("C", "A+")],
            "constraint": [("B-local", "A+"), ("C", "A+")]}
EXTRA = [("B-local", "A-wide"), ("C", "A-wide")]  # type 3 only, corrected apart; can only take a recommendation away
CLEAR, SMALL, ALPHA = Fraction(1, 5), Fraction(1, 10), 0.05
RESAMPLES = 10_000


def scores(rows: list[dict], qtype: str, method: str) -> dict[str, int]:
    return {r["qid"]: r["score"] for r in rows if r["type"] == qtype and r["method"] == method}


def bootstrap(diffs: list[int], seed: int = fc.SEED, resamples: int = RESAMPLES) -> tuple[float, float]:
    """Percentile bootstrap of the mean paired difference; whole questions are drawn again."""
    rng, n = random.Random(seed), len(diffs)
    means = [sum(rng.choices(diffs, k=n)) / n for _ in range(resamples)]
    return percentile(means, 2.5), percentile(means, 97.5)


def compare(rows: list[dict], qtype: str, a: str, b: str) -> dict:
    """a minus b on the questions that both answered."""
    sa, sb = scores(rows, qtype, a), scores(rows, qtype, b)
    ids = sorted(set(sa) & set(sb))
    diffs = [sa[i] - sb[i] for i in ids]
    only_a, only_b = diffs.count(1), diffs.count(-1)
    return {"a": a, "b": b, "n": len(ids), "correct_a": sum(sa[i] for i in ids), "correct_b": sum(sb[i] for i in ids),
            "only_a": only_a, "only_b": only_b, "difference": Fraction(sum(diffs), len(ids)), "ci": bootstrap(diffs),
            "p": mcnemar_exact(only_a, only_b)}


def family(rows: list[dict], qtype: str, pairs: list[tuple[str, str]]) -> dict[tuple[str, str], dict]:
    out = [compare(rows, qtype, a, b) for a, b in pairs]
    for c, p in zip(out, holm([c["p"] for c in out])):
        c["p_holm"] = p
        c["passes"] = c["difference"] >= CLEAR and p < ALPHA
    return {(c["a"], c["b"]): c for c in out}


def decide(rows: list[dict], qtype: str) -> dict:
    """The decision rules to the letter. `shown` is the graph method with the largest difference from A+
    (the cheaper one on a tie): its difference and cost go into the decision table."""
    tests = family(rows, qtype, FAMILIES[qtype])
    extra = family(rows, qtype, EXTRA) if qtype == "aggregation" else {}
    against_plain = {a: c for (a, b), c in tests.items() if b == "A+"}
    cost = lambda m: median(r["tokens"] for r in rows if r["type"] == qtype and r["method"] == m)  # noqa: E731
    shown = max(against_plain, key=lambda m: (against_plain[m]["difference"], -cost(m)))
    passing = [m for m, c in against_plain.items() if c["passes"]]
    if passing and qtype == "aggregation":
        both = [m for m in passing if {**tests, **extra}[(m, "A-wide")]["passes"]]
        verdict = f"Use a graph ({', '.join(both)})" if both else "Needs to read more, not a graph"
    elif passing:
        verdict = f"Use a graph ({', '.join(passing)})"
        if qtype == "constraint":
            filtered = sum(scores(rows, qtype, "A+filter").values())
            if all(filtered >= against_plain[m]["correct_a"] for m in passing):
                verdict = "Use vector retrieval with a date and outlet filter (A+filter)"
    elif all(c["difference"] <= SMALL for c in against_plain.values()):
        verdict = "Use vector retrieval"
    else:
        verdict = "Not enough evidence (vector retrieval for now, uncertain)"
    return {"verdict": verdict, "shown": shown, "tests": tests, "extra": extra, "cost_ratio": cost(shown) / cost("A+")}


def accuracy(rows: list[dict], qtype: str, method: str) -> dict:
    s = scores(rows, qtype, method)
    k, n = sum(s.values()), len(s)
    return {"k": k, "n": n, "ci": wilson(k, n)}


def flip(rows: list[dict], doubtful: list[dict]) -> list[dict]:
    """The rows with every doubtful score turned round."""
    turn = {(d["qid"], d["method"]) for d in doubtful}
    unknown = turn - {(r["qid"], r["method"]) for r in rows}
    if unknown:
        raise ValueError(f"no such answer: {unknown}")
    return [{**r, "score": 1 - r["score"]} if (r["qid"], r["method"]) in turn else r for r in rows]
