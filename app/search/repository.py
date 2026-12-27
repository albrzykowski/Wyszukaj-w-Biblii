"""Read-only Qdrant repository for search (SPEC-SEARCH W-S-5, Z-S-1, D-S-2/9).

Builds query_points requests with Prefetch + RRF fusion per mode/diacritics.
with_prefetch_scores gives exact per-hit source sets without extra queries.

One fused query per search request returns the full ranking up to `depth`
with the fields the UI needs; the service slices pages from it. Qdrant's
RRF ordering is not prefix-stable across different limits, so limit/offset
pagination against separate queries can duplicate or skip hits at page
boundaries — slicing one stable ranking cannot. Filters are attached to
every prefetch/query. No write methods.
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
# Payload fields needed by the UI (W-S-7/W-S-8); keeps big rankings light.
HIT_PAYLOAD_FIELDS = ["book_number", "chapter", "verse", "reference", "text"]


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

    def ranking(
        self,
        *,
        query: QueryVectors,
        mode: str,
        filters: SearchFilters | None = None,
        depth: int = 10_000,
        ascii_fallback_threshold: int,
        min_dense_score: float,
    ) -> list[SearchHit]:
        """Full ranking up to `depth`: one stable order for pages and counts.

        The service slices pages from this list, counts matched verses and
        fragments (W-S-7) and reads the previous hit for the "cd." marker.
        Dense-only hits below `min_dense_score` are dropped (CR-3); lexical
        hits are never thresholded.
        """
        if depth < 0:
            raise ValueError("depth must be non-negative")
        return self._execute(
            query,
            mode,
            _build_filter(filters),
            limit=depth,
            ascii_fallback_threshold=ascii_fallback_threshold,
            min_dense_score=min_dense_score,
        )

    def _execute(
        self,
        query: QueryVectors,
        mode: str,
        qfilter: models.Filter | None,
        *,
        limit: int,
        ascii_fallback_threshold: int,
        min_dense_score: float,
    ) -> list[SearchHit]:
        if mode not in MODES:
            raise ValueError(f"unknown search mode: {mode}")
        if limit == 0:
            return []
        if mode == "sens":
            return self._query_dense(
                query, limit=limit, qfilter=qfilter, min_dense_score=min_dense_score
            )

        names = self._lexical_names(include_ascii=not query.has_diacritics)
        hits = self._fused_search(
            query,
            names,
            include_dense=(mode == "oba"),
            limit=limit,
            qfilter=qfilter,
            min_dense_score=min_dense_score,
        )
        if query.has_diacritics and len(hits) < ascii_fallback_threshold:
            names = self._lexical_names(include_ascii=True)
            hits = self._fused_search(
                query,
                names,
                include_dense=(mode == "oba"),
                limit=limit,
                qfilter=qfilter,
                min_dense_score=min_dense_score,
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
        min_dense_score: float,
    ) -> list[SearchHit]:
        response = self._client.query_points(
            collection_name=self._collection,
            query=query.dense,
            using=DENSE_NAME,
            query_filter=qfilter,
            limit=limit,
            with_payload=HIT_PAYLOAD_FIELDS,
            with_vectors=False,
        )
        # The score IS the cosine: drop zero-score fillers and, per CR-3,
        # hits below the similarity threshold.
        return [
            _hit(p, {DENSE_NAME})
            for p in response.points
            if (p.score or 0.0) > 0.0 and (p.score or 0.0) >= min_dense_score
        ]

    def _fused_search(
        self,
        query: QueryVectors,
        names: list[str],
        *,
        include_dense: bool,
        limit: int,
        qfilter: models.Filter | None,
        min_dense_score: float,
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
            with_payload=HIT_PAYLOAD_FIELDS,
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
            sources = {used[i] for i in positive}
            # CR-3: a DENSE-ONLY hit must clear the similarity threshold.
            # The fused RRF score is a rank sum, not a cosine — the cosine
            # lives in the dense prefetch result.
            if sources == {DENSE_NAME}:
                dense_score = float(p.prefetch[used.index(DENSE_NAME)].score or 0.0)
                if dense_score < min_dense_score:
                    continue
            hits.append(_hit(p, sources))
        return hits
