from __future__ import annotations

import sys
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from app.load.store import BM25_ASCII, BM25_LEMMA, BM25_RAW, COLLECTION, DENSE_NAME
from app.search import repository
from app.search.embedding import QueryVectors
from app.search.repository import SearchFilters, SearchRepository

models: Any = None  # set by the qdrant_models fixture (real qdrant_client or a fake)


@pytest.fixture(autouse=True)
def qdrant_models(monkeypatch):
    # Unit tests run without qdrant_client installed (nix-shell); use real models when present.
    try:
        from qdrant_client import models as real_models
    except ModuleNotFoundError:
        real_models = SimpleNamespace(
            Filter=lambda **kw: SimpleNamespace(**kw),
            FieldCondition=lambda **kw: SimpleNamespace(**kw),
            MatchValue=lambda **kw: SimpleNamespace(**kw),
            Prefetch=lambda **kw: SimpleNamespace(**kw),
            PrefetchResult=lambda **kw: SimpleNamespace(**kw),
            FusionQuery=lambda **kw: SimpleNamespace(**kw),
            Fusion=SimpleNamespace(RRF="RRF"),
        )
    monkeypatch.setattr(repository, "models", real_models)
    monkeypatch.setattr(sys.modules[__name__], "models", real_models)
    return real_models


@dataclass
class _Point:
    id: Any
    score: float | None = None
    payload: dict[str, Any] | None = None
    prefetch: list[Any] | None = None


@dataclass
class _Response:
    points: list[_Point]


class FakeQdrantClient:
    def __init__(self, responses: list[list[_Point]] | None = None):
        self.responses = list(responses or [])
        self.calls: list[dict[str, Any]] = []
        self.scroll_calls: list[dict[str, Any]] = []

    def query_points(self, **kwargs):
        self.calls.append(kwargs)
        points = self.responses.pop(0) if self.responses else []
        limit = kwargs.get("limit")
        if limit is not None:
            points = points[:limit]
        return _Response(points=points)

    def scroll(self, **kwargs):
        self.scroll_calls.append(kwargs)
        return ([_Point(id=1, payload={"verse": 2}), _Point(id=2, payload={"verse": 1})], None)


def _qv(*, diacritic: bool) -> QueryVectors:
    return QueryVectors(
        normalized="światłość" if diacritic else "swiatlosc",
        has_diacritics=diacritic,
        dense=[0.1, 0.2],
        bm25_raw={"indices": [1], "values": [1.0]},
        bm25_lemma={"indices": [2], "values": [1.0]},
        bm25_ascii={"indices": [3], "values": [1.0]},
        ascii_query="swiatlosc",
    )


def _filters() -> SearchFilters:
    return SearchFilters(testament="Stary Testament", book_number=1)


def _fused_point(point_id: str, score: float, *present: bool) -> _Point:
    # One prefetch result slot per index; None means the point did not hit it.
    return _Point(
        id=point_id,
        score=score,
        payload={"reference": point_id},
        prefetch=[models.PrefetchResult(score=0.1) if ok else None for ok in present],
    )


def test_ws5_sens_mode_queries_dense_only_no_fusion() -> None:
    client = FakeQdrantClient(
        responses=[[_Point(id="p1", score=0.9, payload={"reference": "Rdz 1,1"})]]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="sens",
        filters=_filters(),
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["p1"]
    assert hits[0].sources == {DENSE_NAME}
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["collection_name"] == COLLECTION
    assert call["using"] == DENSE_NAME
    assert call["query"] == [0.1, 0.2]
    assert "prefetch" not in call
    assert call["query_filter"] is not None


def test_ws5_slowa_diacritic_uses_raw_lemma_then_fallback_ascii() -> None:
    client = FakeQdrantClient(
        responses=[
            [_fused_point("a", 0.7, True, False)],
            [_fused_point("a", 0.8, True, False), _fused_point("b", 0.6, False, False, True)],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="słowa",
        filters=None,
        ascii_fallback_threshold=2,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["a", "b"]
    assert hits[0].sources == {BM25_RAW}
    assert hits[1].sources == {BM25_ASCII}
    assert len(client.calls) == 2
    assert [p.using for p in client.calls[0]["prefetch"]] == [BM25_RAW, BM25_LEMMA]
    assert [p.using for p in client.calls[1]["prefetch"]] == [
        BM25_RAW,
        BM25_LEMMA,
        BM25_ASCII,
    ]
    assert all(c["with_prefetch_scores"] is True for c in client.calls)
    expected_fusion = models.FusionQuery(fusion=models.Fusion.RRF)
    assert all(c["query"] == expected_fusion for c in client.calls)


def test_ws5_slowa_diacritic_no_fallback_when_hits_at_threshold() -> None:
    client = FakeQdrantClient(
        responses=[[_fused_point("a", 0.7, True, True), _fused_point("b", 0.6, False, True)]]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="słowa",
        filters=None,
        ascii_fallback_threshold=2,
        min_dense_score=0.0,
    )

    assert len(hits) == 2
    assert len(client.calls) == 1
    assert [p.using for p in client.calls[0]["prefetch"]] == [BM25_RAW, BM25_LEMMA]


def test_ws5_slowa_no_diacritic_includes_ascii_from_start() -> None:
    client = FakeQdrantClient(responses=[[_fused_point("a", 0.8, True, False, True)]])
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=False),
        mode="słowa",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["a"]
    assert hits[0].sources == {BM25_RAW, BM25_ASCII}
    fused = client.calls[0]
    assert [p.using for p in fused["prefetch"]] == [BM25_RAW, BM25_LEMMA, BM25_ASCII]
    assert len(client.calls) == 1


def test_ws5_oba_includes_dense_and_lexical() -> None:
    client = FakeQdrantClient(
        responses=[
            [
                _fused_point("a", 0.9, True, True, True, True),
                _fused_point("b", 0.8, True, False, True, False),
            ]
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=False),
        mode="oba",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["a", "b"]
    assert hits[0].sources == {DENSE_NAME, BM25_RAW, BM25_LEMMA, BM25_ASCII}
    assert hits[1].sources == {DENSE_NAME, BM25_LEMMA}
    assert [p.using for p in client.calls[0]["prefetch"]] == [
        DENSE_NAME,
        BM25_RAW,
        BM25_LEMMA,
        BM25_ASCII,
    ]


def test_ws5_zero_score_filler_points_are_dropped() -> None:
    # Dense cosine 0 / empty prefetch slots mean "no match", not a hit.
    # The diacritic query with 1 hit also triggers the ASCII fallback (W-S-5).
    client = FakeQdrantClient(
        responses=[
            [
                _Point(id="zero", score=0.0, payload={"reference": "z"}, prefetch=None),
                _fused_point("a", 0.8, True, True),
            ],
            [_fused_point("a", 0.8, True, True)],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="słowa",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["a"]


def test_filters_are_attached_to_every_prefetch_and_the_query() -> None:
    client = FakeQdrantClient(responses=[[_fused_point("a", 0.8, True, True)]])
    repo = SearchRepository(client)

    repo.ranking(
        query=_qv(diacritic=True),
        mode="słowa",
        filters=_filters(),
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    search_filter = client.calls[0]["query_filter"]
    keys = {(c.key, c.match.value) for c in search_filter.must}
    assert keys == {("testament", "Stary Testament"), ("book_number", 1)}
    assert all(p.filter == search_filter for p in client.calls[0]["prefetch"])


def test_ranking_depth_caps_the_fetched_list() -> None:
    client = FakeQdrantClient(
        responses=[[_fused_point(f"p{i}", 1.0 - i / 100, True, True) for i in range(5)]]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="słowa",
        filters=None,
        depth=3,
        ascii_fallback_threshold=0,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["p0", "p1", "p2"]
    assert client.calls[0]["limit"] == 3
    assert client.calls[0]["prefetch"][0].limit == 3


def test_read_only_repository_has_no_write_methods() -> None:
    # Z-S-1: search code must not expose write operations.
    repo = SearchRepository(FakeQdrantClient())
    for name in ("upsert", "delete", "create_collection", "delete_collection", "set_payload"):
        assert not hasattr(repo, name)


def test_chapter_fetch_uses_scroll_and_sorts_by_verse() -> None:
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    rows = repo.chapter(book_number=1, chapter=1)

    assert [r["verse"] for r in rows] == [1, 2]
    call = client.scroll_calls[0]
    assert call["collection_name"] == COLLECTION
    assert call["with_payload"] is True
    assert call["with_vectors"] is False


@pytest.mark.parametrize("mode", ["invalid", "", "SENS"])
def test_unknown_mode_is_rejected(mode: str) -> None:
    repo = SearchRepository(FakeQdrantClient())
    with pytest.raises(ValueError, match="unknown search mode"):
        repo.ranking(
            query=_qv(diacritic=True), mode=mode, ascii_fallback_threshold=10, min_dense_score=0.0
        )


def test_cr3_dense_only_hits_below_threshold_are_dropped() -> None:
    # Dense-only hit with a weak cosine is not a "hit" (CR-3).
    client = FakeQdrantClient(
        responses=[
            [
                _Point(
                    id="weak",
                    score=0.9,
                    payload={"reference": "w"},
                    prefetch=[models.PrefetchResult(score=0.2)],
                ),
                _Point(
                    id="strong",
                    score=0.8,
                    payload={"reference": "s"},
                    prefetch=[models.PrefetchResult(score=0.5)],
                ),
            ],
            [
                _Point(
                    id="weak",
                    score=0.9,
                    payload={"reference": "w"},
                    prefetch=[models.PrefetchResult(score=0.2)],
                ),
                _Point(
                    id="strong",
                    score=0.8,
                    payload={"reference": "s"},
                    prefetch=[models.PrefetchResult(score=0.5)],
                ),
            ],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="oba",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.4,
    )

    assert [h.point_id for h in hits] == ["strong"]


def test_cr3_lexical_hits_are_never_thresholded() -> None:
    # A hit with any lexical source stays regardless of the dense score.
    client = FakeQdrantClient(
        responses=[
            [
                _Point(
                    id="mixed",
                    score=0.9,
                    payload={"reference": "m"},
                    prefetch=[models.PrefetchResult(score=0.05), models.PrefetchResult(score=3.0)],
                )
            ],
            [
                _Point(
                    id="mixed",
                    score=0.9,
                    payload={"reference": "m"},
                    prefetch=[models.PrefetchResult(score=0.05), models.PrefetchResult(score=3.0)],
                )
            ],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="oba",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.4,
    )

    assert [h.point_id for h in hits] == ["mixed"]
    # CR-14: the weak dense score (0.05 < threshold) does not count toward
    # the sources — the hit survives via lexical and is badged accordingly.
    assert hits[0].sources == {BM25_RAW}


def test_cr3_sens_mode_respects_the_threshold() -> None:
    client = FakeQdrantClient(
        responses=[
            [
                _Point(id="weak", score=0.2, payload={"reference": "w"}),
                _Point(id="strong", score=0.6, payload={"reference": "s"}),
            ]
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="sens",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.4,
    )

    assert [h.point_id for h in hits] == ["strong"]


def test_cr3_threshold_zero_disables_filtering() -> None:
    client = FakeQdrantClient(
        responses=[
            [
                _Point(
                    id="weak",
                    score=0.9,
                    payload={"reference": "w"},
                    prefetch=[models.PrefetchResult(score=0.05)],
                )
            ],
            [
                _Point(
                    id="weak",
                    score=0.9,
                    payload={"reference": "w"},
                    prefetch=[models.PrefetchResult(score=0.05)],
                )
            ],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="oba",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.0,
    )

    assert [h.point_id for h in hits] == ["weak"]


def test_cr14_strong_dense_score_counts_toward_sources() -> None:
    client = FakeQdrantClient(
        responses=[
            [
                _Point(
                    id="mixed",
                    score=0.9,
                    payload={"reference": "m"},
                    prefetch=[models.PrefetchResult(score=0.5), models.PrefetchResult(score=3.0)],
                )
            ],
            [
                _Point(
                    id="mixed",
                    score=0.9,
                    payload={"reference": "m"},
                    prefetch=[models.PrefetchResult(score=0.5), models.PrefetchResult(score=3.0)],
                )
            ],
        ]
    )
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=True),
        mode="oba",
        filters=None,
        ascii_fallback_threshold=10,
        min_dense_score=0.4,
    )

    assert [h.point_id for h in hits] == ["mixed"]
    assert hits[0].sources == {DENSE_NAME, BM25_RAW}  # badge "oba"
