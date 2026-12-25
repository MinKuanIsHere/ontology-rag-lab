"""Tests for list scoring, filter comparison and token totals. Run: python3 studies/when_to_use_graph/test_pilot.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402
from filters import allowed_docs, parse_filter, same_filter  # noqa: E402

GOLD = [{"name": n, "aliases": a} for n, a in
        [("Epic Games", ["epic"]), ("Match Group", ["match"]), ("DOJ", ["justice department", "doj"]),
         ("States", ["attorneys general"]), ("Helena", ["helena world chronicle"])]]


class ListScoring(unittest.TestCase):
    def test_all_items(self):
        s = pilot.score_list("Epic Games; Match Group; U.S. Justice Department; state attorneys general; Helena World Chronicle", GOLD)
        self.assertEqual((s["precision"], s["recall"], s["strict"]), (1.0, 1.0, 1))

    def test_threshold_is_inclusive(self):
        s = pilot.score_list("Epic; Match; DOJ; Helena World Chronicle", GOLD)  # recall 4/5
        self.assertEqual((s["recall"], s["strict"]), (0.8, 1))
        s = pilot.score_list("Epic; Match; DOJ; Helena World Chronicle; Yelp", GOLD)  # precision 4/5
        self.assertEqual((s["precision"], s["strict"]), (0.8, 1))

    def test_too_many_wrong_items(self):
        s = pilot.score_list("Epic; Match; DOJ; attorneys general; Helena World Chronicle; Yelp; Amazon", GOLD)
        self.assertEqual((s["recall"], s["strict"], s["list_wrong"]), (1.0, 0, ["Yelp", "Amazon"]))

    def test_duplicates_are_ignored(self):
        s = pilot.score_list("Epic; Epic Games; Match", GOLD)
        self.assertEqual((s["precision"], s["recall"]), (1.0, 0.4))

    def test_whole_words_only(self):
        self.assertEqual(pilot.score_list("Epicurus; Matchbox", GOLD)["list_found"], [])

    def test_comma_fallback_keeps_brackets_together(self):
        self.assertEqual(pilot.split_items("1. Epic Games (Fortnite, Unreal), Match Group, and DOJ."),
                         ["Epic Games (Fortnite, Unreal)", "Match Group", "DOJ"])

    def test_abstention_scores_zero(self):
        s = pilot.score_list("Insufficient information", GOLD)
        self.assertEqual((s["precision"], s["recall"], s["strict"], s["list_wrong"]), (0.0, 0.0, 0, []))


ARTS = [{"doc_id": "d1", "source": "TechCrunch", "published_at": "2023-10-01T00:00:00+00:00"},
        {"doc_id": "d2", "source": "TechCrunch", "published_at": "2023-12-15T00:00:00+00:00"},
        {"doc_id": "d3", "source": "Fortune", "published_at": "2023-12-15T00:00:00+00:00"}]


class Filters(unittest.TestCase):
    def test_parse_fenced_json(self):
        f = parse_filter('```json\n{"sources": ["TechCrunch"], "date_from": "2023-12-02", "date_to": null}\n```')
        self.assertEqual(f, {"sources": ["TechCrunch"], "date_from": "2023-12-02", "date_to": None})

    def test_unparseable_is_none(self):
        self.assertIsNone(parse_filter("no filter"))
        self.assertIsNone(parse_filter('{"sources": ["X"], "date_from": "December", "date_to": null}'))

    def test_allowed_docs(self):
        self.assertEqual(allowed_docs({"sources": ["TechCrunch"], "date_from": "2023-12-02", "date_to": None}, ARTS), {"d2"})
        self.assertEqual(allowed_docs({"sources": [], "date_from": None, "date_to": "2023-10-01"}, ARTS), {"d1"})

    def test_same_filter(self):
        a = {"sources": ["TechCrunch"], "date_from": None, "date_to": None}
        self.assertTrue(same_filter(a, {"sources": ["techcrunch"], "date_from": None, "date_to": None}))
        self.assertFalse(same_filter(a, {"sources": ["TechCrunch"], "date_from": "2023-01-01", "date_to": None}))
        self.assertFalse(same_filter(a, None))


class Totals(unittest.TestCase):
    def test_failed_calls_have_no_tokens(self):
        rows = [{"ok": True, "prompt_tokens": 10, "completion_tokens": 5, "condition": "C", "step": "s", "latency_s": 1},
                {"ok": False, "prompt_tokens": None, "completion_tokens": None, "condition": "C", "step": "s", "latency_s": 1}]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.jsonl"
            p.write_text("\n".join(map(json.dumps, rows)))
            got = pilot.trace_rows(p)
        self.assertEqual(sum(map(pilot.tokens, got)), 15)
        self.assertEqual(pilot.usage_table(got)[("C", "s")]["failed"], 1)


if __name__ == "__main__":
    unittest.main()
