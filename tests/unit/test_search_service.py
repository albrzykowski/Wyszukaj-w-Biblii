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
            "text_lemma": f"werset {verse} światło",
            "text_ascii": f"werset {verse} swiatlo",
            "text_lemma_ascii": f"werset {verse} swiatlo",
        },
    )


@dataclass
class _FakeRepo:
    ranking_hits: list[SearchHit] = field(default_factory=list)
    fail: bool = False
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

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


def test_cr21_match_is_required_without_silent_default() -> None:
    svc, _ = _service()
    for bad in (None, "", "words", "abc"):
        with pytest.raises(ValueError, match="match"):
            svc.search(query="światło", match=bad)  # type: ignore[arg-type]


def test_cr21_ignore_case_only_with_literal_modes() -> None:
    svc, _ = _service()
    with pytest.raises(ValueError, match="ignore_case"):
        svc.search(query="światło", match="forms", ignore_case="true")
    with pytest.raises(ValueError, match="ignore_case"):
        svc.search(query="światło", match="exact", ignore_case="moze")


def test_ds9_one_ranking_query_is_the_single_source_for_pages_and_counts() -> None:
    svc, repo = _service()
    repo.ranking_hits = [_hit(i) for i in range(1, 8)]

    result = svc.search(query="światło", match="exact")

    assert [name for name, _ in repo.calls] == ["ranking"]  # exactly one query
    assert result["counts"] == {"verses": 7, "fragments": 1}
    assert repo.calls[0][1]["depth"] == 10_000


def test_ws12_db_failure_returns_error_status() -> None:
    svc, repo = _service(repo=_FakeRepo(fail=True))
    repo.ranking_hits = [_hit(1)]

    result = svc.search(query="światło", match="exact")

    assert result["status"] == "error"
    assert result["message"]


def test_cr21_verification_filters_ranking_to_true_hits() -> None:
    # Recall is a superset; verification drops the verse that only LOOKS
    # like a match in the transformed space.
    svc, repo = _service()
    hit = _hit(1)
    hit.payload["text"] = "światło"  # inflected: exact "światłość" must drop it
    repo.ranking_hits = [hit]

    assert svc.search(query="światłość", match="exact")["status"] == "no_matches"
