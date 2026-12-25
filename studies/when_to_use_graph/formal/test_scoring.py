"""Tests of the scoring rules. Run: python3 -m unittest studies/when_to_use_graph/formal/test_scoring.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scoring  # noqa: E402

GOLD = [
    {"name": "US Department of Justice", "aliases": ["department of justice", "DOJ"]},
    {"name": "Epic Games", "aliases": ["epic"]},
    {"name": "Match Group", "aliases": ["match group"]},
    {"name": "state attorneys general", "aliases": ["attorneys general"], "members": ["California", "New York"]},
    {"name": "Helena World Chronicle", "aliases": ["helena world chronicle"]},
]
OPTIONAL = [{"name": "consumers", "aliases": ["consumers"]}]
ALL = "DOJ; Epic Games; Match Group; attorneys general; Helena World Chronicle"


class ShortAnswer(unittest.TestCase):
    def ok(self, line, answer, *aliases):
        return scoring.score_short(line, answer, list(aliases))

    def test_answer_inside_a_longer_line(self):
        self.assertTrue(self.ok("It was Mel Tucker, the coach.", "Mel Tucker"))

    def test_alias(self):
        self.assertTrue(self.ok("$4bn", "4 billion", "4bn"))

    def test_wrong_answer(self):
        self.assertFalse(self.ok("Insufficient information", "4 billion", "4bn"))

    def test_whole_words_only(self):
        self.assertFalse(self.ok("Swanson", "Swans"))

    def test_10_does_not_match_1100(self):
        self.assertFalse(self.ok("1,100", "10"))

    def test_part_of_a_number_does_not_match(self):
        self.assertFalse(self.ok("1,100", "100"))
        self.assertFalse(self.ok("4.18 per cent", "18"))
        self.assertFalse(self.ok("10.5", "10"))

    def test_thousands_comma_is_ignored(self):
        self.assertTrue(self.ok("1180 days", "1,180"))

    def test_decimal(self):
        self.assertTrue(self.ok("It fell to 4.18%.", "4.18"))

    def test_currency_prefix(self):
        self.assertTrue(self.ok("$US4 billion", "4 billion"))
        self.assertTrue(self.ok("US$65 million", "65 million"))

    def test_empty_line(self):
        self.assertFalse(self.ok("", "10"))


class ListAnswer(unittest.TestCase):
    def score(self, line):
        return scoring.score_list(line, GOLD, OPTIONAL)

    def test_all_found(self):
        self.assertEqual(self.score(ALL)["strict"], 1)

    def test_member_of_a_group_finds_the_group_once(self):
        r = self.score("DOJ; Epic Games; Match Group; California; New York; Helena World Chronicle")
        self.assertEqual((r["precision"], r["recall"], r["strict"]), (1.0, 1.0, 1))

    def test_optional_item_counts_neither_way(self):
        r = self.score(ALL + "; consumers")
        self.assertEqual((r["precision"], r["recall"]), (1.0, 1.0))
        self.assertEqual(r["list_optional"], ["consumers"])
        self.assertEqual(self.score("consumers")["recall"], 0.0)

    def test_duplicate_is_ignored(self):
        self.assertEqual(self.score(ALL + "; Department of Justice")["precision"], 1.0)

    def test_wrong_items_lower_precision(self):
        self.assertEqual(self.score(ALL + "; Apple; Meta")["strict"], 0)
        self.assertEqual(self.score(ALL + "; Apple")["strict"], 1)

    def test_recall_threshold(self):
        self.assertEqual(self.score("DOJ; Epic Games; Match Group; attorneys general")["strict"], 1)
        self.assertEqual(self.score("DOJ; Epic Games; Match Group")["strict"], 0)

    def test_insufficient_information(self):
        self.assertEqual(self.score("Insufficient information")["strict"], 0)

    def test_agrees_with_the_pilot_rule_without_members_and_optional_items(self):
        plain = [{"name": g["name"], "aliases": g["aliases"]} for g in GOLD]
        for line in (ALL, ALL + "; Apple; Meta", "DOJ, Epic Games, Match Group", "1. DOJ; 2. **Epic**", ""):
            mine, pilots = scoring.score_list(line, plain, []), scoring.pilot.score_list(line, plain)
            self.assertEqual({k: mine[k] for k in pilots}, pilots)


class Dispatch(unittest.TestCase):
    def test_by_type(self):
        self.assertEqual(scoring.score({"type": "aggregation", "gold_items": GOLD, "optional_items": OPTIONAL}, ALL), 1)
        self.assertEqual(scoring.score({"type": "constraint", "answer": "10", "aliases": ["ten"]}, "Ten points"), 1)


if __name__ == "__main__":
    unittest.main()
