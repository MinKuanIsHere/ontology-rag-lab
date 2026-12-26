"""Tests of the search ranking and the rule checks. Run: python3 -m unittest studies/when_to_use_graph/formal/test_check.py"""
import copy
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm25  # noqa: E402
import check  # noqa: E402
import pilot  # noqa: E402
import scoring  # noqa: E402

CHUNKS = [
    {"chunk_id": "a#0", "doc_id": "d1", "text": "The striker limped off in Kingston with an injury"},
    {"chunk_id": "b#0", "doc_id": "d2", "text": "Smith scored nine goals for Harbour Town"},
    {"chunk_id": "c#0", "doc_id": "d3", "text": "Jones scored four goals for Hill City"},
    {"chunk_id": "e#0", "doc_id": "d1", "text": "Smith of Harbour Town limped"},
]
TEXTS = {"d1": "The striker Smith limped off in Kingston with an injury.", "d2": "Smith scored nine goals for Harbour Town.",
         "d3": "Jones scored four goals for Hill City."}
LINK = {"id": "h01", "type": "hidden_link", "question": "How many goals did the player who limped off in Kingston score?", "answer": "nine",
        "aliases": ["9"], "hidden": ["Smith"], "clue_terms": ["Kingston"], "second_half": "How many goals did the player score?",
        "evidence": [{"doc_id": "d1", "fact": "limped off in Kingston", "role": "clue"},
                     {"doc_id": "d2", "fact": "Smith scored nine goals", "role": "answer"}],
        "decoy": {"doc_id": "d3", "quote": "Jones scored four goals", "answer": "four"},
        "bm25": {"clue_rank": 1, "answer_rank": 25}, "title_test": {"pick": "d3"}}


class Ranking(unittest.TestCase):
    def test_best_chunk_first(self):
        self.assertEqual(bm25.Index(CHUNKS).order("limped in Kingston")[0], "a#0")

    def test_case_and_punctuation_do_not_matter(self):
        index = bm25.Index(CHUNKS)
        self.assertEqual(index.order("KINGSTON!"), index.order("kingston"))

    def test_best_rank_of_a_set(self):
        self.assertEqual(bm25.best_rank(["x", "y", "z"], {"z", "y"}), 2)


class HiddenLink(unittest.TestCase):
    def errors(self, **change):
        q = copy.deepcopy(LINK)
        q.update(change)
        return check.check_hidden_link(q, TEXTS, q["bm25"])

    def test_good_question_passes(self):
        self.assertEqual(self.errors(), [])

    def test_name_in_question(self):
        self.assertTrue(self.errors(question="How many goals did Smith score?"))

    def test_answer_in_clue_article(self):
        self.assertTrue(self.errors(answer="injury"))

    def test_clue_in_answer_article(self):
        self.assertTrue(self.errors(clue_terms=["Harbour"]))

    def test_no_decoy(self):
        self.assertTrue(self.errors(decoy={}))

    def test_answer_ranked_too_high(self):
        self.assertTrue(self.errors(bm25={"clue_rank": 1, "answer_rank": 20}))

    def test_clue_ranked_too_low(self):
        self.assertTrue(self.errors(bm25={"clue_rank": 21, "answer_rank": 30}))

    def test_title_pick_is_missing(self):
        self.assertTrue(any("title" in e for e in self.errors(title_test={})))

    def test_title_pick_holds_the_answer(self):
        self.assertTrue(any("title" in e for e in self.errors(title_test={"pick": "d2"})))

    def test_title_pick_repeats_the_answer_elsewhere(self):
        texts = {**TEXTS, "d4": "Smith again: nine goals this season."}
        q = {**copy.deepcopy(LINK), "title_test": {"pick": "d4"}}
        self.assertTrue(any("title" in e for e in check.check_hidden_link(q, texts, q["bm25"])))


class Lists(unittest.TestCase):
    def setUp(self):
        self.texts = {"d1": "Ann and Bob", "d2": "Cid", "d3": "Dee"}
        self.q = {"type": "aggregation", "optional_items": [], "area": "sports",
                  "gold_items": [{"name": n, "aliases": [n.lower()]} for n in ("Ann", "Bob", "Cid", "Dee")],
                  "evidence": [{"doc_id": d, "fact": n} for d, n in (("d1", "Ann"), ("d1", "Bob"), ("d2", "Cid"), ("d3", "Dee"))]}

    def test_half_in_one_article_is_allowed(self):
        self.assertEqual(check.check_list(self.q, self.texts), [])

    def test_more_than_half_in_one_article_is_not(self):
        self.texts["d1"] = "Ann and Bob and Cid"
        self.assertTrue(check.check_list(self.q, self.texts))

    def test_item_without_quote(self):
        self.q["evidence"].pop()
        self.assertTrue(check.check_list(self.q, self.texts))

    def test_fewer_than_four_items(self):
        self.q["gold_items"].pop()
        self.assertTrue(check.check_list(self.q, self.texts))


class Constraint(unittest.TestCase):
    META = [{"doc_id": f"d{i}", "source": "A" if i < 5 else "B", "published_at": f"2023-10-0{i}T00:00"} for i in range(1, 7)]

    def test_articles_left(self):
        self.assertEqual(len(check.articles_left({"outlets": ["A"]}, self.META)), 4)
        self.assertEqual(len(check.articles_left({"outlets": ["A"], "date_from": "2023-10-03"}, self.META)), 2)


class QuestionSet(unittest.TestCase):
    """The answers in questions.jsonl under the scoring rules."""

    def setUp(self):
        self.qs = pilot.load_jsonl(check.QUESTIONS)

    def test_every_gold_and_optional_name_is_accepted(self):
        for q in (q for q in self.qs if q["type"] == "aggregation"):
            names = [i["name"] for i in q["gold_items"] + q["optional_items"]]
            for mark in ("; ", ", "):
                r = scoring.score_list(mark.join(names), q["gold_items"], q["optional_items"])
                self.assertEqual((q["id"], r["precision"], r["recall"], r["list_wrong"]), (q["id"], 1.0, 1.0, []))

    def test_short_spellings_of_millions_and_billions(self):
        units = {"million": ("million", "mn", "M"), "billion": ("billion", "bn", "B"), "bn": ("billion", "bn", "B")}
        found = 0
        for q in (q for q in self.qs if q["type"] != "aggregation"):
            m = re.fullmatch(r"([\d.]+) ?(million|billion|bn)", q["answer"])
            for unit in units[m[2]] if m else ():
                found += 1
                for line in (f"${m[1]} {unit}", f"${m[1]}{unit}"):
                    self.assertEqual((q["id"], line, scoring.score_short(line, q["answer"], q["aliases"])), (q["id"], line, 1))
        self.assertGreater(found, 0)


if __name__ == "__main__":
    unittest.main()
