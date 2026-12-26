"""Tests of the statistics, the decision rules and the tables, on made-up scores.

Run: python3 -m unittest studies/when_to_use_graph/formal/test_full_analysis.py
"""
import sys
import unittest
from fractions import Fraction
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_analysis as fa  # noqa: E402
import full_report as fr  # noqa: E402


def made_up(qtype: str, **correct) -> list[dict]:
    """40 questions; each method answers the first k correctly, or those in a given range."""
    rows = []
    for name, k in correct.items():
        right = range(k) if isinstance(k, int) else k
        method = {"Ap": "A+", "Af": "A+filter", "Bl": "B-local", "Bg": "B-global", "Aw": "A-wide"}.get(name, name)
        for i in range(40):
            rows.append({"qid": f"q{i}", "type": qtype, "method": method, "score": int(i in right), "tokens": 100 if method != "B-global" else 1000,
                         "seconds": 1.0, "answer_line": "x", "has_answer_line": 1, "precision": 1.0, "recall": 1.0, "evidence": [1, 0],
                         "clue_reached": 1, "answer_reached": 0, "table_tokens": 1000, "batches": 11, "empty_map_answers": 0,
                         "chunks_read": 5, "filter_as_expected": 1, "filter_same_articles": 1})
    return rows


def verdict(qtype, **correct):
    return fa.decide(made_up(qtype, **correct), qtype)["verdict"]


class Statistics(unittest.TestCase):
    def test_comparison_counts_pairs(self):
        c = fa.compare(made_up("direct_lookup", Ap=range(0, 20), C=range(10, 36)), "direct_lookup", "C", "A+")
        self.assertEqual((c["n"], c["only_a"], c["only_b"], c["difference"]), (40, 16, 10, Fraction(6, 40)))
        self.assertAlmostEqual(c["p"], 2 * sum(comb(26, i) for i in range(11)) / 2 ** 26)

    def test_only_common_questions_are_paired(self):
        rows = [r for r in made_up("aggregation", Bg=20, Aw=10) if not (r["method"] == "A-wide" and r["qid"] == "q0")]
        self.assertEqual(fa.compare(rows, "aggregation", "B-global", "A-wide")["n"], 39)

    def test_bootstrap_is_repeatable_and_sensible(self):
        diffs = [1] * 14 + [0] * 24 + [-1] * 2
        lo, hi = fa.bootstrap(diffs)
        self.assertEqual((lo, hi), fa.bootstrap(diffs))
        self.assertTrue(0.10 < lo < 0.30 < hi < 0.50)
        self.assertEqual(fa.bootstrap([0] * 40, resamples=100), (0, 0))

    def test_holm_inside_the_family(self):
        f = fa.family(made_up("direct_lookup", Ap=10, Bl=20, C=18), "direct_lookup", fa.FAMILIES["direct_lookup"])
        b, c = f["B-local", "A+"], f["C", "A+"]
        self.assertAlmostEqual(b["p_holm"], 2 * b["p"])
        self.assertAlmostEqual(c["p_holm"], max(c["p"], 2 * b["p"]))


class Decisions(unittest.TestCase):
    def test_a_clear_gain(self):
        self.assertEqual(verdict("direct_lookup", Ap=20, Bl=20, C=32), "Use a graph (C)")

    def test_exactly_020_counts_when_significant(self):
        self.assertEqual(verdict("direct_lookup", Ap=20, Bl=20, C=28), "Use a graph (C)")
        self.assertTrue(verdict("direct_lookup", Ap=20, Bl=20, C=27).startswith("Not enough evidence"))

    def test_020_without_significance_is_not_enough(self):
        self.assertTrue(verdict("hidden_link", Ap=range(0, 16), Bl=16, C=range(8, 32)).startswith("Not enough evidence"))

    def test_exactly_010_is_still_vector(self):
        self.assertEqual(verdict("hidden_link", Ap=20, Bl=24, C=0), "Use vector retrieval")
        self.assertTrue(verdict("hidden_link", Ap=20, Bl=25, C=0).startswith("Not enough evidence"))

    def test_lists_need_both_comparisons(self):
        self.assertEqual(verdict("aggregation", Ap=5, Bl=5, C=5, Bg=30, Aw=10), "Use a graph (B-global)")
        self.assertEqual(verdict("aggregation", Ap=5, Bl=5, C=5, Bg=30, Aw=25), "Needs to read more, not a graph")
        self.assertEqual(verdict("aggregation", Ap=5, Bl=30, C=5, Bg=5, Aw=28), "Needs to read more, not a graph")
        self.assertEqual(verdict("aggregation", Ap=5, Bl=30, C=5, Bg=5, Aw=5), "Use a graph (B-local)")
        self.assertEqual(verdict("aggregation", Ap=20, Bl=5, C=5, Bg=20, Aw=40), "Use vector retrieval")

    def test_filter_beats_a_graph_that_passes(self):
        self.assertIn("A+filter", verdict("constraint", Ap=10, Bl=30, C=10, Af=30))
        self.assertEqual(verdict("constraint", Ap=10, Bl=30, C=10, Af=29), "Use a graph (B-local)")
        self.assertEqual(verdict("constraint", Ap=30, Bl=30, C=10, Af=40), "Use vector retrieval")

    def test_shown_method_and_cost(self):
        d = fa.decide(made_up("aggregation", Ap=5, Bl=5, C=5, Bg=30, Aw=10), "aggregation")
        self.assertEqual((d["shown"], d["cost_ratio"]), ("B-global", 10))
        d = fa.decide(made_up("aggregation", Ap=5, Bl=5, C=30, Bg=30, Aw=10), "aggregation")
        self.assertEqual(d["shown"], "C")

    def test_flip(self):
        rows = made_up("direct_lookup", Ap=1)
        self.assertEqual(sum(r["score"] for r in fa.flip(rows, [{"qid": "q5", "method": "A+"}])), 2)
        self.assertRaises(ValueError, fa.flip, rows, [{"qid": "zz", "method": "A+"}])


class Report(unittest.TestCase):
    def test_near_miss(self):
        row = lambda f, w, s=0: {"score": s, "list_found": list(range(f)), "list_wrong": list(range(w))}  # noqa: E731
        self.assertTrue(fr.near_miss(row(4, 2), 5))  # 4 of 5 items found, one wrong item too many
        self.assertTrue(fr.near_miss(row(3, 1), 5))  # the wrong item would be the fourth gold item
        self.assertFalse(fr.near_miss(row(2, 1), 5))
        self.assertFalse(fr.near_miss(row(4, 4), 5))
        self.assertFalse(fr.near_miss(row(3, 0), 5))
        self.assertFalse(fr.near_miss(row(5, 0, 1), 5))

    def test_tokens_per_question(self):
        qs = [{"id": "q1", "question": "Who?"}]
        call = lambda **k: {"prompt_tokens": 10, "completion_tokens": 1, "input": None, **k}  # noqa: E731
        trace = [call(condition="A", qid="q1"), call(condition="A+", qid="q1"), call(condition="A+", qid="p01"),
                 call(condition="question_checks", qid="q1"), call(model_alias="embed-b", input=[{"role": "user", "content": "Who?"}]),
                 call(model_alias="embed-b", input="Other?")]
        self.assertEqual(dict(fr.tokens_by_question(trace, qs)), {("A", "q1"): 11, ("A+", "q1"): 11, ("B-local", "q1"): 11})

    def test_expected_filter(self):
        self.assertEqual(fr.expected_filter({"outlets": ["X"]}), {"sources": ["X"], "date_from": None, "date_to": None})

    def test_tables_from_rows_alone(self):
        rows = made_up("direct_lookup", Ap=20, Bl=20, C=32) + made_up("hidden_link", Ap=5, Bl=5, C=5) \
            + made_up("aggregation", Ap=5, Bl=5, C=5, Bg=30, Aw=25) + made_up("constraint", Ap=10, Bl=30, C=10, Af=30)
        text = fr.build(rows, [{"qid": "q39", "method": "C", "reason": "made up"}])
        for part in ("Use a graph (C)", "Needs to read more", "A-wide minus A+", "+0.300", "no decision changes", "Token parity"):
            self.assertIn(part, text)
        self.assertEqual(text, fr.build(rows, [{"qid": "q39", "method": "C", "reason": "made up"}]))


if __name__ == "__main__":
    unittest.main()
