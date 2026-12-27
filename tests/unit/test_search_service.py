from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event, current_thread
from typing import Any

import pytest

from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.service import (
    VERSE_OUT_OF_RANGE_NOTICE,
    SearchService,
    book_list,
    build_filters,
    normalize_mode,
)
from app.search.shaping import FRAGMENT_COUNT_DEPTH


@dataclass
class _FakeRepo:
    total: int = 3
    hits: list[Any] | None = None
    ranking_rows: list[dict[str, Any]] | None = None
    chapter_rows: list[dict[str, Any]] | None = None
    fail: bool = False
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    threads: set[str] = field(default_factory=set)
    parallel_gate: bool = False
    _gate_event: Event = field(default_factory=Event)
    _arrived: int = 0

    def _record(self, name: str, **kwargs: Any) -> None:
        self.calls.append((name, kwargs))
        self.threads.add(current_thread().name)
        if self.parallel_gate:
            self._arrived += 1
            if self._arrived == 1:
                self._gate_event.wait(0.5)
            else:
                self._gate_event.set()
        if self.fail:
            raise RuntimeError("qdrant down")

    def count(self, *, filters: Any = None) -> int:
        self._record("count", filters=filters)
        return self.total

    def search(self, **kwargs: Any) -> list[Any]:
        self._record("search", **kwargs)
        return self.hits if self.hits is not None else []

    def ranking(self, **kwargs: Any) -> list[dict[str, Any]]:
        self._record("ranking", **kwargs)
        return self.ranking_rows if self.ranking_rows is not None else []

    def chapter(self, *, book_number: int, chapter: int) -> list[dict[str, Any]]:
        self._record("chapter", book_number=book_number, chapter=chapter)
        return self.chapter_rows if self.chapter_rows is not None else []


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
        )


@dataclass
class _FakeReranker:
    calls: list[tuple[str, int]] = field(default_factory=list)

    def rerank(self, query: str, hits: list[Any]) -> list[Any]:
        self.calls.append((query, len(hits)))
        return list(reversed(hits))


def _hit(verse: int = 1, chapter: int = 1, book: int = 1, sources: set[str] | None = None):
    from app.search.repository import SearchHit

    return SearchHit(
        point_id=f"p{verse}",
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
    repo.hits = [_hit()]
    repo.ranking_rows = [{"book_number": 1, "chapter": 1}]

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
        ("oba", "oba"),
        (None, "oba"),
        ("bogus", "oba"),
    ],
)
def test_zs6_default_and_mode_aliases(raw: str | None, expected: str) -> None:
    assert normalize_mode(raw) == expected


def test_ws6_rerank_first_page_sens_and_oba_only_never_slowa() -> None:
    svc, repo, _, reranker = _service()
    repo.hits = [_hit(1), _hit(2)]
    repo.ranking_rows = [{"book_number": 1, "chapter": 1}] * 2

    svc.search(query="światło", mode="słowa", page=1)
    assert reranker.calls == []

    svc.search(query="światło", mode="sens", page=1)
    svc.search(query="światło", mode="oba", page=1)
    assert reranker.calls == [("światło", 2), ("światło", 2)]

    svc.search(query="światło", mode="oba", page=2)
    assert len(reranker.calls) == 2  # no rerank on later pages


def test_ws10_filter_parity_across_count_search_and_ranking() -> None:
    svc, repo, _, _ = _service(repo=_FakeRepo(parallel_gate=True))
    repo.hits = [_hit()]
    repo.ranking_rows = [{"book_number": 1, "chapter": 1}]

    svc.search(query="światło", mode="słowa", testament="Stary Testament", book="1", page=1)

    by_name = {name: kwargs for name, kwargs in repo.calls}
    assert set(by_name) == {"count", "search", "ranking"}
    assert (
        by_name["count"]["filters"] == by_name["search"]["filters"] == by_name["ranking"]["filters"]
    )
    assert by_name["search"]["filters"].testament == "Stary Testament"
    assert by_name["search"]["filters"].book_number == 1
    assert by_name["ranking"]["depth"] == FRAGMENT_COUNT_DEPTH
    assert len(repo.threads) >= 2  # D-S-7: parallel Qdrant requests


def test_ws10_invalid_filter_values_are_ignored() -> None:
    assert build_filters("(Unknown)", "99") is None
    assert build_filters("Stary Testament", "abc").book_number is None


def test_ds1_results_payload_and_ws7_continuation_on_page_two() -> None:
    svc, repo, _, _ = _service(config=SearchConfig(results_per_page=2))
    repo.total = 5
    repo.hits = [_hit(3), _hit(4)]
    repo.ranking_rows = [{"book_number": 1, "chapter": 1}] * 5

    result = svc.search(query="światło", mode="słowa", page=2)

    assert result["status"] == "ok"
    assert result["type"] == "results"
    assert result["counts"] == {"verses": 5, "fragments": 1}
    assert result["paging"] == {"page": 2, "total_pages": 3}
    assert len(result["items"]) == 1
    assert result["items"][0]["continued"] is True
    assert result["items"][0]["label"] == "Rdz 1 · cd. · 2 trafienia"
    search_call = next(k for n, k in repo.calls if n == "search")
    assert search_call["limit"] == 2
    assert search_call["offset"] == 2


def test_ws11_no_matches_and_empty_query() -> None:
    svc, repo, embedder, _ = _service()
    repo.total = 0

    assert svc.search(query="światło") == {
        "status": "no_matches",
        "suggestions": ["zmień tryb dopasowania", "usuń filtry", "sprawdź pisownię"],
    }
    assert svc.search(query="   ")["status"] == "no_matches"
    assert embedder.calls == ["światło"]


def test_ws12_db_failure_returns_error_status() -> None:
    svc, repo, _, _ = _service(repo=_FakeRepo(total=1, hits=[_hit()], fail=True))

    result = svc.search(query="światło")

    assert result["status"] == "error"
    assert result["message"]
    assert svc.chapter(book=1, chapter=1)["status"] == "error"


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
