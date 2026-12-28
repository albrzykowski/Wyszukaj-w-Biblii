"""Service unit tests: pure logic only (flows covered by acceptance tests)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.repository import SearchFilters, SearchHit
from app.search.service import SearchService, build_filters, parse_page


def _hit(verse: int, chapter: int = 1, book: int = 1) -> SearchHit:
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
        sources={"bm25_raw"},
    )


@dataclass
class _FakeRepo:
    ranking_hits: list[SearchHit] = field(default_factory=list)
    fail: bool = False
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def ranking(self, **kwargs: Any) -> list[SearchHit]:
        self._record("ranking", **kwargs)
        return list(self.ranking_hits)

    def chapter(self, **kwargs: Any) -> list[dict[str, Any]]:
        self._record("chapter", **kwargs)
        return []

    def _record(self, name: str, **kwargs: Any) -> None:
        self.calls.append((name, kwargs))
        if self.fail:
            raise RuntimeError("qdrant down")


class _FakeEmbedder:
    calls: list[str] = []

    def embed_query(self, text: str) -> QueryVectors:
        self.calls.append(text)
        return QueryVectors(
            normalized=text.strip().lower(),
            has_diacritics=False,
            bm25_raw={"indices": [1], "values": [1.0]},
            bm25_lemma={"indices": [2], "values": [1.0]},
            bm25_ascii={"indices": [3], "values": [1.0]},
            ascii_query=text.strip().lower(),
            lemma_query=text.strip().lower(),
        )


def _service(repo: _FakeRepo | None = None, config: SearchConfig | None = None):
    repo = repo or _FakeRepo()
    return SearchService(repo=repo, embedder=_FakeEmbedder(), config=config or SearchConfig()), repo


def test_issue1_unknown_testament_raises_lowercase_is_normalized() -> None:
    assert build_filters("nowy testament", None) == SearchFilters(
        testament="Nowy Testament", book_number=None
    )
    with pytest.raises(ValueError, match="unknown testament"):
        build_filters("(Unknown)", None)
    assert build_filters(None, "abc") is None  # book stays forgiving (out of scope)


def test_issue4_invalid_page_raises_valid_pages_pass() -> None:
    assert parse_page(None) == 1
    assert parse_page("") == 1
    assert parse_page("2") == 2
    assert parse_page(7) == 7
    for bad in ["0", "-5", "abc", "1.5", "  "]:
        with pytest.raises(ValueError, match="invalid page"):
            parse_page(bad)


def test_cr19_mode_parameter_removed_from_the_service() -> None:
    svc, _ = _service()
    with pytest.raises(TypeError, match="mode"):
        svc.search(query="światło", mode="oba")


def test_ds9_one_ranking_query_is_the_single_source_for_pages_and_counts() -> None:
    svc, repo = _service()
    repo.ranking_hits = [_hit(i) for i in range(1, 8)]

    result = svc.search(query="światło")

    assert [name for name, _ in repo.calls] == ["ranking"]
    assert result["counts"] == {"verses": 7, "fragments": 1}
    assert repo.calls[0][1]["depth"] == 10_000


def test_ws12_db_failure_returns_error_status() -> None:
    svc, repo = _service(repo=_FakeRepo(fail=True))
    repo.ranking_hits = [_hit(1)]

    result = svc.search(query="światło")

    assert result["status"] == "error"
    assert result["message"]
