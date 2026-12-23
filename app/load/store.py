from __future__ import annotations

import uuid
from typing import Any

COLLECTION = "bible_snp"
DENSE_NAME = "dense"
BM25_RAW = "bm25_raw"
BM25_LEMMA = "bm25_lemma"
DENSE_DIM = 1024


class _LazyModels:
    """Lazy access to qdrant_client.models so unit tests can mock/store logic without import."""

    def __getattr__(self, name: str) -> Any:
        from qdrant_client import models

        return getattr(models, name)


_qm = _LazyModels()


def point_id(verse_hash: str) -> str:
    # Deterministic UUID for Qdrant point id (Z-4).
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"bible-snp:{verse_hash}"))


def load_decision(*, existing_doc_hash: str | None, new_doc_hash: str, force: bool) -> str:
    if existing_doc_hash == new_doc_hash and not force:
        return "skip"
    if existing_doc_hash is None:
        return "load"
    return "rebuild"


def get_existing_doc_hash(client: Any, collection: str = COLLECTION) -> str | None:
    if not client.collection_exists(collection):
        return None
    points, _ = client.scroll(
        collection_name=collection,
        limit=1,
        with_payload=["doc_hash"],
        with_vectors=False,
    )
    if not points:
        return None
    payload = points[0].payload or {}
    return payload.get("doc_hash")


def ensure_collection(client: Any, *, collection: str = COLLECTION) -> None:
    if client.collection_exists(collection):
        return
    _create_collection(client, collection)


def recreate_collection(client: Any, *, collection: str = COLLECTION) -> None:
    if client.collection_exists(collection):
        client.delete_collection(collection)
    _create_collection(client, collection)


def _create_collection(client: Any, collection: str) -> None:
    modifier = getattr(getattr(_qm, "Modifier", object()), "IDF", "IDF")
    client.create_collection(
        collection_name=collection,
        vectors_config={
            DENSE_NAME: _qm.VectorParams(
                size=DENSE_DIM,
                distance=_qm.Distance.COSINE,
                hnsw_config=_qm.HnswConfigDiff(m=16, ef_construct=100),
            )
        },
        sparse_vectors_config={
            BM25_RAW: _qm.SparseVectorParams(modifier=modifier),
            BM25_LEMMA: _qm.SparseVectorParams(modifier=modifier),
        },
    )


def build_point(*, verse_hash: str, payload: dict[str, Any], vectors: dict[str, Any]) -> Any:
    return _qm.PointStruct(
        id=point_id(verse_hash),
        payload=payload,
        vector=vectors,
    )


def upsert_points(client: Any, points: list[Any], *, collection: str = COLLECTION) -> None:
    if points:
        client.upsert(collection_name=collection, points=points, wait=True)


def collection_count(client: Any, *, collection: str = COLLECTION) -> int:
    info = client.get_collection(collection)
    return int(getattr(info, "points_count", 0) or 0)
