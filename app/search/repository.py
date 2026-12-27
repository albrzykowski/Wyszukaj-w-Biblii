"""Read-only Qdrant repository for search (SPEC-SEARCH W-S-5, Z-S-1, D-S-2/9).

Builds query_points requests with Prefetch + RRF fusion per mode/diacritics.
with_prefetch_scores gives exact per-hit source sets without extra queries.
Filters are attached to every prefetch/query and to count(). No write methods.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.load.store import (
    BM25_ASCII,
    BM25_LEMMA,
    BM25_RAW,
    COLLECTION,
    DENSE_NAME,
)
from app.load.store import (
    _qm as models,
)
from app.search.embedding import QueryVectors

MODES = frozenset({"sens", "słowa", "oba"})


@dataclass(frozen=True, slots=True)
class SearchFilters:
    testament: str | None = None  # "Stary Testament" | "Nowy Testament" | None
    book_number: int | None = None


@dataclass(slots=True)
class SearchHit:
    point_id: Any
    score: float
    payload: dict[str, Any]
    sources: set[str] = field(default_factory=set)


def _build_filter(filters: SearchFilters | None) -> models.Filter | None:
    if filters is None:
        return None
    must: list[models.Condition] = []
    if filters.testament:
        must.append(
            models.FieldCondition(key="testament", match=models.MatchValue(value=filters.testament))
        )
    if filters.book_number is not None:
        must.append(
            models.FieldCondition(
                key="book_number", match=models.MatchValue(value=filters.book_number)
            )
        )
    return models.Filter(must=must) if must else None


def _hit(point: Any, sources: set[str]) -> SearchHit:
    return SearchHit(
        point_id=point.id,
        score=float(point.score) if point.score is not None else 0.0,
        payload=dict(point.payload or {}),
        sources=sources,
    )


class SearchRepository:
    def __init__(self, client: Any, *, collection: str = COLLECTION) -> None:
        self._client = client
        self._collection = collection

    def chapter(self, *, book_number: int, chapter: int) -> list[dict[str, Any]]:
        flt = models.Filter(
            must=[
                models.FieldCondition(
                    key="book_number", match=models.MatchValue(value=book_number)
                ),
                models.FieldCondition(key="chapter", match=models.MatchValue(value=chapter)),
            ]
        )
        points, _ = self._client.scroll(
            collection_name=self._collection,
            scroll_filter=flt,
            with_payload=True,
            with_vectors=False,
            limit=500,
        )
        rows = [dict(p.payload or {}) for p in points]
        rows.sort(key=lambda row: int(row.get("verse", 0)))
        return rows

    def count(self, *, filters: SearchFilters | None = None) -> int:
        result = self._client.count(
            collection_name=self._collection,
            count_filter=_build_filter(filters),
            exact=True,
        )
        return int(result.count)

    def search(
        self,
        *,
        query: QueryVectors,
        mode: str,
        filters: SearchFilters | None = None,
        limit: int,
        offset: int = 0,
        ascii_fallback_threshold: int,
    ) -> list[SearchHit]:
        if limit < 0 or offset < 0:
            raise ValueError("limit and offset must be non-negative")
        if limit == 0:
            return []
        # Fetch enough candidates to support pagination and post-merge offset.
        hits = self._execute(
            query,
            mode,
            _build_filter(filters),
            limit=limit + offset,
            ascii_fallback_threshold=ascii_fallback_threshold,
        )
        return hits[offset : offset + limit]

    def ranking(
        self,
        *,
        query: QueryVectors,
        mode: str,
        filters: SearchFilters | None = None,
        depth: int = 10_000,
        ascii_fallback_threshold: int,
    ) -> list[dict[str, Any]]:
        """Payload-light global ranking for fragment count and cd. context (W-S-7)."""
        if depth < 0:
            raise ValueError("depth must be non-negative")
        hits = self._execute(
            query,
            mode,
            _build_filter(filters),
            limit=depth,
            payload_fields=["book_number", "chapter"],
            collect_sources=False,
            ascii_fallback_threshold=ascii_fallback_threshold,
        )
        return [hit.payload for hit in hits]

    def _execute(
        self,
        query: QueryVectors,
        mode: str,
        qfilter: models.Filter | None,
        *,
        limit: int,
        payload_fields: bool | list[str] = True,
        collect_sources: bool = True,
        ascii_fallback_threshold: int,
    ) -> list[SearchHit]:
        if mode not in MODES:
            raise ValueError(f"unknown search mode: {mode}")
        if limit == 0:
            return []
        if mode == "sens":
            return self._query_dense(
                query, limit=limit, qfilter=qfilter, payload_fields=payload_fields
            )

        names = self._lexical_names(include_ascii=not query.has_diacritics)
        hits = self._fused_search(
            query,
            names,
            include_dense=(mode == "oba"),
            limit=limit,
            qfilter=qfilter,
            payload_fields=payload_fields,
            collect_sources=collect_sources,
        )
        if query.has_diacritics and len(hits) < ascii_fallback_threshold:
            names = self._lexical_names(include_ascii=True)
            hits = self._fused_search(
                query,
                names,
                include_dense=(mode == "oba"),
                limit=limit,
                qfilter=qfilter,
                payload_fields=payload_fields,
                collect_sources=collect_sources,
            )
        return hits

    @staticmethod
    def _lexical_names(*, include_ascii: bool) -> list[str]:
        names = [BM25_RAW, BM25_LEMMA]
        if include_ascii:
            names.append(BM25_ASCII)
        return names

    @staticmethod
    def _vector_for(query: QueryVectors, name: str) -> Any:
        return {
            DENSE_NAME: query.dense,
            BM25_RAW: query.bm25_raw,
            BM25_LEMMA: query.bm25_lemma,
            BM25_ASCII: query.bm25_ascii,
        }[name]

    def _query_dense(
        self,
        query: QueryVectors,
        *,
        limit: int,
        qfilter: models.Filter | None,
        payload_fields: bool | list[str] = True,
    ) -> list[SearchHit]:
        response = self._client.query_points(
            collection_name=self._collection,
            query=query.dense,
            using=DENSE_NAME,
            query_filter=qfilter,
            limit=limit,
            with_payload=payload_fields,
            with_vectors=False,
        )
        # Cosine 0 means no semantic relation; drop Qdrant's zero-score fillers.
        return [_hit(p, {DENSE_NAME}) for p in response.points if (p.score or 0.0) > 0.0]

    def _fused_search(
        self,
        query: QueryVectors,
        names: list[str],
        *,
        include_dense: bool,
        limit: int,
        qfilter: models.Filter | None,
        payload_fields: bool | list[str] = True,
        collect_sources: bool = True,
    ) -> list[SearchHit]:
        # Dense first, then lexical, matching W-S-5 index order.
        used = ([DENSE_NAME] if include_dense else []) + names
        prefetches = [
            models.Prefetch(
                query=self._vector_for(query, name),
                using=name,
                limit=limit,
                filter=qfilter,
            )
            for name in used
        ]
        response = self._client.query_points(
            collection_name=self._collection,
            prefetch=prefetches,
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            query_filter=qfilter,
            limit=limit,
            with_payload=payload_fields,
            with_vectors=False,
            with_prefetch_scores=True,
        )
        hits: list[SearchHit] = []
        for p in response.points:
            # A point is a real hit only if at least one index gave a positive score.
            positive = [
                i
                for i, r in enumerate(p.prefetch or [])
                if r is not None and (r.score or 0.0) > 0.0
            ]
            if not positive:
                continue
            sources = {used[i] for i in positive} if collect_sources else set()
            hits.append(_hit(p, sources))
        return hits
