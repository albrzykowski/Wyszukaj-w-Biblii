"""Deterministic fake models for acceptance tests (SPEC-SEARCH D-7 analog).

No ML downloads at import time beyond the real BM25 tokenizer (fastembed,
already required by the acceptance environment). Lexical only since CR-19;
the real models are covered by the optional `real_e2e` mark.
"""

from __future__ import annotations

import re
from typing import Any

from fastembed import SparseTextEmbedding

from app.load.ascii_fold import fold
from app.load.store import BM25_ASCII, BM25_LEMMA, BM25_RAW
from app.search.embedding import QueryVectors

WORD_RE = re.compile(r"\w+")

_bm25: SparseTextEmbedding | None = None


def _bm25_model() -> SparseTextEmbedding:
    global _bm25
    if _bm25 is None:
        _bm25 = SparseTextEmbedding(model_name="Qdrant/bm25")
    return _bm25


def sparse_vector(text: str) -> dict[str, list]:
    """Real BM25 tokenizer/IDF weights, deterministic for a fixed corpus."""
    emb = next(iter(_bm25_model().embed([text])))
    return {"indices": [int(i) for i in emb.indices], "values": [float(v) for v in emb.values]}


# Minimal irregular forms so CR-12's lemma underlines can be tested with
# deterministic fakes (the real corpus uses spaCy pl_core_news_lg).
_FAKE_LEMMAS = {"czego": "co", "czym": "co"}


class FakeLemmatizer:
    def lemmatize(self, text: str) -> str:
        return " ".join(_FAKE_LEMMAS.get(w.lower(), w.lower()) for w in WORD_RE.findall(text))


class FakeEmbedder:
    """Load-side embedder: same interface as app.load.embeddings.Embedder."""

    def embed_many(
        self, texts: list[str], lemmas: list[str], ascii_texts: list[str] | None = None, **_: Any
    ) -> list[dict[str, Any]]:
        return [
            {
                BM25_RAW: sparse_vector(text),
                BM25_LEMMA: sparse_vector(lemma),
                BM25_ASCII: sparse_vector(ascii_texts[idx] if ascii_texts else text),
            }
            for idx, (text, lemma) in enumerate(zip(texts, lemmas, strict=True))
        ]


class FakeQueryEmbedder:
    """Search-side embedder: same interface as app.search.embedding.QueryEmbedder."""

    def embed_query(self, text: str) -> QueryVectors:
        normalized = text.strip().lower()
        return QueryVectors(
            normalized=normalized,
            has_diacritics=fold(normalized) != normalized,
            bm25_raw=sparse_vector(normalized),
            bm25_lemma=sparse_vector(normalized),
            bm25_ascii=sparse_vector(fold(normalized)),
            ascii_query=fold(normalized),
            lemma_query=normalized,
        )


class ReadGuardClient:
    """Wraps QdrantClient and records method names (Z-S-1: reads only)."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.calls: list[str] = []

    def __getattr__(self, name: str) -> Any:
        attribute = getattr(self._client, name)
        if callable(attribute):
            self.calls.append(name)
        return attribute
