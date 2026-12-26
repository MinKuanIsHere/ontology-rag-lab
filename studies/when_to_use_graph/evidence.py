"""Evidence-in-context check, corrected for quotation marks.

The graph builder used for C stores every straight double quote of a chunk as an apostrophe, so an exact
comparison misses a fact that contains one. Both characters count as the same, in the fact and in the
context, for every method. scripts/answer_and_score.py has had the same rule since 2026-12-25; it is applied
here as well so that the result does not depend on that version. The exact result is kept in `facts_reached_exact`.
"""
from __future__ import annotations

from scripts.answer_and_score import evidence_fields, squash, unescape


def fold(s: str) -> str:
    return s.replace('"', "'")


def corrected_fields(context: str, q: dict) -> dict:
    folded = {"evidence": [{**e, "fact": fold(e["fact"])} for e in q["evidence"]]}
    exact = squash(unescape(context))
    return {**evidence_fields(fold(context), folded),
            "facts_reached_exact": [int(squash(e["fact"]) in exact) for e in q["evidence"]]}
