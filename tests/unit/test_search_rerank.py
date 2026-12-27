from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from app.search.repository import SearchHit
from app.search.rerank import (
    RERANK_MODEL,
    CrossEncoderReranker,
    NullReranker,
    make_reranker,
)


@dataclass
class _FakeEncoder:
    scores: list[float]
    calls: list[tuple[str, list[str]]] | None = None

    def rerank(self, query: str, documents: list[str]) -> list[float]:
        if self.calls is not None:
            self.calls.append((query, list(documents)))
        return self.scores[: len(documents)]


def _hits(count: int) -> list[SearchHit]:
    return [
        SearchHit(
            point_id=f"p{i}",
            score=1.0 - i / 100,
            payload={"text": f"werset {i}", "reference": f"Rdz 1,{i + 1}"},
            sources={"dense"},
        )
        for i in range(count)
    ]


def test_ws6_null_reranker_keeps_order_and_data() -> None:
    hits = _hits(3)
    result = NullReranker().rerank("światłość", hits)

    assert [(h.point_id, h.score, h.sources) for h in result] == [
        (h.point_id, h.score, h.sources) for h in hits
    ]
    assert result is not hits


def test_ws6_reranks_only_first_page_in_one_batch_and_keeps_tail() -> None:
    calls: list[tuple[str, list[str]]] = []
    encoder = _FakeEncoder(scores=[0.1, 0.9, 0.5], calls=calls)
    hits = _hits(5)
    reranker = CrossEncoderReranker(encoder, top_k=3)

    result = reranker.rerank("światłość", hits)

    assert [h.point_id for h in result] == ["p1", "p2", "p0", "p3", "p4"]
    assert [h.point_id for h in result[3:]] == ["p3", "p4"]
    assert calls == [("światłość", ["werset 0", "werset 1", "werset 2"])]
    assert all(h.sources == {"dense"} for h in result)


def test_ws6_equal_scores_keep_original_order() -> None:
    reranker = CrossEncoderReranker(_FakeEncoder(scores=[0.5, 0.5, 0.5]), top_k=3)

    result = reranker.rerank("q", _hits(3))

    assert [h.point_id for h in result] == ["p0", "p1", "p2"]


def test_ws6_config_disabled_selects_null_reranker() -> None:
    assert isinstance(make_reranker(False, top_k=25), NullReranker)
    enabled = make_reranker(True, top_k=25, encoder=_FakeEncoder([]))
    assert isinstance(enabled, CrossEncoderReranker)
    assert enabled._top_k == 25


def test_ws6_model_loaded_lazily_once_per_instance() -> None:
    loads: list[str] = []

    def loader(name: str) -> Any:
        loads.append(name)
        return _FakeEncoder(scores=[0.1, 0.9])

    reranker = CrossEncoderReranker(top_k=2, loader=loader)
    assert loads == []

    reranker.rerank("q", _hits(2))
    reranker.rerank("q", _hits(2))
    assert loads == [RERANK_MODEL]


def test_ws6_empty_hits_and_invalid_top_k() -> None:
    reranker = CrossEncoderReranker(_FakeEncoder(scores=[]), top_k=25)
    assert reranker.rerank("q", []) == []

    with pytest.raises(ValueError, match="top_k"):
        CrossEncoderReranker(_FakeEncoder([]), top_k=0)
