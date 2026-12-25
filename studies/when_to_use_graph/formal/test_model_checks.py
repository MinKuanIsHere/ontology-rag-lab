"""Tests of the prompts and parsers of the three model checks. Run: python3 -m unittest studies/when_to_use_graph/formal/test_model_checks.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_checks as mc  # noqa: E402

META = [{"doc_id": "d001", "source": "The Age", "published_at": "2023-10-01T00:00", "title": "Rain in Cairns"},
        {"doc_id": "d002", "source": "CNBC", "published_at": "2023-10-02T00:00", "title": "Shares fall"}]


class Answers(unittest.TestCase):
    def test_last_answer_line_counts(self):
        self.assertEqual(mc.answer_line("I think\nANSWER: Smith\n"), "Smith")
        self.assertEqual(mc.answer_line("**ANSWER:** Smith; Jones"), "Smith; Jones")

    def test_without_the_marker_the_whole_text_is_scored(self):
        self.assertEqual(mc.answer_line("Smith"), "Smith")


class Titles(unittest.TestCase):
    def test_prompt_has_titles_and_no_text(self):
        prompt = mc.title_prompt([{"question": "Who won?"}], META)
        self.assertIn("d002 | CNBC | 2023-10-02 | Shares fall", prompt)
        self.assertIn("Q1. Who won?", prompt)

    def test_picks(self):
        self.assertEqual(mc.parse_picks("Q1: d012\nQ2 - d003 (likely)\n**Q3: d140**", 3), ["d012", "d003", "d140"])

    def test_missing_pick_is_none(self):
        self.assertEqual(mc.parse_picks("Q2: d003", 2), [None, "d003"])


class Sweep(unittest.TestCase):
    def test_names_per_question(self):
        self.assertEqual(mc.parse_sweep("Q2: Ann Lee; Bob\nQ10: none\nnoise", 10), {2: ["Ann Lee", "Bob"]})

    def test_unknown_question_number_is_dropped(self):
        self.assertEqual(mc.parse_sweep("Q99: Ann", 10), {})

    def test_question_is_shortened(self):
        self.assertEqual(mc.short_list_question("Across all the articles, which podcasts are named? List all of them."), "which podcasts are named?")

    def test_known_and_new_names(self):
        q = {"gold_items": [{"name": "Ann Lee", "aliases": ["lee"]}], "optional_items": [{"name": "Bob", "aliases": ["bob"]}]}
        self.assertEqual(mc.new_names(["Lee", "bob", "Cid"], q), ["Cid"])


if __name__ == "__main__":
    unittest.main()
