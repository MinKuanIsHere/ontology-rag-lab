"""Evidence-in-context check, corrected for quotation marks.

The graph builder used for C stores every straight double quote of a chunk as an apostrophe, so the
exact comparison in scripts/answer_and_score.py misses a fact that contains one. Here both characters
count as the same, in the fact and in the context, for every method. The exact result is kept in
`facts_reached_exact`.
"""
from __future__ import annotations

from scripts.answer_and_score import evidence_fields, facts_in_context


def fold(s: str) -> str:
    return s.replace('"', "'")


def corrected_fields(context: str, q: dict) -> dict:
    folded = {"evidence": [{**e, "fact": fold(e["fact"])} for e in q["evidence"]]}
    return {**evidence_fields(fold(context), folded),
            "facts_reached_exact": facts_in_context(context, [e["fact"] for e in q["evidence"]])}
