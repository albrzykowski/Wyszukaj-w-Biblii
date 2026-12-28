"""Query vectorization (SPEC-SEARCH W-S-4, Z-S-4, D-S-4).

Produces query vectors in the same spaces as the corpus: dense BGE-M3
and sparse BM25 (raw/lemma/ascii). Uses the same model names and the
same load-side loaders so query and index stay compatible (Z-S-4).
Models are lazy singletons per QueryEmbedder instance; tests inject fakes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.load.embeddings import DENSE_MODEL, _default_dense_loader, _default_sparse_loader
from app.load.lemmatize import MODEL_NAME as LEMMA_MODEL
from app.load.lemmatize import Lemmatizer
from app.search.normalize import fold, has_diacritics, normalize_query


@dataclass(frozen=True, slots=True)
class QueryVectors:
    normalized: str
    has_diacritics: bool
    # Dense vector (list[float]) compatible with qdrant query_points.
    dense: list[float]
    # Sparse vectors as {"indices": [...], "values": [...]} (qdrant-compatible).
    bm25_raw: dict[str, list]
    bm25_lemma: dict[str, list]
    bm25_ascii: dict[str, list]
    # Folded query text used to build bm25_ascii (W-S-5 fallback uses fold(query)).
    ascii_query: str
    # Lemmatized query text used for dashed underlines (CR-12).
    lemma_query: str = ""


def _to_plain(sparse: Any) -> dict[str, list]:
    return {"indices": list(sparse.indices), "values": list(sparse.values)}


class QueryEmbedder:
    def __init__(
        self,
        *,
        dense_model: Any | None = None,
        sparse_model: Any | None = None,
        lemmatizer: Lemmatizer | None = None,
        dense_name: str = DENSE_MODEL,
        sparse_name: str = "Qdrant/bm25",
        lemma_model: str = LEMMA_MODEL,
        dense_loader: Any = _default_dense_loader,
        sparse_loader: Any = _default_sparse_loader,
    ) -> None:
        self._dense = dense_model
        self._sparse = sparse_model
        self._lemmatizer = lemmatizer
        self._dense_name = dense_name
        self._sparse_name = sparse_name
        self._lemma_model = lemma_model
        self._dense_loader = dense_loader
        self._sparse_loader = sparse_loader

    def _get_dense(self) -> Any:
        if self._dense is None:
            # Default loader registers bge-m3 with fastembed (same as load side, D-S-4).
            self._dense = self._dense_loader(self._dense_name)
        return self._dense

    def _get_sparse(self) -> Any:
        if self._sparse is None:
            self._sparse = self._sparse_loader(self._sparse_name)
        return self._sparse

    def _get_lemmatizer(self) -> Lemmatizer:
        if self._lemmatizer is None:
            self._lemmatizer = Lemmatizer(model_name=self._lemma_model)
        return self._lemmatizer

    def embed_query(self, text: str) -> QueryVectors:
        # W-S-3: the lowercase normalization drives the sparse indices and the
        # lemma path. CR-14: the DENSE vector uses the ORIGINAL text — BGE-M3
        # is case-sensitive and the lowercased form matches far weaker
        # ("Bóg" 0.558 vs "bóg" 0.349); the BM25 tokenizer lowercases anyway
        # (ADR-11), so the normalization is redundant for the sparse path.
        query_text = text.strip()
        normalized = normalize_query(text)
        diacritic = has_diacritics(normalized)
        ascii_query = fold(normalized)
        lemma_text = self._get_lemmatizer().lemmatize(normalized)

        dense = list(next(iter(self._get_dense().embed([query_text]))))
        # Convert numpy floats to plain Python floats for JSON/Qdrant friendliness.
        dense = [float(x) for x in dense]

        sparse = self._get_sparse()
        raw = _to_plain(next(iter(sparse.embed([normalized]))))
        lemma = _to_plain(next(iter(sparse.embed([lemma_text]))))
        ascii_vec = _to_plain(next(iter(sparse.embed([ascii_query]))))

        return QueryVectors(
            normalized=normalized,
            has_diacritics=diacritic,
            dense=dense,
            bm25_raw=raw,
            bm25_lemma=lemma,
            bm25_ascii=ascii_vec,
            ascii_query=ascii_query,
            lemma_query=lemma_text,
        )
