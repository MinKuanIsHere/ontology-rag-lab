"""Self-check for the evidence-in-context scorer (unescape + facts_in_context).

Usage: docker compose run --rm -T --no-deps lab python scripts/test_scorer.py
"""
import json

from answer_and_score import facts_in_context, unescape

fact = "Axel Springer said \u201cAI\u2019s harms\u201d\nwere real"
# C contexts embed chunk text through json.dumps: curly quotes become \uXXXX, line breaks \n
escaped = "(Chunk_3: '" + json.dumps(fact)[1:-1] + "' -- CONTAINS_ENTITY -- Axel Springer)"
assert "\\u201c" in escaped and "\\n" in escaped
assert facts_in_context(escaped, [fact, "not in there"]) == [1, 0]

plain = "[d001#2] Axel Springer said \u201cAI\u2019s harms\u201d were real"
assert unescape(plain) == plain
assert facts_in_context(plain, [fact]) == [1]
print("ok")
