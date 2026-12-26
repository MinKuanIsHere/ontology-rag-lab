"""BM25 over the corpus chunks, used only to test type 2 questions. It is not one of the methods under test.

Fixed before the first question was ranked: k1 = 1.5, b = 0.75, tokens are lower-case runs of letters
and digits, no stop words, no stemming, over the chunk field "text" (header and body).
"""
import math
import re
from collections import Counter

K1, B = 1.5, 0.75
TOP = 20


def tokens(s: str) -> list[str]:
    return re.findall(r"[^\W_]+", s.lower())


class Index:
    def __init__(self, chunks: list[dict], tokenize=tokens):
        self.tokenize = tokenize
        self.ids = [c["chunk_id"] for c in chunks]
        self.counts = [Counter(tokenize(c["text"])) for c in chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.mean = sum(self.lengths) / len(self.lengths)
        n_docs = Counter(t for c in self.counts for t in c)
        self.idf = {t: math.log(1 + (len(chunks) - n + 0.5) / (n + 0.5)) for t, n in n_docs.items()}

    def order(self, query: str) -> list[str]:
        """All chunk ids, best first. Ties keep corpus order."""
        scores = [0.0] * len(self.ids)
        for t in self.tokenize(query):
            if t in self.idf:
                for i, c in enumerate(self.counts):
                    if c[t]:
                        scores[i] += self.idf[t] * c[t] * (K1 + 1) / (c[t] + K1 * (1 - B + B * self.lengths[i] / self.mean))
        return [self.ids[i] for i in sorted(range(len(self.ids)), key=lambda i: -scores[i])]


def best_rank(order: list[str], wanted: set[str]) -> int:
    """Rank (from 1) of the best placed wanted chunk."""
    return next(i for i, c in enumerate(order, 1) if c in wanted)
