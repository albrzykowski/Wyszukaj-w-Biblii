from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.repository import SearchFilters, SearchHit
from app.search.service import (
    VERSE_OUT_OF_RANGE_NOTICE,
    SearchService,
    book_list,
    build_filters,
    normalize_mode,
    parse_page,
)
from app.search.shaping import FRAGMENT_COUNT_DEPTH


@dataclass
class _FakeRepo:
    """Fake SearchRepository: `ranking` returns the full ranked hit list."""

    ranking_hits: list[SearchHit] = field(default_factory=list)
    chapter_rows: list[dict[str, Any]] = field(default_factory=list)
    fail: bool = False
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def _record(self, name: str, **kwargs: Any) -> None:
        self.calls.append((name, kwargs))
        if self.fail:
            raise RuntimeError("qdrant down")

    def ranking(self, **kwargs: Any) -> list[SearchHit]:
        self._record("ranking", **kwargs)
        return list(self.ranking_hits)

    def chapter(self, *, book_number: int, chapter: int) -> list[dict[str, Any]]:
        self._record("chapter", book_number=book_number, chapter=chapter)
        return self.chapter_rows


@dataclass
class _FakeEmbedder:
    calls: list[str] = field(default_factory=list)

    def embed_query(self, text: str) -> QueryVectors:
        self.calls.append(text)
        return QueryVectors(
            normalized=text.strip().lower(),
            has_diacritics="ł" in text or "ó" in text,
            dense=[0.1],
            bm25_raw={"indices": [1], "values": [1.0]},
            bm25_lemma={"indices": [2], "values": [1.0]},
            bm25_ascii={"indices": [3], "values": [1.0]},
            ascii_query=text.strip().lower(),
            lemma_query=text.strip().lower(),
        )


@dataclass
class _FakeReranker:
    calls: list[tuple[str, int]] = field(default_factory=list)

    def rerank(self, query: str, hits: list[Any]) -> list[Any]:
        self.calls.append((query, len(hits)))
        return list(reversed(hits))


def _hit(verse: int = 1, chapter: int = 1, book: int = 1, sources: set[str] | None = None):
    return SearchHit(
        point_id=f"p{book}-{chapter}-{verse}",
        score=1.0,
        payload={
            "book_number": book,
            "chapter": chapter,
            "verse": verse,
            "reference": f"Rdz {chapter},{verse}",
            "text": f"werset {verse} światło",
        },
        sources=sources or {"bm25_raw"},
    )


def _service(
    *,
    repo: _FakeRepo | None = None,
    reranker: Any = None,
    config: SearchConfig | None = None,
):
    repo = repo or _FakeRepo()
    embedder = _FakeEmbedder()
    reranker = reranker if reranker is not None else _FakeReranker()
    return (
        SearchService(
            repo=repo, embedder=embedder, reranker=reranker, config=config or SearchConfig()
        ),
        repo,
        embedder,
        reranker,
    )


def test_ws2_reference_view_highlights_verse_and_ignores_filters() -> None:
    svc, repo, embedder, _ = _service()
    repo.chapter_rows = [{"verse": 1, "text": "a"}, {"verse": 3, "text": "c"}]

    result = svc.search(query="Rdz 1,3", mode="oba", testament="Nowy Testament", book=40)

    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] == 3
    assert result["notice"] is None
    assert result["chapter"]["book_abbr"] == "Rdz"
    assert result["chapter"]["verses"] == [{"verse": 1, "text": "a"}, {"verse": 3, "text": "c"}]
    assert [name for name, _ in repo.calls] == ["chapter"]
    assert repo.calls[0][1] == {"book_number": 1, "chapter": 1}
    assert embedder.calls == []


def test_ws2_reference_without_verse_and_out_of_range_verse() -> None:
    svc, repo, _, _ = _service()
    repo.chapter_rows = [{"verse": 1, "text": "a"}]

    without_verse = svc.search(query="Rdz 1")
    assert without_verse["status"] == "ok"
    assert without_verse["type"] == "chapter_view"
    assert without_verse["highlight"] is None
    assert without_verse["notice"] is None

    out_of_range = svc.search(query="Rdz 1,999")
    assert out_of_range["type"] == "chapter_view"
    assert out_of_range["highlight"] is None
    assert out_of_range["notice"] == VERSE_OUT_OF_RANGE_NOTICE


def test_ws2_invalid_chapter_returns_invalid_ref_without_db_or_models() -> None:
    svc, repo, embedder, _ = _service()

    result = svc.search(query="Rdz 200,1")

    assert result["status"] == "invalid_ref"
    assert result["message"]
    assert result["suggestions"]
    assert repo.calls == []
    assert embedder.calls == []


def test_ws2_unknown_book_falls_through_to_text_search() -> None:
    svc, repo, embedder, _ = _service()
    repo.ranking_hits = [_hit()]

    result = svc.search(query="Abc 4,12")

    assert result["status"] == "ok"
    assert result["type"] == "results"
    assert embedder.calls == ["Abc 4,12"]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("sens", "sens"),
        ("słowa", "słowa"),
        ("slowa", "słowa"),
        ("SŁOWA", "słowa"),  # case/diacritics-insensitive (ISSUE-1)
        ("oba", "oba"),
        (None, "oba"),
        ("  sens  ", "sens"),
    ],
)
def test_zs6_default_and_mode_aliases(raw: str | None, expected: str) -> None:
    assert normalize_mode(raw) == expected


def test_issue1_unknown_mode_raises_instead_of_silent_default() -> None:
    with pytest.raises(ValueError, match="unknown search mode"):
        normalize_mode("bogus")
    with pytest.raises(ValueError, match="unknown search mode"):
        normalize_mode("słowo")


def test_ws6_rerank_first_page_sens_and_oba_only_never_slowa() -> None:
    svc, repo, _, reranker = _service()
    repo.ranking_hits = [_hit(1), _hit(2)]

    svc.search(query="światło", mode="słowa", page=1)
    assert reranker.calls == []

    svc.search(query="światło", mode="sens", page=1)
    svc.search(query="światło", mode="oba", page=1)
    assert reranker.calls == [("światło", 2), ("światło", 2)]

    svc.search(query="światło", mode="oba", page=2)
    assert len(reranker.calls) == 2  # no rerank on later pages


def test_ds9_one_ranking_query_is_the_single_source_for_pages_and_counts() -> None:
    # D-S-9: the counter describes the same set as the list; pages are slices
    # of one stable ranking (Qdrant RRF order is not stable across limits).
    svc, repo, _, _ = _service()
    repo.ranking_hits = [_hit(i) for i in range(1, 8)]

    result = svc.search(query="światło", mode="słowa")

    assert result["counts"] == {"verses": 7, "fragments": 1}
    assert [name for name, _ in repo.calls] == ["ranking"]  # exactly one query
    ranking_call = repo.calls[0][1]
    assert ranking_call["depth"] == FRAGMENT_COUNT_DEPTH
    assert ranking_call["mode"] == "słowa"


def test_ws10_filters_passed_to_the_ranking_query() -> None:
    svc, repo, _, _ = _service()
    repo.ranking_hits = [_hit()]

    svc.search(query="światło", mode="słowa", testament="Stary Testament", book="1", page=1)

    filters = repo.calls[0][1]["filters"]
    assert filters.testament == "Stary Testament"
    assert filters.book_number == 1


def test_issue1_unknown_testament_raises_lowercase_is_normalized() -> None:
    # ISSUE-1: the filter used to be silently dropped; now unknown values
    # raise (API -> 400) and case variants work.
    assert build_filters("nowy testament", None) == SearchFilters(
        testament="Nowy Testament", book_number=None
    )
    assert build_filters("NOWY TESTAMENT", None).testament == "Nowy Testament"
    with pytest.raises(ValueError, match="unknown testament"):
        build_filters("(Unknown)", None)
    with pytest.raises(ValueError, match="unknown testament"):
        build_filters("stary", None)  # only full names are accepted
    assert build_filters(None, "abc") is None  # book stays forgiving (out of scope)


def test_ds1_results_payload_and_ws7_continuation_on_page_two() -> None:
    svc, repo, _, _ = _service(config=SearchConfig(results_per_page=2))
    repo.ranking_hits = [_hit(i) for i in range(1, 6)]

    result = svc.search(query="światło", mode="słowa", page=2)

    assert result["status"] == "ok"
    assert result["type"] == "results"
    assert result["counts"] == {"verses": 5, "fragments": 1}
    assert result["paging"] == {"page": 2, "total_pages": 3}
    assert len(result["items"]) == 1
    assert result["items"][0]["continued"] is True
    assert result["items"][0]["label"] == "Rdz 1 · cd. · 2 trafienia"
    # The page is a slice of the ranking: verses 3 and 4, in rank order.
    assert [v["verse"] for v in result["items"][0]["verses"]] == [3, 4]


def test_ws11_no_matches_and_empty_query() -> None:
    svc, repo, embedder, _ = _service()

    assert svc.search(query="światło") == {
        "status": "no_matches",
        "suggestions": ["zmień tryb dopasowania", "usuń filtry", "sprawdź pisownię"],
    }
    assert svc.search(query="   ")["status"] == "no_matches"
    assert embedder.calls == ["światło"]


def test_cr13_wordless_queries_return_no_matches_without_model_calls() -> None:
    svc, repo, embedder, _ = _service()
    repo.ranking_hits = [_hit(1)]

    for query in ("  ,,  ", "---", "???"):
        assert svc.search(query=query)["status"] == "no_matches"
    assert embedder.calls == []
    assert repo.calls == []


def test_cr17_service_marks_capped_ranking(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.search.shaping as shaping_module

    monkeypatch.setattr(shaping_module, "FRAGMENT_COUNT_DEPTH", 3)
    svc, repo, _, _ = _service()
    repo.ranking_hits = [_hit(i) for i in range(1, 4)]

    result = svc.search(query="światło", mode="słowa")
    assert result["counts_capped"] is True
    assert result["counts"]["verses"] == 3

    repo.ranking_hits = repo.ranking_hits[:2]
    assert "counts_capped" not in svc.search(query="światło", mode="słowa")


def test_ws11_page_past_the_end_is_no_matches() -> None:
    svc, repo, _, _ = _service(config=SearchConfig(results_per_page=2))
    repo.ranking_hits = [_hit(1)]

    assert svc.search(query="światło", page=2)["status"] == "no_matches"


def test_ws12_db_failure_returns_error_status() -> None:
    svc, repo, _, _ = _service(repo=_FakeRepo(fail=True))

    result = svc.search(query="światło")

    assert result["status"] == "error"
    assert result["message"]
    assert svc.chapter(book=1, chapter=1)["status"] == "error"


def test_ds7_per_stage_timings_recorded_for_every_search() -> None:
    svc, repo, _, _ = _service()
    repo.ranking_hits = [_hit()]

    svc.search(query="światło", mode="oba")
    assert set(svc.last_timings) == {"normalize", "embed", "query", "rerank", "shape", "total"}
    assert all(v >= 0 for v in svc.last_timings.values())
    assert svc.last_timings["total"] < 2.0  # SEARCH_TIME_BUDGET_S (D-S-10)

    svc.search(query="światło", mode="słowa")
    assert "rerank" in svc.last_timings  # timings refreshed on every call


def test_ds1_chapter_endpoint_valid_and_invalid() -> None:
    svc, repo, _, _ = _service()
    repo.chapter_rows = [{"verse": 1, "text": "Na początku"}]

    ok = svc.chapter(book="1", chapter="1")
    assert ok == {
        "status": "ok",
        "chapter": {
            "book_number": 1,
            "book_name": "Księga Rodzaju",
            "book_abbr": "Rdz",
            "chapter": 1,
            "verses": [{"verse": 1, "text": "Na początku"}],
        },
    }
    assert svc.chapter(book=1, chapter=99)["status"] == "invalid_ref"
    assert svc.chapter(book=99, chapter=1)["status"] == "invalid_ref"


def test_ws2_book_list_served_from_single_source() -> None:
    books = book_list()

    assert len(books) == 66
    assert books[0] == {
        "number": 1,
        "name": "Księga Rodzaju",
        "abbr": "Rdz",
        "testament": "Stary Testament",
    }
    assert books[39]["testament"] == "Nowy Testament"
    assert books[39]["abbr"] == "Mt"
    svc, _, _, _ = _service()
    assert svc.books() == books


def test_issue4_invalid_page_raises_valid_pages_pass() -> None:
    assert parse_page(None) == 1
    assert parse_page("") == 1
    assert parse_page("2") == 2
    assert parse_page(7) == 7
    for bad in ["0", "-5", "abc", "1.5", "  "]:
        with pytest.raises(ValueError, match="invalid page"):
            parse_page(bad)
    # A huge but well-formed page stays valid (yields "no matches" later).
    assert parse_page("999999999999999999999999") > 1


def test_issue7_empty_chapter_gets_dedicated_notice() -> None:
    # ISSUE-7: a place valid per the books table but absent from the index
    # (e.g. the test corpus) is "not in the index", not "verse missing".
    svc, repo, _, _ = _service()
    repo.chapter_rows = []  # the chapter is not in the index

    result = svc.search(query="1 J 3,16")

    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] is None
    assert result["notice"] == "tego miejsca nie ma w indeksie"

    # A chapter that EXISTS in the index keeps the verse-specific notice.
    repo2 = _FakeRepo()
    repo2.chapter_rows = [{"verse": 1, "text": "a"}]
    svc2 = SearchService(
        repo=repo2, embedder=_FakeEmbedder(), reranker=_FakeReranker(), config=SearchConfig()
    )
    out_of_range = svc2.search(query="Rdz 1,999")
    assert out_of_range["notice"] == VERSE_OUT_OF_RANGE_NOTICE
