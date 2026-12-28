from __future__ import annotations

import sys
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from app.load.store import BM25_ASCII, BM25_LEMMA, BM25_RAW, COLLECTION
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
        filters=None,
        ascii_fallback_threshold=2,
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
        filters=None,
        ascii_fallback_threshold=2,
    )

    assert len(hits) == 2
    assert len(client.calls) == 1
    assert [p.using for p in client.calls[0]["prefetch"]] == [BM25_RAW, BM25_LEMMA]


def test_ws5_slowa_no_diacritic_includes_ascii_from_start() -> None:
    client = FakeQdrantClient(responses=[[_fused_point("a", 0.8, True, False, True)]])
    repo = SearchRepository(client)

    hits = repo.ranking(
        query=_qv(diacritic=False),
        filters=None,
        ascii_fallback_threshold=10,
    )

    assert [h.point_id for h in hits] == ["a"]
    assert hits[0].sources == {BM25_RAW, BM25_ASCII}
    fused = client.calls[0]
    assert [p.using for p in fused["prefetch"]] == [BM25_RAW, BM25_LEMMA, BM25_ASCII]
    assert len(client.calls) == 1


def test_ws5_zero_score_filler_points_are_dropped() -> None:
    # Empty prefetch slots mean "no match", not a hit.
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
        filters=None,
        ascii_fallback_threshold=10,
    )

    assert [h.point_id for h in hits] == ["a"]


def test_filters_are_attached_to_every_prefetch_and_the_query() -> None:
    client = FakeQdrantClient(responses=[[_fused_point("a", 0.8, True, True)]])
    repo = SearchRepository(client)

    repo.ranking(
        query=_qv(diacritic=True),
        filters=_filters(),
        ascii_fallback_threshold=10,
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
        filters=None,
        depth=3,
        ascii_fallback_threshold=0,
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


def test_cr19_repository_has_no_mode_concept() -> None:
    # CR-19: modes are gone; the repository signature has no mode parameter.
    import inspect

    assert "mode" not in inspect.signature(SearchRepository.ranking).parameters
