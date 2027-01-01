"""Shaping unit tests: fragments, counts, paging, underlines from spans.

CR-21: badges are gone; underline spans come from the backend verification
(verify.py) — shaping only maps spans to styled Underline objects.
"""

from __future__ import annotations

import pytest

from app.search.match_mode import transform_query
from app.search.repository import SearchHit
from app.search.shaping import (
    FRAGMENT_COUNT_DEPTH,
    PageMeta,
    format_hit_count,
    fragment_count,
    group_fragments,
    relevance_percent,
    shape_page,
    shape_verse,
    total_pages,
    underlines_for,
)


def _hit(
    point_id: str,
    *,
    book_number: int = 1,
    chapter: int = 1,
    verse: int = 1,
    text: str = "Ziemia wydała plon",
    score: float = 1.0,
):
    return SearchHit(
        point_id=point_id,
        score=score,
        payload={
            "book_number": book_number,
            "chapter": chapter,
            "verse": verse,
            "reference": f"Rdz {chapter},{verse}",
            "text": text,
        },
    )


def _spec(mode: str = "exact"):
    return transform_query(mode, "ziemia", "ziemia")


def test_cr21_underlines_full_for_literal_modes() -> None:
    # Given / When / Then
    assert [
        (u.start, u.length, u.style) for u in underlines_for([(0, 9), (16, 25)], _spec("exact"))
    ] == [
        (0, 9, "full"),
        (16, 9, "full"),
    ]


def test_cr21_underlines_dashed_for_forms_modes() -> None:
    # Given
    spans = [(0, 3), (9, 17)]
    # When / Then
    assert [(u.start, u.length, u.style) for u in underlines_for(spans, _spec("forms"))] == [
        (0, 3, "dashed"),
        (9, 8, "dashed"),
    ]


def test_cr21_shape_verse_carries_underlines_no_badge() -> None:
    # Given / When
    verse = shape_verse(
        _hit("p1", text="Ziemia jest płaska"), underlines_for([(0, 6)], _spec("exact")), 100
    )

    # Then
    assert not hasattr(verse, "badge")  # CR-21: badges are gone
    assert [(u.start, u.length, u.style) for u in verse.underlines] == [(0, 6, "full")]
    assert verse.relevance == 100


def test_bug10_group_fragments_merges_interleaved_chapters() -> None:
    # BUG-10: the ranking interleaves chapters for frequent words; the page
    # slice groups BY CHAPTER (not by consecutive runs).
    # Given
    hits = [
        _hit("p1", book_number=1, chapter=1, verse=3),
        _hit("p2", book_number=2, chapter=1, verse=20),
        _hit("p3", book_number=1, chapter=1, verse=27),
    ]
    verses = [shape_verse(h, underlines_for([], _spec()), 100) for h in hits]

    # When
    fragments = group_fragments(verses)

    # Then
    assert [(f.book_abbr, f.chapter, f.hit_count) for f in fragments] == [
        ("Rdz", 1, 2),  # verses 3 and 27 merged into one fragment
        ("Wj", 1, 1),
    ]
    assert all(not f.continued for f in fragments)
    # rank order inside the fragment (verse 3 first, then 27)
    assert [v.point_id for v in fragments[0].verses] == ["p1", "p3"]


def test_bug10_cd_marks_chapter_with_hits_on_previous_page() -> None:
    # Given
    hits_p1 = [
        _hit("p1", book_number=1, chapter=1, verse=3),
        _hit("p2", book_number=2, chapter=1, verse=20),
        _hit("p3", book_number=1, chapter=1, verse=27),
    ]
    verses_p1 = [shape_verse(h, underlines_for([], _spec()), 100) for h in hits_p1]
    fragments_p1 = group_fragments(verses_p1)
    assert all(not f.continued for f in fragments_p1)

    # Given
    # page 2: Rdz 1 continues -> "cd." on the page-2 fragment
    hits_p2 = [_hit("p4", book_number=1, chapter=1, verse=6)]
    verses_p2 = [shape_verse(h, underlines_for([], _spec()), 100) for h in hits_p2]

    # When
    fragments_p2 = group_fragments(
        verses_p2,
        continued_chapters=frozenset(
            (h.payload["book_number"], h.payload["chapter"]) for h in hits_p1
        ),
    )

    # Then
    assert [(f.book_abbr, f.chapter) for f in fragments_p2] == [("Rdz", 1)]
    assert fragments_p2[0].continued is True
    assert fragments_p2[0].label == "Rdz 1 · cd. · 1 trafienie"


def test_ws7_grouping_preserves_rank_order() -> None:
    # Given
    hits = [
        _hit("p1", chapter=1, verse=3),
        _hit("p2", chapter=1, verse=1),
        _hit("p3", chapter=2, verse=4),
    ]

    # When
    fragments = group_fragments(
        [shape_verse(h, underlines_for([], _spec()), 100) for h in hits]
    )

    # Then
    assert [(f.book_abbr, f.chapter, f.hit_count) for f in fragments] == [
        ("Rdz", 1, 2),
        ("Rdz", 2, 1),
    ]
    # Rank order inside the fragment, not verse-number order.
    assert [v.point_id for v in fragments[0].verses] == ["p1", "p2"]
    assert fragments[0].label == "Rdz 1 · 2 trafienia"
    assert all(not f.continued for f in fragments)


def test_ws7_continuation_marker_on_next_page_fragment() -> None:
    # Given
    hits = [_hit("p26", chapter=1, verse=10), _hit("p27", chapter=2, verse=1)]

    # When
    fragments = group_fragments(
        [shape_verse(h, underlines_for([], _spec()), 100) for h in hits],
        continued_chapters=frozenset({(1, 1)}),
    )

    # Then
    assert fragments[0].continued is True
    assert fragments[0].label == "Rdz 1 · cd. · 1 trafienie"
    assert fragments[1].continued is False


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, "0 trafień"),
        (1, "1 trafienie"),
        (2, "2 trafienia"),
        (5, "5 trafień"),
        (21, "21 trafienie"),
        (112, "112 trafień"),
    ],
)
def test_ws7_polish_pluralization(count: int, expected: str) -> None:
    # Given / When / Then
    assert format_hit_count(count) == expected


def test_ws7_global_fragment_count_and_depth_cap() -> None:
    # Given
    ranking = [(1, 1), (1, 1), (1, 2), (40, 1)]
    # When / Then
    assert fragment_count(ranking) == 3
    assert FRAGMENT_COUNT_DEPTH == 10_000

    # Given
    many = [(1, i) for i in range(12)]
    # When / Then
    assert fragment_count(many, max_depth=5) == 5


@pytest.mark.parametrize(
    ("total", "per_page", "expected"),
    [(0, 25, 1), (1, 25, 1), (25, 25, 1), (26, 25, 2), (103, 25, 5)],
)
def test_ws13_paging_math(total: int, per_page: int, expected: int) -> None:
    # Given / When / Then
    assert total_pages(total, per_page) == expected


def test_ds1_shape_page_has_items_counts_and_paging() -> None:
    # Given
    hits = [_hit("p1", verse=1, text="Wiatr wiał"), _hit("p2", verse=2, text="i deszcz")]

    # When
    page = shape_page(
        hits,
        meta=PageMeta(2, 25, 51, 7, 1.0),
        underline_spans={"p1": [(0, 3)]},
        spec=_spec("exact"),
        continued_chapters=frozenset({(1, 1)}),
    )

    # Then
    assert set(page) == {"items", "counts", "paging"}
    assert page["counts"] == {"verses": 51, "fragments": 7}
    assert page["paging"] == {"page": 2, "total_pages": 3}
    assert len(page["items"]) == 1
    item = page["items"][0]
    assert item["book_name"] == "Księga Rodzaju"
    assert item["continued"] is True
    assert item["label"] == "Rdz 1 · cd. · 2 trafienia"
    assert "badge" not in item["verses"][0]
    assert item["verses"][0]["underlines"] == [{"start": 0, "length": 3, "style": "full"}]


def test_cr17_counts_capped_flag_only_at_depth_boundary() -> None:
    # Given / When
    page = shape_page(
        [_hit("p1")],
        meta=PageMeta(1, 25, FRAGMENT_COUNT_DEPTH, 300, 1.0),
        underline_spans={},
        spec=_spec(),
    )
    # Then
    assert page["counts_capped"] is True
    assert page["counts"] == {"verses": FRAGMENT_COUNT_DEPTH, "fragments": 300}
    assert page["paging"]["total_pages"] == FRAGMENT_COUNT_DEPTH // 25

    # Given / When
    uncapped = shape_page(
        [_hit("p1")],
        meta=PageMeta(1, 25, FRAGMENT_COUNT_DEPTH - 1, 300, 1.0),
        underline_spans={},
        spec=_spec(),
    )
    # Then
    assert "counts_capped" not in uncapped


def test_cr28_relevance_percent_formula_and_degenerate_guard() -> None:
    # Given / When / Then
    assert relevance_percent(0.06, 0.06) == 100  # best hit
    assert relevance_percent(0.03, 0.06) == 50
    assert relevance_percent(0.033, 0.09) == 37  # round(), not floor
    assert relevance_percent(1.0, 0.0) == 0  # degenerate: no ranking info
    assert relevance_percent(0.0, 0.0) == 0


def test_cr28_shape_page_adds_relevance_to_every_verse() -> None:
    # Given
    hits = [_hit("p1", verse=1, score=1.0), _hit("p2", verse=2, score=0.5)]

    # When
    page = shape_page(
        hits,
        meta=PageMeta(1, 25, 2, 1, 1.0),
        underline_spans={},
        spec=_spec(),
    )

    # Then
    verses = [v for item in page["items"] for v in item["verses"]]
    assert [v["relevance"] for v in verses] == [100, 50]


def test_cr28_same_score_same_percent_on_every_page() -> None:
    # Normalization uses the FULL-ranking max (passed via PageMeta), not the
    # page slice: the same verse keeps its percentage across pages.
    # Given / When
    first_page = shape_page(
        [_hit("p1", verse=1, score=0.5)],
        meta=PageMeta(1, 1, 2, 2, 1.0),
        underline_spans={},
        spec=_spec(),
    )
    last_page = shape_page(
        [_hit("p2", verse=2, score=0.5)],
        meta=PageMeta(2, 1, 2, 2, 1.0),
        underline_spans={},
        spec=_spec(),
    )

    # Then
    assert (
        first_page["items"][0]["verses"][0]["relevance"]
        == last_page["items"][0]["verses"][0]["relevance"]
        == 50
    )
