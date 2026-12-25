"""Tests for the evidence check (needs tiktoken, so run in the lab container):
python3 studies/when_to_use_graph/test_evidence.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402,F401
from evidence import corrected_fields  # noqa: E402


def q(*facts):
    return {"evidence": [{"fact": f, "doc_id": f"d{i}"} for i, f in enumerate(facts)]}


class QuoteFolding(unittest.TestCase):
    def test_double_quote_in_fact_apostrophe_in_context(self):
        r = corrected_fields("(Chunk_1: Everton said it was 'in mourning' today)", q('Everton said it was "in mourning"'))
        self.assertEqual((r["facts_reached_exact"], r["facts_reached"]), ([0], [1]))
        self.assertEqual((r["evidence_recall"], r["evidence_complete"], r["evidence_docs_reached"]), (1.0, 1, 1))

    def test_apostrophe_in_fact_double_quote_in_context(self):
        self.assertEqual(corrected_fields('the "club"', q("the 'club'"))["facts_reached"], [1])

    def test_escaped_quotes_in_context(self):
        self.assertEqual(corrected_fields('it was \\"in mourning\\"\\nnow', q('"in mourning" now'))["facts_reached"], [1])

    def test_absent_fact_stays_absent(self):
        r = corrected_fields("it was 'in shock'", q('"in mourning"', "in shock"))
        self.assertEqual((r["facts_reached"], r["evidence_recall"], r["evidence_complete"]), ([0, 1], 0.5, 0))

    def test_curly_quotes_are_not_folded(self):
        self.assertEqual(corrected_fields("wrote, 'i quit.'", q("wrote, “i quit.”"))["facts_reached"], [0])


if __name__ == "__main__":
    unittest.main()
