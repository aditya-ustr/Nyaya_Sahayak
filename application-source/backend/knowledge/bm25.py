"""A small, dependency-free BM25 index with field boosting."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Callable, Iterable, Sequence

from knowledge.text import tokenize


class BM25Index:
    def __init__(self, k1: float = 1.4, b: float = 0.72) -> None:
        self.k1 = k1
        self.b = b
        self.ids: list[str] = []
        self.lengths: list[int] = []
        self.postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
        self.avg_len = 0.0

    def build(self, documents: Iterable[tuple[str, Sequence[tuple[str, float]]]]) -> "BM25Index":
        """documents: (doc_id, [(field_text, boost), ...])."""
        for doc_id, fields in documents:
            counts: Counter[str] = Counter()
            length = 0
            for text, boost in fields:
                tokens = tokenize(text)
                length += len(tokens)
                for token in tokens:
                    counts[token] += boost
            index = len(self.ids)
            self.ids.append(doc_id)
            self.lengths.append(max(length, 1))
            for token, tf in counts.items():
                self.postings[token].append((index, tf))
        self.avg_len = sum(self.lengths) / max(len(self.lengths), 1)
        return self

    def search(
        self,
        query: str,
        limit: int = 20,
        allow: Callable[[str], bool] | None = None,
    ) -> list[tuple[str, float]]:
        terms = tokenize(query)
        if not terms:
            return []
        n_docs = len(self.ids)
        scores: dict[int, float] = defaultdict(float)
        for term, query_tf in Counter(terms).items():
            postings = self.postings.get(term)
            if not postings:
                continue
            idf = math.log(1 + (n_docs - len(postings) + 0.5) / (len(postings) + 0.5))
            for index, tf in postings:
                norm = tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * self.lengths[index] / self.avg_len))
                scores[index] += idf * norm * (1 + 0.2 * (query_tf - 1))
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        out: list[tuple[str, float]] = []
        for index, score in ranked:
            doc_id = self.ids[index]
            if allow is not None and not allow(doc_id):
                continue
            out.append((doc_id, score))
            if len(out) >= limit:
                break
        return out
