"""Service unit tests: pure logic only (flows covered by acceptance tests)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.repository import SearchFilters, SearchHit
from app.search.service import SearchService, build_filters, parse_page


def _hit(verse: int, chapter: int = 1, book: int = 1, score: float = 1.0) -> SearchHit:
    return SearchHit(
        point_id=f"p{book}-{chapter}-{verse}",
        score=score,
        payload={
            "book_number": book,
            "chapter": chapter,
            "verse": verse,
            "reference": f"Rdz {chapter},{verse}",
            "text": f"werset {verse} ziemia",
            "text_lemma": f"werset {verse} ziemia",
            "text_ascii": f"werset {verse} ziemia",
            "text_lemma_ascii": f"werset {verse} ziemia",
        },
    )


@dataclass
class _FakeRepo:
    ranking_hits: list[SearchHit] = field(default_factory=list)
    fail: bool = False
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    collections_requested: list[str] = field(default_factory=list)

    def for_collection(self, collection: str) -> _FakeRepo:
        self.collections_requested.append(collection)
        return self

    def ranking(self, **kwargs: Any) -> list[SearchHit]:
        self.calls.append(("ranking", kwargs))
        if self.fail:
            raise RuntimeError("qdrant down")
        return list(self.ranking_hits)

    def chapter(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append(("chapter", kwargs))
        return []


class _FakeEmbedder:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def lemmatize(self, text: str) -> str:
        return text.strip().lower()

    def embed_query(self, text: str) -> QueryVectors:
        self.calls.append(text)
        return QueryVectors(
            normalized=text.strip().lower(),
            bm25_raw={"indices": [1], "values": [1.0]},
            bm25_lemma={"indices": [2], "values": [1.0]},
            lemma_query=text.strip().lower(),
        )


def _service(repo: _FakeRepo | None = None, config: SearchConfig | None = None):
    repo = repo or _FakeRepo()
    return SearchService(
        repo=repo, embedder=_FakeEmbedder(), config=config or SearchConfig()
    ), repo


def test_issue1_unknown_testament_raises_lowercase_is_normalized() -> None:
    # Given / When / Then
    assert build_filters("nowy testament", None) == SearchFilters(
        testament="Nowy Testament", book_number=None
    )
    with pytest.raises(ValueError, match="unknown testament"):
        build_filters("(Unknown)", None)
    assert build_filters(None, "abc") is None  # book stays forgiving (out of scope)


def test_issue4_invalid_page_raises_valid_pages_pass() -> None:
    # Given / When / Then
    assert parse_page(None) == 1
    assert parse_page("") == 1
    assert parse_page("2") == 2
    assert parse_page(7) == 7
    # When / Then
    for bad in ["0", "-5", "abc", "1.5", "  "]:
        with pytest.raises(ValueError, match="invalid page"):
            parse_page(bad)


def test_cr21_match_is_required_without_silent_default() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    for bad in (None, "", "words", "abc"):
        with pytest.raises(ValueError, match="match"):
            svc.search(query="ziemia", match=bad, bible="snp")  # type: ignore[arg-type]


def test_cr21_ignore_case_only_with_literal_modes() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    with pytest.raises(ValueError, match="ignore_case"):
        svc.search(query="ziemia", match="forms", ignore_case="true", bible="snp")
    with pytest.raises(ValueError, match="ignore_case"):
        svc.search(query="ziemia", match="exact", ignore_case="moze", bible="snp")


def test_ds9_one_ranking_query_is_the_single_source_for_pages_and_counts() -> None:
    # Given
    svc, repo = _service()
    repo.ranking_hits = [_hit(i) for i in range(1, 8)]

    # When
    result = svc.search(query="ziemia", match="exact", bible="snp")

    # Then
    assert [name for name, _ in repo.calls] == ["ranking"]  # exactly one query
    assert result["counts"] == {"verses": 7, "fragments": 1}
    assert repo.calls[0][1]["depth"] == 10_000


def test_ws12_db_failure_returns_error_status() -> None:
    # Given
    svc, repo = _service(repo=_FakeRepo(fail=True))
    repo.ranking_hits = [_hit(1)]

    # When
    result = svc.search(query="ziemia", match="exact", bible="snp")

    # Then
    assert result["status"] == "error"
    assert result["message"]


def test_cr21_verification_filters_ranking_to_true_hits() -> None:
    # Recall is a superset; verification drops the verse that only LOOKS
    # like a match in the transformed space.
    # Given
    svc, repo = _service()
    hit = _hit(1)
    hit.payload["text"] = "ziemi"  # inflected: exact "ziemia" must drop it
    repo.ranking_hits = [hit]

    # When / Then
    assert svc.search(query="ziemia", match="exact", bible="snp")["status"] == "no_matches"


def test_cr28_relevance_is_relative_to_the_best_verified_hit() -> None:
    # Given
    svc, repo = _service()
    repo.ranking_hits = [_hit(1, score=0.5), _hit(2, score=1.0)]

    # When
    result = svc.search(query="ziemia", match="exact", bible="snp")

    # Then
    verses = [v for item in result["items"] for v in item["verses"]]
    assert {v["verse"]: v["relevance"] for v in verses} == {1: 50, 2: 100}


def test_cr28_unverified_top_of_ranking_does_not_dim_the_best_hit() -> None:
    # The max comes from the VERIFIED hits: a false positive of the recall
    # (top score, fails verification) must not push real hits below 100 %.
    # Given
    svc, repo = _service()
    false_positive = _hit(1, score=10.0)
    false_positive.payload["text"] = "ziemi"  # exact "ziemia" drops it
    real_hit = _hit(2, score=1.0)
    real_hit.payload["text"] = "ziemia świeci"
    repo.ranking_hits = [false_positive, real_hit]

    # When
    result = svc.search(query="ziemia", match="exact", bible="snp")

    # Then
    verses = [v for item in result["items"] for v in item["verses"]]
    assert [v["relevance"] for v in verses] == [100]


def test_cr26_bible_is_required_without_silent_default() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    with pytest.raises(ValueError, match="missing required parameter: bible"):
        svc.search(query="ziemia", match="exact")
    with pytest.raises(ValueError, match="missing required parameter: bible"):
        svc.chapter(book=1, chapter=1, bible=None)
    # unknown id -> the same contract as `match` (no silent fallback)
    with pytest.raises(ValueError, match="unknown bible"):
        svc.search(query="ziemia", match="exact", bible="nieznana")
    with pytest.raises(ValueError, match="unknown bible"):
        svc.chapter(book=1, chapter=1, bible="nieznana")


def test_cr26_search_and_chapter_use_the_bibles_collection() -> None:
    # Given
    svc, repo = _service()
    repo.ranking_hits = [_hit(1)]

    # When / Then
    svc.search(query="ziemia", match="exact", bible="bg1875")
    assert repo.collections_requested == ["bible_bg1875"]

    svc.chapter(book=1, chapter=1, bible="snp")
    assert repo.collections_requested == ["bible_bg1875", "bible_snp"]


def test_cr26_repositories_are_cached_per_bible() -> None:
    # Given
    svc, repo = _service()
    # When
    svc.search(query="a", match="exact", bible="snp")
    svc.search(query="a", match="exact", bible="snp")
    # Then
    assert repo.collections_requested == ["bible_snp"]  # bound once


def test_cr26_custom_collections_mapping_overrides_the_registry() -> None:
    # Given
    _, repo = _service()
    custom = SearchService(
        repo=repo, embedder=_FakeEmbedder(), config=SearchConfig(),
        collections={"snp": "bible_snp_test"},
    )

    # When
    custom.search(query="a", match="exact", bible="snp")

    # Then
    assert repo.collections_requested == ["bible_snp_test"]


def test_cr26_default_collections_come_from_the_registry() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    assert svc._collections == {
        "snp": "bible_snp",
        "bg1875": "bible_bg1875",
        "wujek1599": "bible_wujek1599",
        "poznanska": "bible_poznanska",
        "tysiaclecia": "bible_tysiaclecia",
        "warszawska": "bible_warszawska",
        "warszawsko-praska": "bible_warszawsko_praska",
        "nbg": "bible_nbg",
        "pubg": "bible_pubg",
    }


def test_cr26_bibles_list_serves_the_registry() -> None:
    # Given
    svc, _ = _service()

    # When
    listed = svc.bibles()

    # Then
    assert listed[0] == {"id": "snp", "name": "Biblia SNP 2018"}
    assert len(listed) == 9  # CR-32: all eight modules from data/


def test_cr30_syntax_error_raises_valueerror_http_400() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    for bad in ("NOT ziemia", "ziemia NOT cień", '"On', "ziemia AND"):
        with pytest.raises(ValueError, match="query syntax error"):
            svc.search(query=bad, match="exact", bible="snp")


def test_cr30_wordless_query_with_operators_needs_no_models_or_db() -> None:
    # Given
    svc, repo = _service()

    # When
    result = svc.search(query="??? AND !!!", match="exact", bible="snp")

    # Then
    assert result["status"] == "no_matches"
    assert repo.calls == []  # no DB call
    assert svc._embedder.calls == []  # no model call


def test_cr30_boolean_search_end_to_end_over_the_service() -> None:
    # Given
    svc, repo = _service()
    repo.ranking_hits = [_hit(1), _hit(2), _hit(3)]
    # fixture verses read "werset {n} ziemia"

    # When / Then
    both = svc.search(query="ziemia AND werset", match="exact", bible="snp")
    assert both["status"] == "ok"
    assert both["counts"] == {"verses": 3, "fragments": 1}

    # When / Then
    excluded = svc.search(query="ziemia AND NOT werset", match="exact", bible="snp")
    assert excluded["status"] == "no_matches"

    # When / Then
    either = svc.search(query="ziemia OR nieobecne", match="exact", bible="snp")
    assert either["counts"] == {"verses": 3, "fragments": 1}
