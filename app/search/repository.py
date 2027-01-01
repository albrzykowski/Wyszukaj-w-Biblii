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
from app.search.match_mode import MatchAnd, MatchOr, MatchSpec, MatchTerm, spec_tree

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


def _match_text_filter(words: list[str], field: str) -> Any:
    # One MatchText per word, ANDed (CR-21 Table 2, step 1). Words are
    # lowercased here: the index is lowercase:true, and pre-lowering the
    # query side is safe regardless of how Qdrant treats the query string.
    must = [
        models.FieldCondition(key=field, match=models.MatchText(text=word.lower()))
        for word in words
    ]
    return models.Filter(must=must) if must else None


def _term_filter(term: MatchTerm, field: str) -> Any:
    """Recall filter for one prepared leaf (CR-30).

    An empty phrase (no word characters) matches nothing, so a positive
    empty term constrains nothing here (the superset is corrected by
    verification) and a negated one matches everything (NOT of nothing).
    """
    words = [word.lower() for word in term.words]
    if not words:
        return None
    conditions = [
        models.FieldCondition(key=field, match=models.MatchText(text=word)) for word in words
    ]
    if term.negated:
        return models.Filter(must_not=conditions)
    return models.Filter(must=conditions)


def _tree_filter(node: Any, field: str) -> Any:
    """Map the boolean tree 1:1 onto a Qdrant filter (CR-30).

    AND -> must, OR -> should (a nested should-only filter requires at
    least one branch), NOT -> must_not. The result stays a SUPERSET:
    phrase adjacency is checked by verification, not here.
    """
    if isinstance(node, MatchTerm):
        return _term_filter(node, field)
    parts = [f for f in (_tree_filter(child, field) for child in node.children) if f is not None]
    if not parts:
        return None
    return _combine_same_level(node, parts)


def _combine_same_level(node: Any, parts: list[Any]) -> Any:
    if isinstance(node, MatchAnd):
        return parts[0] if len(parts) == 1 else models.Filter(must=parts)
    if len(parts) < len(node.children):
        # MatchOr with an unconstrained branch matches everything
        return None
    return parts[0] if len(parts) == 1 else models.Filter(should=parts)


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


def _combined_filter(filters: SearchFilters | None, spec: MatchSpec) -> Any:
    """Merge the user filters with the recall filter (CR-21 T2 s1, CR-30)."""
    tree = spec_tree(spec)
    if isinstance(tree, MatchTerm) and not tree.negated:
        return _flat_filter(filters, tree, spec.field)
    parts = [
        f
        for f in (_build_filter(filters), _tree_filter(tree, spec.field))
        if f is not None
    ]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else models.Filter(must=parts)


def _flat_filter(filters: SearchFilters | None, term: MatchTerm, field: str) -> Any:
    """Single-phrase path: recall words ANDed flat with the user filters."""
    recall = _match_text_filter(term.words, field)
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


def _has_negation(tree: Any) -> bool:
    """True when any leaf of the (prepared) tree is negated."""
    if isinstance(tree, MatchTerm):
        return tree.negated
    if isinstance(tree, (MatchAnd, MatchOr)):
        return any(_has_negation(child) for child in tree.children)
    return False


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
        tree = spec_tree(spec)
        hits = self._ranking_hits(query, spec, qfilter, depth, tree)
        # Z-S-4: BM25/RRF ties come back in a non-deterministic order; the
        # (score desc, point id) tie-break makes the ranking deterministic.
        return sorted(hits, key=lambda hit: (-hit.score, str(hit.point_id)))

    def _ranking_hits(
        self, query: QueryVectors, spec: MatchSpec, qfilter: Any, depth: int, tree: Any
    ) -> list[SearchHit]:
        if isinstance(tree, MatchTerm) and not tree.negated:
            # CR-23 Option B / BUG-11: with ignore_diacritics the folded query
            # vector has zero overlap with bm25_* spaces; both sparse query
            # vectors can be empty for ultra-common short words like "on".
            # In both cases rank by BM25 on the mode's payload text index
            # instead of letting a vector query void the recall filter.
            response = self._run_ranking(query, spec, qfilter, depth)
            return [_hit(p) for p in response.points]
        return self._boolean_rank(spec, qfilter, depth, tree=tree)

    def _boolean_rank(
        self, spec: MatchSpec, qfilter: Any, depth: int, *, tree: Any
    ) -> list[SearchHit]:
        """CR-30: complete recall for operator queries.

        Vector/ANN retrieval cannot reach documents sharing no term with the
        query — a match decided purely by a NOT branch (e.g. `p OR NOT q`
        with ¬p ∧ ¬q) is unreachable that way, and a top-level `should` is
        not enforced as a filter in the search path. So operator queries
        rank by BM25 over the POSITIVE words (TextQuery on the mode's index)
        and, when the tree negates, the scored set is completed from a
        filtered scroll (score 0, deterministic id order). The merged list
        is the single stable ranking for pages and counts (ADR-14).
        """
        scored: list[SearchHit] = []
        if spec.tokens:
            response = self._client.query_points(
                collection_name=self._collection,
                query=models.TextQuery(text=" ".join(spec.tokens)),
                using=spec.field,
                query_filter=qfilter,
                limit=depth,
                with_payload=HIT_PAYLOAD_FIELDS,
                with_vectors=False,
            )
            scored = [_hit(p) for p in response.points]
        if not _has_negation(tree):
            return scored
        seen = {hit.point_id for hit in scored}
        return scored + self._scroll_unscored(qfilter, depth, seen)
    def _scroll_unscored(self, qfilter: Any, depth: int, exclude: set[Any]) -> list[SearchHit]:
        hits: list[SearchHit] = []
        offset: Any = None
        while len(hits) < depth:
            points, offset = self._client.scroll(
                collection_name=self._collection,
                scroll_filter=qfilter,
                with_payload=HIT_PAYLOAD_FIELDS,
                with_vectors=False,
                limit=256,
                offset=offset,
            )
            hits.extend(
                SearchHit(point_id=p.id, score=0.0, payload=dict(p.payload or {}))
                for p in points
                if p.id not in exclude
            )
            if offset is None:
                break
        return hits[:depth]

    @staticmethod
    def _vector_for(query: QueryVectors, name: str) -> Any:
        return {
            BM25_RAW: query.bm25_raw,
            BM25_LEMMA: query.bm25_lemma,
        }[name]
