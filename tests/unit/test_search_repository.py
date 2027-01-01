"""Repository unit tests: query construction with fake Qdrant models."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from app.load.store import BM25_LEMMA, BM25_RAW, COLLECTION
from app.search import repository
from app.search.embedding import QueryVectors
from app.search.match_mode import MatchSpec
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
            MatchText=lambda **kw: SimpleNamespace(**kw),
            TextQuery=lambda **kw: SimpleNamespace(**kw),
            Prefetch=lambda **kw: SimpleNamespace(**kw),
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


@dataclass
class _Response:
    points: list[_Point]


class FakeQdrantClient:
    def __init__(self, points: list[_Point] | None = None):
        self.points = points or []
        self.calls: list[dict[str, Any]] = []
        self.scroll_calls: list[dict[str, Any]] = []

    def query_points(self, **kwargs):
        self.calls.append(kwargs)
        return _Response(points=self.points)

    def scroll(self, **kwargs):
        self.scroll_calls.append(kwargs)
        return ([_Point(id=1, payload={"verse": 2}), _Point(id=2, payload={"verse": 1})], None)


def _qv() -> QueryVectors:
    return QueryVectors(
        normalized="ziemia",
        bm25_raw={"indices": [1], "values": [1.0]},
        bm25_lemma={"indices": [2], "values": [1.0]},
        lemma_query="ziemia",
    )


def _spec(mode: str = "exact") -> MatchSpec:
    return MatchSpec(
        mode=mode,
        field="text" if mode == "exact" else "text_lemma",
        needle="ziemia" if mode == "exact" else "",
        tokens=["ziemia"],
    )


def _filters() -> SearchFilters:
    return SearchFilters(testament="Stary Testament", book_number=1)


def test_cr21_ranking_fuses_two_sparse_vectors_with_match_filter() -> None:
    # Given
    client = FakeQdrantClient(points=[_Point(id="p1", score=0.7, payload={"reference": "Rdz 1,1"})])
    repo = SearchRepository(client)

    # When
    hits = repo.ranking(query=_qv(), spec=_spec(), filters=_filters())

    # Then
    assert [h.point_id for h in hits] == ["p1"]
    call = client.calls[0]
    assert call["collection_name"] == COLLECTION
    # CR-21: exactly two sparse prefetches (bm25_ascii and the ASCII
    # fallback are gone with the soft mode).
    assert [p.using for p in call["prefetch"]] == [BM25_RAW, BM25_LEMMA]
    assert call["query"] == models.FusionQuery(fusion=models.Fusion.RRF)
    # with_prefetch_scores is gone with the badges (CR-21 removals).
    assert "with_prefetch_scores" not in call


def test_cr21_match_text_filter_is_anded_per_word_and_attached_everywhere() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec(), filters=_filters())

    # Then
    qfilter = client.calls[0]["query_filter"]
    # one MatchText per recall word, ANDed with the user filters
    match_conditions = [(c.key, c.match.text) for c in qfilter.must if hasattr(c.match, "text")]
    assert match_conditions == [("text", "ziemia")]
    assert len(qfilter.must) == 3  # + testament, book_number (MatchValue)
    # attached to every prefetch and to the query itself
    assert all(p.filter == qfilter for p in client.calls[0]["prefetch"])


def test_cr21_recall_words_lowered() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)
    spec = MatchSpec(
        mode="exact", field="text", needle="Żywa ziemia",
        tokens=["Żywa", "Ziemia"],
    )

    # When
    repo.ranking(query=_qv(), spec=spec)

    # Then
    qfilter = client.calls[0]["query_filter"]
    assert [(c.key, c.match.text) for c in qfilter.must] == [
        ("text", "żywa"),
        ("text", "ziemia"),
    ]


def test_cr26_for_collection_binds_same_client_to_another_collection() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    other = repo.for_collection("bible_bg1875")
    other.ranking(query=_qv(), spec=_spec())

    # Then
    assert client.calls[0]["collection_name"] == "bible_bg1875"
    # the original repository keeps its own collection
    repo.ranking(query=_qv(), spec=_spec())
    assert client.calls[1]["collection_name"] == COLLECTION


def test_ranking_depth_caps_the_fetched_list() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec(), depth=3)

    # Then
    assert client.calls[0]["limit"] == 3
    assert client.calls[0]["prefetch"][0].limit == 3


def test_cr23_exact_with_diacritics_option_ranks_via_text_query() -> None:
    # Option B: with ignore_diacritics the folded query vector has zero
    # overlap with bm25_* spaces; ranking rides on the payload text index.
    # Given
    client = FakeQdrantClient(points=[_Point(id="p1", score=1.2, payload={"reference": "Rdz 1,3"})])
    repo = SearchRepository(client)
    spec = MatchSpec(
        mode="exact",
        field="text_ascii",
        needle="swiatlo",
        tokens=["swiatlo"],
    )

    # When
    hits = repo.ranking(query=_qv(), spec=spec)

    # Then
    call = client.calls[0]
    assert call["query"] == models.TextQuery(text="swiatlo")
    assert call["using"] == "text_ascii"
    assert "prefetch" not in call
    assert [h.point_id for h in hits] == ["p1"]

    # exact without the option: sparse RRF (prefetch), no TextQuery
    client2 = FakeQdrantClient()
    SearchRepository(client2).ranking(query=_qv(), spec=_spec())
    assert "prefetch" in client2.calls[0]
    assert client2.calls[0]["query"] == models.FusionQuery(fusion=models.Fusion.RRF)


def test_bug11_empty_sparse_vectors_fall_back_to_text_query() -> None:
    # BUG-11: an ultra-common short word ("on") can produce empty sparse query
    # vectors (all weights zero) — vector search then returns nothing and
    # voids the working recall filter. Fall back to TextQuery on the mode's
    # payload text index (ranking stays consistent with Option B).
    # Given
    client = FakeQdrantClient(
        points=[_Point(id="p1", score=0.3, payload={"reference": "Rdz 1,16"})]
    )
    repo = SearchRepository(client)
    empty = QueryVectors(
        normalized="on",
        bm25_raw={"indices": [], "values": []},
        bm25_lemma={"indices": [], "values": []},
        lemma_query="on",
    )
    spec = MatchSpec(mode="exact", field="text", needle="On", tokens=["On"])

    # When
    hits = repo.ranking(query=empty, spec=spec)

    # Then
    call = client.calls[0]
    assert call["query"] == models.TextQuery(text="On")
    assert call["using"] == "text"
    assert "prefetch" not in call
    # recall filter is still attached (AND of query words on the field)
    qfilter = call["query_filter"]
    match_conditions = [(c.key, c.match.text) for c in qfilter.must if hasattr(c.match, "text")]
    assert match_conditions == [("text", "on")]
    assert [h.point_id for h in hits] == ["p1"]


def test_bug11_one_empty_sparse_vector_uses_single_prefetch_rrf() -> None:
    # Only one sparse vector is non-empty: fuse the single non-empty prefetch
    # (RRF with one source = that source's order) — no TextQuery fallback.
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)
    qv = QueryVectors(
        normalized="on",
        bm25_raw={"indices": [7], "values": [0.4]},
        bm25_lemma={"indices": [], "values": []},
        lemma_query="on",
    )

    # When
    repo.ranking(query=qv, spec=_spec(mode="exact"))

    # Then
    call = client.calls[0]
    assert [p.using for p in call["prefetch"]] == [BM25_RAW]
    assert call["query"] == models.FusionQuery(fusion=models.Fusion.RRF)


def test_read_only_repository_has_no_write_methods() -> None:
    # Z-S-1: search code must not expose write operations.
    # Given
    repo = SearchRepository(FakeQdrantClient())
    # When / Then
    for name in ("upsert", "delete", "create_collection", "delete_collection", "set_payload"):
        assert not hasattr(repo, name)


def test_chapter_fetch_uses_scroll_and_sorts_by_verse() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    rows = repo.chapter(book_number=1, chapter=1)

    # Then
    assert [r["verse"] for r in rows] == [1, 2]
    call = client.scroll_calls[0]
    assert call["collection_name"] == COLLECTION
    assert call["with_payload"] is True
    assert call["with_vectors"] is False


# ---- CR-30: boolean trees -> Qdrant filters --------------------------------


def _spec_tree(query: str) -> MatchSpec:
    from app.search.match_mode import transform_query_tree
    from app.search.query_lang import parse_query

    return transform_query_tree("exact", parse_query(query))


def _word_conditions(filt: Any, key: str) -> list[tuple[str, str]]:
    return [(c.key, c.match.text) for c in filt[key] if hasattr(c.match, "text")]


def test_cr30_and_maps_to_must_and_not_to_must_not() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec_tree("a AND NOT b"))

    # Then
    top = client.calls[0]["query_filter"]
    assert len(top.must) == 2  # And: both branches required
    positive, negated = top.must
    assert [(c.key, c.match.text) for c in positive.must] == [("text", "a")]
    assert [(c.key, c.match.text) for c in negated.must_not] == [("text", "b")]


def test_cr30_or_maps_to_should() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec_tree("a OR NOT b"))

    # Then
    top = client.calls[0]["query_filter"]
    assert len(top.should) == 2  # inclusive OR: either branch
    positive, negated = top.should
    assert [(c.key, c.match.text) for c in positive.must] == [("text", "a")]
    assert [(c.key, c.match.text) for c in negated.must_not] == [("text", "b")]


def test_cr30_precedence_nests_and_inside_or() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec_tree("a AND b OR c"))

    # Then
    top = client.calls[0]["query_filter"]
    assert len(top.should) == 2
    left, right = top.should
    assert len(left.must) == 2  # (a AND b)
    assert [(c.key, c.match.text) for c in right.must] == [("text", "c")]


def test_cr30_user_filters_combine_with_the_tree() -> None:
    # Given
    client = FakeQdrantClient()
    repo = SearchRepository(client)

    # When
    repo.ranking(query=_qv(), spec=_spec_tree("a AND b"), filters=_filters())

    # Then
    top = client.calls[0]["query_filter"]
    assert len(top.must) == 2  # [user filter, tree filter]
    assert any(
        getattr(c.match, "value", None) == "Stary Testament" for c in top.must[0].must
    )
