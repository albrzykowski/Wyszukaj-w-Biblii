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
    format_hit_count,
    fragment_count,
    group_fragments,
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
    text: str = "Bóg stworzył światłość",
):
    return SearchHit(
        point_id=point_id,
        score=1.0,
        payload={
            "book_number": book_number,
            "chapter": chapter,
            "verse": verse,
            "reference": f"Rdz {chapter},{verse}",
            "text": text,
        },
    )


def _spec(mode: str = "exact"):
    return transform_query(mode, "światłość", "światłość")


def test_cr21_underlines_full_for_literal_modes() -> None:
    assert [
        (u.start, u.length, u.style) for u in underlines_for([(0, 9), (16, 25)], _spec("exact"))
    ] == [
        (0, 9, "full"),
        (16, 9, "full"),
    ]


def test_cr21_underlines_dashed_for_forms_modes() -> None:
    spans = [(0, 3), (9, 17)]
    assert [(u.start, u.length, u.style) for u in underlines_for(spans, _spec("forms"))] == [
        (0, 3, "dashed"),
        (9, 8, "dashed"),
    ]


def test_cr21_shape_verse_carries_underlines_no_badge() -> None:
    verse = shape_verse(
        _hit("p1", text="Bóg jest światłem"), underlines_for([(9, 17)], _spec("exact"))
    )

    assert not hasattr(verse, "badge")  # CR-21: badges are gone
    assert [(u.start, u.length, u.style) for u in verse.underlines] == [(9, 8, "full")]


def test_bug10_group_fragments_merges_interleaved_chapters() -> None:
    # BUG-10: the ranking interleaves chapters for frequent words; the page
    # slice groups BY CHAPTER (not by consecutive runs).
    hits = [
        _hit("p1", book_number=1, chapter=1, verse=3),
        _hit("p2", book_number=2, chapter=1, verse=20),
        _hit("p3", book_number=1, chapter=1, verse=27),
    ]
    verses = [shape_verse(h, underlines_for([], _spec())) for h in hits]

    fragments = group_fragments(verses)

    assert [(f.book_abbr, f.chapter, f.hit_count) for f in fragments] == [
        ("Rdz", 1, 2),  # verses 3 and 27 merged into one fragment
        ("Wj", 1, 1),
    ]
    assert all(not f.continued for f in fragments)
    # rank order inside the fragment (verse 3 first, then 27)
    assert [v.point_id for v in fragments[0].verses] == ["p1", "p3"]


def test_bug10_cd_marks_chapter_with_hits_on_previous_page() -> None:
    hits_p1 = [
        _hit("p1", book_number=1, chapter=1, verse=3),
        _hit("p2", book_number=2, chapter=1, verse=20),
        _hit("p3", book_number=1, chapter=1, verse=27),
    ]
    verses_p1 = [shape_verse(h, underlines_for([], _spec())) for h in hits_p1]
    fragments_p1 = group_fragments(verses_p1)
    assert all(not f.continued for f in fragments_p1)

    # page 2: Rdz 1 continues -> "cd." on the page-2 fragment
    hits_p2 = [_hit("p4", book_number=1, chapter=1, verse=6)]
    verses_p2 = [shape_verse(h, underlines_for([], _spec())) for h in hits_p2]
    fragments_p2 = group_fragments(
        verses_p2,
        continued_chapters=frozenset(
            (h.payload["book_number"], h.payload["chapter"]) for h in hits_p1
        ),
    )
    assert [(f.book_abbr, f.chapter) for f in fragments_p2] == [("Rdz", 1)]
    assert fragments_p2[0].continued is True
    assert fragments_p2[0].label == "Rdz 1 · cd. · 1 trafienie"


def test_ws7_grouping_preserves_rank_order() -> None:
    hits = [
        _hit("p1", chapter=1, verse=3),
        _hit("p2", chapter=1, verse=1),
        _hit("p3", chapter=2, verse=4),
    ]
    fragments = group_fragments(
        [shape_verse(h, underlines_for([], _spec())) for h in hits]
    )

    assert [(f.book_abbr, f.chapter, f.hit_count) for f in fragments] == [
        ("Rdz", 1, 2),
        ("Rdz", 2, 1),
    ]
    # Rank order inside the fragment, not verse-number order.
    assert [v.point_id for v in fragments[0].verses] == ["p1", "p2"]
    assert fragments[0].label == "Rdz 1 · 2 trafienia"
    assert all(not f.continued for f in fragments)


def test_ws7_continuation_marker_on_next_page_fragment() -> None:
    hits = [_hit("p26", chapter=1, verse=10), _hit("p27", chapter=2, verse=1)]
    fragments = group_fragments(
        [shape_verse(h, underlines_for([], _spec())) for h in hits],
        continued_chapters=frozenset({(1, 1)}),
    )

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
    assert format_hit_count(count) == expected


def test_ws7_global_fragment_count_and_depth_cap() -> None:
    ranking = [(1, 1), (1, 1), (1, 2), (40, 1)]
    assert fragment_count(ranking) == 3
    assert FRAGMENT_COUNT_DEPTH == 10_000

    many = [(1, i) for i in range(12)]
    assert fragment_count(many, max_depth=5) == 5


@pytest.mark.parametrize(
    ("total", "per_page", "expected"),
    [(0, 25, 1), (1, 25, 1), (25, 25, 1), (26, 25, 2), (103, 25, 5)],
)
def test_ws13_paging_math(total: int, per_page: int, expected: int) -> None:
    assert total_pages(total, per_page) == expected


def test_ds1_shape_page_has_items_counts_and_paging() -> None:
    hits = [_hit("p1", verse=1, text="Bóg stworzył"), _hit("p2", verse=2, text="i światłość")]
    page = shape_page(
        hits,
        page=2,
        results_per_page=25,
        total_verses=51,
        total_fragments=7,
        underline_spans={"p1": [(0, 3)]},
        spec=_spec("exact"),
        continued_chapters=frozenset({(1, 1)}),
    )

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
    page = shape_page(
        [_hit("p1")],
        page=1,
        results_per_page=25,
        total_verses=FRAGMENT_COUNT_DEPTH,
        total_fragments=300,
        underline_spans={},
        spec=_spec(),
    )
    assert page["counts_capped"] is True
    assert page["counts"] == {"verses": FRAGMENT_COUNT_DEPTH, "fragments": 300}
    assert page["paging"]["total_pages"] == FRAGMENT_COUNT_DEPTH // 25

    uncapped = shape_page(
        [_hit("p1")],
        page=1,
        results_per_page=25,
        total_verses=FRAGMENT_COUNT_DEPTH - 1,
        total_fragments=300,
        underline_spans={},
        spec=_spec(),
    )
    assert "counts_capped" not in uncapped
