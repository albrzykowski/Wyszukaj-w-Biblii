"""CR-32 unit tests: verse merge (pure) + comparison service logic."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from app.search.compare import merge_chapters
from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.service import SearchService


def test_cr32_merge_keeps_union_sorted_by_verse() -> None:
    # Given
    rows1 = [{"verse": 2, "text": "a2"}, {"verse": 1, "text": "a1"}]
    rows2 = [{"verse": 1, "text": "b1"}, {"verse": 3, "text": "b3"}]

    # When
    merged = merge_chapters(rows1, rows2)

    # Then
    assert [row["verse"] for row in merged] == [1, 2, 3]
    assert merged[0] == {"verse": 1, "text1": "a1", "text2": "b1", "in1": True, "in2": True}
    assert merged[1] == {"verse": 2, "text1": "a2", "text2": None, "in1": True, "in2": False}
    assert merged[2] == {"verse": 3, "text1": None, "text2": "b3", "in1": False, "in2": True}


def test_cr32_merge_empty_sides_and_empty_both() -> None:
    # When / Then
    assert merge_chapters([], [{"verse": 5, "text": "b"}]) == [
        {"verse": 5, "text1": None, "text2": "b", "in1": False, "in2": True}
    ]
    assert merge_chapters([], []) == []


@dataclass
class _FakeRepo:
    chapter_results: list = field(default_factory=list)  # popped per call
    chapter_fails: bool = False
    calls: list = field(default_factory=list)

    def for_collection(self, collection: str) -> _FakeRepo:
        self.calls.append(("for_collection", collection))
        return self

    def ranking(self, **kwargs: Any) -> list:
        return []

    def chapter(self, **kwargs: Any) -> list:
        self.calls.append(("chapter", kwargs))
        if self.chapter_fails:
            raise RuntimeError("qdrant down")
        return self.chapter_results.pop(0) if self.chapter_results else []


class _FakeEmbedder:
    def lemmatize(self, text: str) -> str:
        return text

    def embed_query(self, text: str) -> QueryVectors:
        empty = {"indices": [], "values": []}
        return QueryVectors(text, empty, dict(empty), text)


def _service() -> tuple[SearchService, _FakeRepo]:
    repo = _FakeRepo()
    return (
        SearchService(repo=repo, embedder=_FakeEmbedder(), config=SearchConfig()),
        repo,
    )


def test_cr32_compare_reads_both_collections_and_merges() -> None:
    # Given
    svc, repo = _service()
    repo.chapter_results = [
        [{"verse": 1, "text": "a1"}],
        [{"verse": 1, "text": "b1"}],
    ]

    # When
    result = svc.compare(bible1="snp", bible2="bg1875", book=1, chapter=2)

    # Then
    assert result["status"] == "ok"
    assert result["compare"]["book_abbr"] == "Rdz"
    assert result["compare"]["chapter"] == 2
    assert result["compare"]["bible1"] == "snp"
    # one chapter read per bible, each against its own collection
    assert repo.calls == [
        ("for_collection", "bible_snp"),
        ("for_collection", "bible_bg1875"),
        ("chapter", {"book_number": 1, "chapter": 2}),
        ("chapter", {"book_number": 1, "chapter": 2}),
    ]


def test_cr32_compare_validates_bibles_book_and_chapter() -> None:
    # Given
    svc, _ = _service()
    # When / Then
    with pytest.raises(ValueError, match="bible"):
        svc.compare(bible1=None, bible2="snp", book=1, chapter=1)
    with pytest.raises(ValueError, match="unknown bible"):
        svc.compare(bible1="snp", bible2="nieznana", book=1, chapter=1)
    with pytest.raises(ValueError, match="invalid book or chapter"):
        svc.compare(bible1="snp", bible2="bg1875", book="x", chapter=1)
    with pytest.raises(ValueError, match="invalid chapter"):
        svc.compare(bible1="snp", bible2="bg1875", book=1, chapter=99)


def test_cr32_compare_db_failure_returns_error_status() -> None:
    # Given
    svc, repo = _service()
    repo.chapter_fails = True

    # When
    result = svc.compare(bible1="snp", bible2="bg1875", book=1, chapter=1)

    # Then
    assert result["status"] == "error"
    assert result["message"]
