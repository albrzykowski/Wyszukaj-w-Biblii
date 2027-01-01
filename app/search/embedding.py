"""Query vectorization (lexical only; CR-19/CR-21).

Produces the query's sparse vectors in the same spaces as the corpus
(bm25_raw, bm25_lemma) and the lemmatized query text used by the match
modes. Same model names as the load side (Z-S-4). Models are lazy
singletons per QueryEmbedder instance; tests inject fakes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.load.embeddings import _default_sparse_loader
from app.load.lemmatize import MODEL_NAME as LEMMA_MODEL
from app.load.lemmatize import Lemmatizer
from app.search.normalize import normalize_query


@dataclass(frozen=True, slots=True)
class QueryVectors:
    normalized: str
    # Sparse vectors as {"indices": [...], "values": [...]} (qdrant-compatible).
    bm25_raw: dict[str, list]
    bm25_lemma: dict[str, list]
    # Lemmatized query text (same lemmatizer as the loader, W-4); input to
    # the `forms`/`forms_ascii` match modes and dashed underlines (CR-12).
    lemma_query: str


def _to_plain(sparse: Any) -> dict[str, list]:
    return {"indices": list(sparse.indices), "values": list(sparse.values)}


class QueryEmbedder:
    def __init__(
        self,
        *,
        sparse_model: Any | None = None,
        lemmatizer: Lemmatizer | None = None,
        sparse_name: str = "Qdrant/bm25",
        lemma_model: str = LEMMA_MODEL,
        sparse_loader: Any = _default_sparse_loader,
    ) -> None:
        self._sparse = sparse_model
        self._lemmatizer = lemmatizer
        self._sparse_name = sparse_name
        self._lemma_model = lemma_model
        self._sparse_loader = sparse_loader

    def _get_sparse(self) -> Any:
        if self._sparse is None:
            self._sparse = self._sparse_loader(self._sparse_name)
        return self._sparse

    def _get_lemmatizer(self) -> Lemmatizer:
        if self._lemmatizer is None:
            self._lemmatizer = Lemmatizer(model_name=self._lemma_model)
        return self._lemmatizer

    def lemmatize(self, text: str) -> str:
        """Lemmatize with the same lemmatizer as the loader (W-4); CR-30."""
        return self._get_lemmatizer().lemmatize(text)

    def embed_query(self, text: str) -> QueryVectors:
        # W-S-3: the lowercase normalization drives the sparse indices;
        # the BM25 tokenizer lowercases anyway (ADR-11).
        normalized = normalize_query(text)
        lemma_text = self._get_lemmatizer().lemmatize(normalized)

        sparse = self._get_sparse()
        raw = _to_plain(next(iter(sparse.embed([normalized]))))
        lemma = _to_plain(next(iter(sparse.embed([lemma_text]))))

        return QueryVectors(
            normalized=normalized,
            bm25_raw=raw,
            bm25_lemma=lemma,
            lemma_query=lemma_text,
        )
