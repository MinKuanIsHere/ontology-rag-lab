"""Scoring rules of the full study, fixed before any method runs.

Types 1, 2 and 4 (score_short): correct when the gold answer or an alias occurs in the answer line as
whole words after norm_words(). Numbers are first made single words, so that a part of a number never
matches: "10" and "100" do not match "1,100", and "18" does not match "4.18". A currency sign with
its country letters is dropped ("$US4 billion" reads as "4 billion").

Type 3 (score_list): the pilot's rule (pilot.score_list), plus two additions. An item that names a
member of a group counts as finding that group, once. An item that matches only an optional name is
ignored: it counts neither for nor against the answer. Precision and recall must both be at least 0.8.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pilot  # noqa: E402

THRESHOLD = pilot.LIST_THRESHOLD
_CURRENCY = re.compile(r"(?:\b(?:US|AU|NZ|CA|A|C))?\$(?:(?:US|AU|NZ|CA|A|C)(?=\s?\d))?", re.I)


def words(s: str) -> str:
    """norm_words() with every number kept as one word."""
    s = _CURRENCY.sub(" ", s)
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d)\.(?=\d)", "point", s)
    return pilot.norm_words(s)


def score_short(answer_line: str, answer: str, aliases: list[str]) -> int:
    line = f" {words(answer_line)} "
    return int(any(f" {words(a)} " in line for a in [answer, *aliases] if words(a)))


def _matches(item: str, entry: dict) -> bool:
    padded = f" {pilot.norm_words(item)} "
    return any(f" {pilot.norm_words(a)} " in padded for a in [*entry["aliases"], *entry.get("members", [])])


def score_list(answer_line: str, gold_items: list[dict], optional_items: list[dict]) -> dict:
    found, wrong, optional = [], [], []
    for item in pilot.split_items(answer_line):
        hits = [g["name"] for g in gold_items if _matches(item, g)]
        found += [h for h in hits if h not in found]
        if not hits:
            (optional if any(_matches(item, o) for o in optional_items) else wrong).append(item)
    listed = len(found) + len(wrong)
    precision = len(found) / listed if listed else 0.0
    recall = len(found) / len(gold_items)
    return {"list_found": found, "list_wrong": wrong, "list_optional": optional,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "strict": int(precision >= THRESHOLD and recall >= THRESHOLD)}


def score(q: dict, answer_line: str) -> int:
    if q["type"] == "aggregation":
        return score_list(answer_line, q["gold_items"], q["optional_items"])["strict"]
    return score_short(answer_line, q["answer"], q["aliases"])
