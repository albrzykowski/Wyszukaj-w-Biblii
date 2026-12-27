"""Cross-encoder reranking (SPEC-SEARCH W-S-6, D-S-3).

One interface for both the real model and the Null Object used when
RERANKER_ENABLED=false, so the pipeline has no branch for disabled reranking.
Only the first top_k hits (RESULTS_PER_PAGE) are scored in one batch pass.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any, Protocol

from app.search.repository import SearchHit

# Required before fastembed downloads models with external ONNX data.
os.environ.setdefault("HF_HUB_DISABLE_SHARED_BLOBS", "1")

RERANK_MODEL = "BAAI/bge-reranker-v2-m3"


class Reranker(Protocol):
    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]: ...


def _default_loader(model_name: str) -> Any:
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(model_name)


class NullReranker:
    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        return list(hits)


class CrossEncoderReranker:
    def __init__(
        self,
        encoder: Any | None = None,
        *,
        top_k: int,
        model_name: str = RERANK_MODEL,
        loader: Callable[[str], Any] = _default_loader,
    ) -> None:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        self._encoder = encoder
        self._top_k = top_k
        self._model_name = model_name
        self._loader = loader

    def _get_encoder(self) -> Any:
        if self._encoder is None:
            self._encoder = self._loader(self._model_name)
        return self._encoder

    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        if not hits:
            return []
        head = hits[: self._top_k]
        tail = hits[self._top_k :]
        documents = [str(hit.payload.get("text", "")) for hit in head]
        scores = list(self._get_encoder().rerank(query, documents))
        if len(scores) != len(head):
            raise ValueError("reranker must return one score per document")
        # Stable sort: equal scores keep their original rank (determinism, Z-S-4).
        pairs = sorted(zip(scores, head, strict=True), key=lambda pair: pair[0], reverse=True)
        reranked = [hit for _, hit in pairs]
        return reranked + tail


def make_reranker(
    enabled: bool,
    *,
    top_k: int,
    encoder: Any | None = None,
    loader: Callable[[str], Any] = _default_loader,
) -> Reranker:
    if not enabled:
        return NullReranker()
    return CrossEncoderReranker(encoder, top_k=top_k, loader=loader)
