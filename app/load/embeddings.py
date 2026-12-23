from __future__ import annotations

import os

# onnxruntime validates that external ONNX data lives next to the model file.
# The HF hub default layout (shared blob store) breaks that check, so pin the
# repo-local cache layout. Must be set before fastembed downloads anything.
os.environ.setdefault("HF_HUB_DISABLE_SHARED_BLOBS", "1")

from collections.abc import Callable  # noqa: E402
from typing import Any  # noqa: E402

DENSE_MODEL = "BAAI/bge-m3"
DENSE_DIM = 1024


def _register_bge_m3() -> None:
    # fastembed 0.10 does not ship BAAI/bge-m3 in its catalog; register it
    # from the official ONNX export on Hugging Face (mit license).
    from fastembed import TextEmbedding
    from fastembed.common.model_description import ModelSource, PoolingType

    registered = {m.model for m in TextEmbedding._list_supported_models()}
    if "BAAI/bge-m3" in registered:
        return
    TextEmbedding.add_custom_model(
        model="BAAI/bge-m3",
        pooling=PoolingType.CLS,
        normalization=True,
        sources=ModelSource(hf="BAAI/bge-m3"),
        dim=DENSE_DIM,
        model_file="onnx/model.onnx",
        description="Dense text embeddings, multilingual, 8192 input tokens truncation.",
        license="mit",
        size_in_gb=2.27,
        additional_files=["onnx/model.onnx_data"],
    )


def _default_dense_loader(model_name: str) -> Any:
    from fastembed import TextEmbedding

    _register_bge_m3()
    return TextEmbedding(model_name)


def _default_sparse_loader(_: str) -> Any:
    from fastembed import SparseTextEmbedding

    return SparseTextEmbedding(model_name="Qdrant/bm25")


class Embedder:
    def __init__(
        self,
        dense_model: Any | None = None,
        sparse_raw_model: Any | None = None,
        sparse_lemma_model: Any | None = None,
        *,
        dense_name: str = DENSE_MODEL,
        sparse_name: str = "Qdrant/bm25",
        dense_loader: Callable[[str], Any] = _default_dense_loader,
        sparse_loader: Callable[[str], Any] = _default_sparse_loader,
    ) -> None:
        self._dense = dense_model
        self._sparse_raw = sparse_raw_model
        self._sparse_lemma = sparse_lemma_model
        self._dense_name = dense_name
        self._sparse_name = sparse_name
        self._dense_loader = dense_loader
        self._sparse_loader = sparse_loader

    def _get_dense(self) -> Any:
        if self._dense is None:
            self._dense = self._dense_loader(self._dense_name)
        return self._dense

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
        ascii_texts: list[str] | None = None,
    ) -> dict[str, Any]:
        return self.embed_many([text], [text_lemma], ascii_texts)[0]

    def embed_many(
        self,
        texts: list[str],
        lemmas: list[str],
        ascii_texts: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        ascii_vecs = ascii_texts if ascii_texts is not None else texts
        dense = list(self._get_dense().embed(texts))
        raw = list(self._get_sparse_raw().embed(texts))
        lemma = list(self._get_sparse_lemma().embed(lemmas))
        ascii_sparse = list(self._get_sparse_raw().embed(ascii_vecs))
        return [
            {
                "dense": d,
                "bm25_raw": self._to_plain(r),
                "bm25_lemma": self._to_plain(lemmat),
                "bm25_ascii": self._to_plain(a),
            }
            for d, r, lemmat, a in zip(dense, raw, lemma, ascii_sparse, strict=True)
        ]

    @staticmethod
    def _to_plain(sparse: Any) -> dict[str, list]:
        # fastembed returns SparseEmbedding dataclasses; qdrant wants plain lists.
        return {"indices": list(sparse.indices), "values": list(sparse.values)}
