"""Build the dense-vector index used for semantic search.

Run from application-source/backend with OPENAI_API_KEY set:

    python -m scripts.build_vector_index

Embeds every statute section, guidance note and landmark case once
(about 5,400 short documents with text-embedding-3-small) and stores the
vectors in knowledge/index/. Re-run after refreshing the data.
"""

import sys
import time

from knowledge.corpus import LawCorpus
from knowledge.vector_index import build_index


def main() -> int:
    corpus = LawCorpus.get()
    docs = list(corpus.docs.values())
    started = time.perf_counter()
    print(f"Embedding {len(docs)} documents...")
    result = build_index(docs)
    print(f"Built {result['vectors']} x {result['dims']} index with {result['model']} "
          f"in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
