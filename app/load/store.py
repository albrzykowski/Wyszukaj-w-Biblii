from __future__ import annotations

import uuid
from typing import Any

COLLECTION = "bible_snp"
BM25_RAW = "bm25_raw"
BM25_LEMMA = "bm25_lemma"
# CR-21: payload full-text index fields (recall filter `match_text`);
# CR-23: three fields (text_lemma_ascii removed with the forms_ascii mode).
TEXT = "text"
TEXT_ASCII = "text_ascii"
TEXT_LEMMA = "text_lemma"
TEXT_INDEX_FIELDS = (TEXT, TEXT_ASCII, TEXT_LEMMA)


class _LazyModels:
    def __getattr__(self, name: str) -> Any:
        from qdrant_client import models

        return getattr(models, name)


_qm = _LazyModels()


def point_id(verse_hash: str, bible_id: str) -> str:
    # CR-26: the namespace carries the bible id, so identical verse content
    # in two translations keeps distinct ids (safe for a future merge).
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"bible-{bible_id}:{verse_hash}"))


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
        sparse_vectors_config={
            BM25_RAW: _qm.SparseVectorParams(modifier=modifier),
            BM25_LEMMA: _qm.SparseVectorParams(modifier=modifier),
        },
    )
    # CR-21: recall filter (`match_text`) runs on payload full-text indexes;
    # lowercase on the index makes one index serve both ignore_case states.
    # Folded field: ascii_folding folds BOTH sides (query with/without ogonki).
    # BUG-11 / CR-23: scoring on ALL text indexes so ranking can fall back to
    # TextQuery (BM25 on the index) when sparse query vectors are empty (e.g.
    # ultra-common short words like "on") — same class of bug as CR-21 Option B,
    # where a vector-space ranking voided a working recall filter.
    for field_name in TEXT_INDEX_FIELDS:
        folded = field_name == TEXT_ASCII  # CR-23: only text_ascii is folded
        client.create_payload_index(
            collection_name=collection,
            field_name=field_name,
            field_schema=_qm.TextIndexParams(
                type=_qm.TextIndexType.TEXT,
                tokenizer=_qm.TokenizerType.WORD,
                lowercase=True,
                ascii_folding=True if folded else None,
                scoring=True,
            ),
            wait=True,
        )


def build_point(*, verse_hash: str, payload: dict[str, Any], vectors: dict[str, Any]) -> Any:
    return _qm.PointStruct(
        id=point_id(verse_hash, payload["bible"]),
        payload=payload,
        vector=vectors,
    )


def upsert_points(
    client: Any,
    points: list[Any],
    *,
    collection: str = COLLECTION,
    batch_size: int = 512,
) -> None:
    # BUG-9: 31k points in one request exceed Qdrant's max_request_size_mb;
    # upload in chunks (deterministic uuid5 ids make retries idempotent).
    for start in range(0, len(points), batch_size):
        client.upsert(
            collection_name=collection, points=points[start : start + batch_size], wait=True
        )


def collection_count(client: Any, *, collection: str = COLLECTION) -> int:
    info = client.get_collection(collection)
    return int(getattr(info, "points_count", 0) or 0)
