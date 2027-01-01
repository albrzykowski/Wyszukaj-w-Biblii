"""Read-only Qdrant repository for search (CR-21 hard match modes).

One fused query per request: RRF over the two sparse vectors
(`bm25_raw`, `bm25_lemma`) with the recall filter (`match_text`, AND of all
transformed query words on the mode's payload full-text index) attached to
every prefetch and to the query. The recall is a SUPERSET; the backend
verification (verify.py) decides the final hit set — complete by definition.

The full ranking up to `depth` is the single source for pages and counts
(ADR-14). Filters are attached to every prefetch/query. No write methods.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.load.store import (
    BM25_LEMMA,
    BM25_RAW,
    COLLECTION,
)
from app.load.store import (
    _qm as models,
)
from app.search.embedding import QueryVectors
from app.search.match_mode import MatchSpec

# Payload fields needed by the UI (W-S-7) and by the backend verification
# (CR-21: all four text layers); keeps big rankings light.
HIT_PAYLOAD_FIELDS = [
    "book_number",
    "chapter",
    "verse",
    "reference",
    "text",
    "text_ascii",
    "text_lemma",
    "text_lemma_ascii",
]


@dataclass(frozen=True, slots=True)
class SearchFilters:
    testament: str | None = None  # "Stary Testament" | "Nowy Testament" | None
    book_number: int | None = None


@dataclass(slots=True)
class SearchHit:
    point_id: Any
    score: float
    payload: dict[str, Any]


def _match_text_filter(spec: MatchSpec) -> Any:
    # One MatchText per query word, ANDed (CR-21 Table 2, step 1). Words are
    # lowercased here: the index is lowercase:true, and pre-lowering the
    # query side is safe regardless of how Qdrant treats the query string.
    must = [
        models.FieldCondition(
            key=spec.field, match=models.MatchText(text=word.lower())
        )
        for word in spec.tokens
    ]
    return models.Filter(must=must) if must else None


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


def _combined_filter(filters: SearchFilters | None, spec: MatchSpec) -> models.Filter | None:
    """Merge the user filters with the recall filter (CR-21 Table 2, step 1)."""
    recall = _match_text_filter(spec)
    user = _build_filter(filters)
    if recall is None:
        return user
    if user is None:
        return recall
    return models.Filter(must=[*(user.must or []), *recall.must])


def _hit(point: Any) -> SearchHit:
    return SearchHit(
        point_id=point.id,
        score=float(point.score) if point.score is not None else 0.0,
        payload=dict(point.payload or {}),
    )


def _is_empty_vector(vector: Any) -> bool:
    # fastembed drops zero-weight terms; an ultra-common token (e.g. "on")
    # can yield a vector with no indices/values at all.
    if not vector:
        return True
    indices = vector.get("indices") if isinstance(vector, dict) else None
    return not indices


class SearchRepository:
    def __init__(self, client: Any, *, collection: str = COLLECTION) -> None:
        self._client = client
        self._collection = collection

    def for_collection(self, collection: str) -> SearchRepository:
        """A repository bound to another collection on the same client (CR-26)."""
        return SearchRepository(self._client, collection=collection)

    def chapter(self, *, book_number: int, chapter: int) -> list[dict[str, Any]]:
        flt = models.Filter(
            must=[
                models.FieldCondition(
                    key="book_number", match=models.MatchValue(value=book_number)
                ),
                models.FieldCondition(
                    key="chapter", match=models.MatchValue(value=chapter)
                ),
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

    def _non_empty_vectors(self, query: QueryVectors) -> list[tuple[str, Any]]:
        vectors = [(name, self._vector_for(query, name)) for name in (BM25_RAW, BM25_LEMMA)]
        return [(name, vec) for name, vec in vectors if not _is_empty_vector(vec)]

    def _text_rank(self, qfilter: Any, spec: MatchSpec, depth: int) -> Any:
        return self._client.query_points(
            collection_name=self._collection,
            query=models.TextQuery(text=" ".join(spec.tokens)),
            using=spec.field,
            query_filter=qfilter,
            limit=depth,
            with_payload=HIT_PAYLOAD_FIELDS,
            with_vectors=False,
        )

    def _rrf_rank(self, qfilter: Any, vectors: list[tuple[str, Any]], depth: int) -> Any:
        prefetches = [
            models.Prefetch(query=vec, using=name, limit=depth, filter=qfilter)
            for name, vec in vectors
        ]
        return self._client.query_points(
            collection_name=self._collection,
            prefetch=prefetches,
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            query_filter=qfilter,
            limit=depth,
            with_payload=HIT_PAYLOAD_FIELDS,
            with_vectors=False,
        )

    def _run_ranking(
        self, query: QueryVectors, spec: MatchSpec, qfilter: Any, depth: int
    ) -> Any:
        folded_mode = spec.mode == "exact" and spec.field == "text_ascii"
        non_empty = [] if folded_mode else self._non_empty_vectors(query)
        if folded_mode or not non_empty:
            return self._text_rank(qfilter, spec, depth)
        return self._rrf_rank(qfilter, non_empty, depth)

    def ranking(
        self,
        *,
        query: QueryVectors,
        spec: MatchSpec,
        filters: SearchFilters | None = None,
        depth: int = 10_000,
    ) -> list[SearchHit]:
        """Full ranking up to `depth`: one stable order for pages and counts."""
        if depth < 0:
            raise ValueError("depth must be non-negative")
        if depth == 0 or not spec.tokens:
            return []
        qfilter = _combined_filter(filters, spec)
        # CR-23 Option B: with ignore_diacritics the folded query vector has
        # zero overlap with bm25_* spaces; BUG-11: both sparse query vectors
        # can be empty for ultra-common short words like "on" (zero IDF).
        # In both cases rank by BM25 on the mode's payload text index instead
        # of letting a vector query void the working recall filter.
        response = self._run_ranking(query, spec, qfilter, depth)
        return [_hit(p) for p in response.points]

    @staticmethod
    def _vector_for(query: QueryVectors, name: str) -> Any:
        return {
            BM25_RAW: query.bm25_raw,
            BM25_LEMMA: query.bm25_lemma,
        }[name]
