"""Outlet / date filter for A+filter: read from the question by the `gen` model, applied to article metadata."""
from __future__ import annotations

import json
import re

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_filter(text: str) -> dict | None:
    """First JSON object in the reply, or None when it is missing or malformed."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        raw = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    sources = raw.get("sources") or []
    out = {"sources": [sources] if isinstance(sources, str) else list(sources),
           "date_from": raw.get("date_from") or None, "date_to": raw.get("date_to") or None}
    if any(out[k] is not None and not DATE_RE.match(str(out[k])) for k in ("date_from", "date_to")):
        return None
    return out


def allowed_docs(f: dict, articles: list[dict]) -> set[str]:
    wanted = {s.lower() for s in f["sources"]}
    keep = set()
    for a in articles:
        day = a["published_at"][:10]
        if wanted and a["source"].lower() not in wanted:
            continue
        if (f["date_from"] and day < f["date_from"]) or (f["date_to"] and day > f["date_to"]):
            continue
        keep.add(a["doc_id"])
    return keep


def same_filter(expected: dict, got: dict | None) -> bool:
    """Used only to report how often the model parsed the constraint correctly."""
    if got is None:
        return False
    return ({s.lower() for s in expected["sources"]} == {s.lower() for s in got["sources"]}
            and expected["date_from"] == got["date_from"] and expected["date_to"] == got["date_to"])
