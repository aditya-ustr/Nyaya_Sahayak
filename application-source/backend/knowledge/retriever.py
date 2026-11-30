"""Hybrid retrieval: exact citation lookup + BM25 + dense vectors (RRF fusion)."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Any, Iterable

from knowledge.bm25 import BM25Index
from knowledge.citations import extract_citations
from knowledge.corpus import Doc, LawCorpus
from knowledge.text import expand_query, tokenize
from knowledge.vector_index import VectorIndex


@dataclass
class Hit:
    doc: Doc
    score: float
    match: str  # citation | mapped | hybrid | keyword | semantic

    def to_dict(self, text_chars: int = 320) -> dict[str, Any]:
        return {**self.doc.summary(text_chars), "score": round(self.score, 4), "match": self.match}


class Retriever:
    _instance: "Retriever | None" = None
    _lock = RLock()

    def __init__(self, corpus: LawCorpus | None = None) -> None:
        self.corpus = corpus or LawCorpus.get()
        self.bm25 = BM25Index(b=0.55).build(self._fields(d) for d in self.corpus.docs.values())
        # Short titles ("Theft", "Punishment for rape") get a boost when the
        # query contains all of their words.
        self.title_tokens = [
            (d.id, frozenset(tokens))
            for d in self.corpus.docs.values()
            if d.kind != "case" and 0 < len(tokens := tokenize(d.title)) <= 4
        ]

    @classmethod
    def get(cls) -> "Retriever":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    @staticmethod
    def _fields(doc: Doc):
        return doc.id, [
            (doc.title, 3.0),
            (f"{doc.act_short} {doc.act_name}", 0.6),
            (doc.chapter or "", 0.8),
            (" ".join(doc.tags), 2.0),
            (doc.text, 1.0),
            (doc.punishment_summary or "", 0.5),
        ]

    @property
    def semantic_ready(self) -> bool:
        return VectorIndex.get().available

    def search(
        self,
        query: str,
        limit: int = 8,
        acts: Iterable[str] | None = None,
        kinds: Iterable[str] | None = None,
        include_repealed: bool = False,
        semantic: bool = True,
    ) -> list[Hit]:
        query = (query or "").strip()
        if not query:
            return []
        acts_set = set(acts or [])
        kinds_set = set(kinds or ["statute", "procedure", "case"])

        def allow(doc_id: str) -> bool:
            doc = self.corpus.docs.get(doc_id)
            if doc is None or doc.kind not in kinds_set:
                return False
            if acts_set and doc.act_id not in acts_set:
                return False
            if not include_repealed and doc.status == "repealed":
                return False
            return True

        pinned: list[Hit] = []
        seen: set[str] = set()
        # 1. Exact citations in the query ("Section 420 IPC", "Article 21") and their equivalents.
        if "statute" in kinds_set:
            for citation in extract_citations(query):
                doc = self.corpus.docs.get(citation["doc_id"]) if citation["doc_id"] else None
                if doc and doc.id not in seen and (not acts_set or doc.act_id in acts_set):
                    pinned.append(Hit(doc, 1.0, "citation"))
                    seen.add(doc.id)
                if doc:
                    eq = self.corpus.equivalents(doc)
                    for row in eq["replaced_by"] + eq["replaces"]:
                        target_id = (row.get("target") or {}).get("id")
                        target = self.corpus.docs.get(target_id) if target_id else None
                        if target and target.id not in seen:
                            pinned.append(Hit(target, 0.95, "mapped"))
                            seen.add(target.id)

        # 2. Keyword + semantic retrieval fused with reciprocal rank fusion.
        expanded = expand_query(query)
        keyword = self.bm25.search(expanded, limit=60, allow=allow)
        dense = VectorIndex.get().search(query, limit=60, allow=allow) if semantic else []
        fused: dict[str, float] = {}
        source: dict[str, set[str]] = {}
        for rank, (doc_id, _) in enumerate(keyword):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (60 + rank)
            source.setdefault(doc_id, set()).add("keyword")
        ascii_ratio = sum(ch.isascii() for ch in query) / max(len(query), 1)
        dense_weight = 1.1 if ascii_ratio > 0.7 else 0.6
        for rank, (doc_id, _) in enumerate(dense):
            fused[doc_id] = fused.get(doc_id, 0.0) + dense_weight / (60 + rank)
            source.setdefault(doc_id, set()).add("semantic")
        query_tokens = set(tokenize(expanded))
        for doc_id, tokens in self.title_tokens:
            if tokens <= query_tokens and allow(doc_id):
                fused[doc_id] = fused.get(doc_id, 0.0) + (0.6 + 0.4 * len(tokens)) / 60
                source.setdefault(doc_id, set()).add("keyword")

        ranked = sorted(fused.items(), key=lambda item: item[1], reverse=True)
        hits = list(pinned)
        top = ranked[0][1] if ranked else 1.0
        for doc_id, score in ranked:
            if doc_id in seen:
                continue
            kinds_found = source[doc_id]
            if pinned and len(kinds_found) < 2:
                continue  # exact citation queries: only keep corroborated extras
            match = "hybrid" if len(kinds_found) > 1 else next(iter(kinds_found))
            hits.append(Hit(self.corpus.docs[doc_id], score / top * 0.9, match))
            seen.add(doc_id)
            if len(hits) >= limit:
                break
        return hits[:limit]

    def context_block(self, hits: list[Hit], text_chars: int = 1400) -> str:
        """Numbered source list for grounding prompts: [1] BNS 303 - Theft ..."""
        lines = []
        for i, hit in enumerate(hits, 1):
            doc = hit.doc
            text = doc.text if len(doc.text) <= text_chars else doc.text[:text_chars].rsplit(" ", 1)[0] + " …"
            header = f"[{i}] {doc.label} — {doc.title}"
            if doc.kind == "case":
                header = f"[{i}] {doc.title}, {doc.extra.get('citation')} ({doc.extra.get('court')}) — status: {doc.status}"
            elif doc.status == "repealed":
                header += " (REPEALED from 1 July 2024; applies only to earlier offences)"
            if doc.punishment_summary:
                text += f"\nPunishment: {doc.punishment_summary}"
            lines.append(f"{header}\n{text}")
        return "\n\n".join(lines)
