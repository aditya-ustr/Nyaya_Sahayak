"""Optional dense-vector index over the corpus (OpenAI embeddings + numpy).

The index is built once with ``python -m scripts.build_vector_index`` and saved
under knowledge/index/. When it is missing, or the embeddings API is not
reachable, retrieval silently falls back to BM25 + citation lookup.
"""

from __future__ import annotations

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Iterable

import numpy as np

from orchestration.logger.logger import logger

INDEX_DIR = Path(__file__).resolve().parent / "index"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")


def embedding_text(doc) -> str:
    parts = [doc.label, doc.title]
    if doc.chapter:
        parts.append(doc.chapter)
    if doc.tags:
        parts.append(", ".join(doc.tags))
    parts.append(doc.text[:1600])
    return "\n".join(p for p in parts if p)


def _client(max_retries: int = 2):
    from openai import OpenAI

    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("AZURE_OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    base_url = os.getenv("LLM_GATEWAY_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    return OpenAI(api_key=api_key, base_url=base_url, timeout=60.0, max_retries=max_retries)


def embed_texts(texts: list[str], batch_size: int = 96, workers: int = 6, max_retries: int = 2) -> np.ndarray:
    client = _client(max_retries)
    batches = [texts[i: i + batch_size] for i in range(0, len(texts), batch_size)]

    def run(batch: list[str]) -> list[list[float]]:
        response = client.embeddings.create(model=EMBEDDING_MODEL, input=batch)
        return [item.embedding for item in sorted(response.data, key=lambda d: d.index)]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(run, batches))
    vectors = np.array([v for batch in results for v in batch], dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-8, None)


def corpus_fingerprint(doc_ids: Iterable[str]) -> str:
    digest = hashlib.sha256()
    digest.update(EMBEDDING_MODEL.encode())
    for doc_id in doc_ids:
        digest.update(doc_id.encode())
    return digest.hexdigest()[:16]


class VectorIndex:
    _instance: "VectorIndex | None" = None
    _lock = RLock()

    def __init__(self) -> None:
        self.ids: list[str] = []
        self.matrix: np.ndarray | None = None
        self.available = False
        self.reason = "not loaded"

    @classmethod
    def get(cls) -> "VectorIndex":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
                cls._instance.load()
            return cls._instance

    def load(self) -> None:
        meta_path = INDEX_DIR / "meta.json"
        matrix_path = INDEX_DIR / "embeddings.npy"
        if not meta_path.exists() or not matrix_path.exists():
            self.reason = "index not built (run python -m scripts.build_vector_index)"
            return
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            self.ids = meta["ids"]
            self.matrix = np.load(matrix_path).astype(np.float32)
            if self.matrix.shape[0] != len(self.ids):
                raise ValueError("index ids and matrix rows differ")
            self.available = bool(os.getenv("OPENAI_API_KEY") or os.getenv("AZURE_OPENAI_API_KEY"))
            self.reason = "ready" if self.available else "no API key for query embeddings"
            logger.info("Vector index loaded: %d vectors (%s)", len(self.ids), meta.get("model"))
        except Exception as error:  # corrupt or incompatible index
            self.reason = f"failed to load: {error}"
            logger.warning("Vector index unavailable: %s", error)

    def search(self, query: str, limit: int = 30, allow=None) -> list[tuple[str, float]]:
        if not self.available or self.matrix is None:
            return []
        try:
            vector = _query_vector(query)
        except Exception as error:
            logger.warning("Query embedding failed, using BM25 only: %s", error)
            return []
        scores = self.matrix @ vector
        order = np.argsort(-scores)
        out = []
        for index in order[: limit * 4]:
            doc_id = self.ids[int(index)]
            if allow is not None and not allow(doc_id):
                continue
            out.append((doc_id, float(scores[int(index)])))
            if len(out) >= limit:
                break
        return out


@lru_cache(maxsize=512)
def _query_vector_cached(query: str) -> tuple[float, ...]:
    return tuple(embed_texts([query], batch_size=1, workers=1)[0].tolist())


def _query_vector(query: str) -> np.ndarray:
    return np.array(_query_vector_cached(query.strip()[:2000]), dtype=np.float32)


def _embed_resumable(texts: list[str], ids: list[str], batch_size: int = 48, progress=print) -> np.ndarray:
    """Embed sequentially with back-off, checkpointing every batch so a
    shared, rate-limited API key can finish the job across retries."""
    import time

    from openai import RateLimitError

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    checkpoint = INDEX_DIR / "partial.jsonl"
    done: dict[str, list[float]] = {}
    if checkpoint.exists():
        for line in checkpoint.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            done[row["id"]] = row["v"]
    client = _client(max_retries=0)
    pending = [(i, t) for i, t in zip(ids, texts) if i not in done]
    with checkpoint.open("a", encoding="utf-8") as handle:
        for start in range(0, len(pending), batch_size):
            batch = pending[start: start + batch_size]
            delay = 2.0
            while True:
                try:
                    response = client.embeddings.create(model=EMBEDDING_MODEL, input=[t for _, t in batch])
                    break
                except RateLimitError:
                    time.sleep(delay)
                    delay = min(delay * 1.6, 30.0)
            for (doc_id, _), item in zip(batch, sorted(response.data, key=lambda d: d.index)):
                done[doc_id] = item.embedding
                handle.write(json.dumps({"id": doc_id, "v": item.embedding}) + "\n")
            handle.flush()
            progress(f"  {len(done)}/{len(ids)} embedded")
    vectors = np.array([done[i] for i in ids], dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-8, None)


def build_index(docs) -> dict:
    docs = list(docs)
    texts = [embedding_text(d) for d in docs]
    vectors = _embed_resumable(texts, [d.id for d in docs])
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    np.save(INDEX_DIR / "embeddings.npy", vectors.astype(np.float16))
    ids = [d.id for d in docs]
    meta = {"model": EMBEDDING_MODEL, "ids": ids, "fingerprint": corpus_fingerprint(ids), "dims": int(vectors.shape[1])}
    (INDEX_DIR / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (INDEX_DIR / "partial.jsonl").unlink(missing_ok=True)
    return {"vectors": len(ids), "dims": meta["dims"], "model": EMBEDDING_MODEL}
