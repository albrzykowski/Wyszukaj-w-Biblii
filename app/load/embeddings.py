from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any


def _default_sparse_loader(_: str) -> Any:
    from fastembed import SparseTextEmbedding

    return SparseTextEmbedding(model_name="Qdrant/bm25")


def _default_parallel() -> int:
    # fastembed data-parallel workers: leave one core for the rest of the system.
    return max(1, (os.cpu_count() or 2) - 1)


class Embedder:
    def __init__(
        self,
        sparse_raw_model: Any | None = None,
        sparse_lemma_model: Any | None = None,
        *,
        sparse_name: str = "Qdrant/bm25",
        parallel: int | None = None,
        sparse_loader: Callable[[str], Any] = _default_sparse_loader,
    ) -> None:
        self._sparse_raw = sparse_raw_model
        self._sparse_lemma = sparse_lemma_model
        self._sparse_name = sparse_name
        self._parallel = parallel if parallel is not None else _default_parallel()
        self._sparse_loader = sparse_loader

    def _get_sparse_raw(self) -> Any:
        if self._sparse_raw is None:
            self._sparse_raw = self._sparse_loader(self._sparse_name)
        return self._sparse_raw

    def _get_sparse_lemma(self) -> Any:
        if self._sparse_lemma is None:
            self._sparse_lemma = self._get_sparse_raw()
        return self._sparse_lemma

    def embed(
        self,
        text: str,
        text_lemma: str,
    ) -> dict[str, Any]:
        return self.embed_many([text], [text_lemma])[0]

    def embed_many(
        self,
        texts: list[str],
        lemmas: list[str],
        *,
        batch_size: int = 128,
    ) -> list[dict[str, Any]]:
        if len(texts) != len(lemmas):
            raise ValueError("texts and lemmas must have the same length")
        if batch_size < 1:
            raise ValueError("batch_size must be at least 1")

        results: list[dict[str, Any]] = []
        for start in range(0, len(texts), batch_size):
            chunk_text = texts[start : start + batch_size]
            chunk_lemma = lemmas[start : start + batch_size]
            raw = self._get_sparse_raw().embed(chunk_text)
            lemma = self._get_sparse_lemma().embed(chunk_lemma)
            for r, lemmat in zip(raw, lemma, strict=True):
                results.append(
                    {
                        "bm25_raw": self._to_plain(r),
                        "bm25_lemma": self._to_plain(lemmat),
                    }
                )
        return results

    @staticmethod
    def _to_plain(sparse: Any) -> dict[str, list]:
        # fastembed returns SparseEmbedding dataclasses; qdrant wants plain lists.
        return {"indices": list(sparse.indices), "values": list(sparse.values)}
