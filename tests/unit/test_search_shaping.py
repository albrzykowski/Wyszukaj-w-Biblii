from __future__ import annotations

import re

import pytest

from app.load.store import BM25_ASCII, BM25_LEMMA, BM25_RAW, DENSE_NAME
from app.search.repository import SearchHit
from app.search.shaping import (
    FRAGMENT_COUNT_DEPTH,
    badge_for,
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
    sources: set[str] | None = None,
) -> SearchHit:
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
        sources=sources or {BM25_RAW},
    )


@pytest.mark.parametrize(
    ("sources", "expected"),
    [
        ({DENSE_NAME}, "sens"),
        ({BM25_RAW}, "słowa"),
        ({BM25_LEMMA, BM25_ASCII}, "słowa"),
        ({DENSE_NAME, BM25_RAW}, "oba"),
        ({DENSE_NAME, BM25_ASCII}, "oba"),
    ],
)
def test_ws8_badge_from_sources(sources: set[str], expected: str) -> None:
    assert badge_for(sources) == expected


def test_ws8_badge_rejects_empty_sources() -> None:
    with pytest.raises(ValueError, match="no search source"):
        badge_for(set())


def test_ws8_underlines_exact_and_folded_styles() -> None:
    text = "Niech będzie światłość i swiatlosc w niebie"
    result = underlines_for(text, "Światłość swiatlosc")

    assert [(u.start, u.length, u.style) for u in result] == [
        (13, 9, "full"),
        (25, 9, "full"),
    ]


def test_ws8_underlines_dotted_when_matched_only_after_ascii_fold() -> None:
    text = "Na początku Bóg stworzył niebo i ziemię"
    result = underlines_for(text, "Bog stworzyl")

    assert [(u.start, u.length, u.style) for u in result] == [
        (12, 3, "dotted"),
        (16, 8, "dotted"),
    ]
    assert text[12:15] == "Bóg"
    assert text[16:24] == "stworzył"


def test_ws8_underlines_mixed_exact_and_dotted() -> None:
    text = "łaska i laska pokoj i pokój"
    result = underlines_for(text, "łaska pokój")

    assert [(text[u.start : u.start + u.length], u.style) for u in result] == [
        ("łaska", "full"),
        ("laska", "dotted"),
        ("pokoj", "dotted"),
        ("pokój", "full"),
    ]


def test_ws8_underlines_empty_query_or_no_match() -> None:
    assert underlines_for("światłość", "   ") == []
    assert underlines_for("światłość", "kamień") == []


def test_cr12_underlines_dashed_for_lemma_only_matches() -> None:
    text = "po tym, czego dokonał; po czym zagrzebał"
    lemma = "po tym , co dokonać ; po co zagrzebać"
    result = underlines_for(text, "co", lemma_query="co", text_lemma=lemma)

    assert [(text[u.start : u.start + u.length], u.style) for u in result] == [
        ("czego", "dashed"),
        ("czym", "dashed"),
    ]
    assert len(re.findall(r"\w+", text)) == len(re.findall(r"\w+", lemma))


def test_cr12_underlines_precedence_full_dotted_dashed() -> None:
    text = "co czego czym Bog"
    lemma = "co co co Bog"
    result = underlines_for(text, "co Bóg", lemma_query="co bóg", text_lemma=lemma)

    assert [(text[u.start : u.start + u.length], u.style) for u in result] == [
        ("co", "full"),
        ("czego", "dashed"),
        ("czym", "dashed"),
        ("Bog", "dotted"),
    ]


def test_cr12_underlines_no_dashed_without_lemma_query_or_on_misaligned_tokens() -> None:
    text = "czego dokonał"
    assert underlines_for(text, "co", text_lemma="co dokonać") == []
    assert underlines_for(text, "co", lemma_query="co", text_lemma="co") == []


def test_cr12_shape_verse_reads_text_lemma_from_payload() -> None:
    hit = _hit("p1", text="czego", sources={BM25_LEMMA})
    hit.payload["text_lemma"] = "co"
    verse = shape_verse(hit, "co", lemma_query="co")

    assert [(u.start, u.length, u.style) for u in verse.underlines] == [(0, 5, "dashed")]


def test_ws8_shape_verse_uses_badge_and_underlines() -> None:
    hit = _hit("p1", text="Bóg jest światłem", sources={DENSE_NAME, BM25_ASCII})
    verse = shape_verse(hit, "bog swiatlem")

    assert verse.badge == "oba"
    assert [(u.start, u.length, u.style) for u in verse.underlines] == [
        (0, 3, "dotted"),
        (9, 8, "dotted"),
    ]


def test_ws7_grouping_consecutive_chapters_in_rank_order() -> None:
    hits = [
        _hit("p1", chapter=1, verse=3),
        _hit("p2", chapter=1, verse=1),
        _hit("p3", chapter=2, verse=4),
        _hit("p4", chapter=1, verse=2),
    ]
    fragments = group_fragments([shape_verse(h, "światłość") for h in hits])

    assert [(f.book_abbr, f.chapter, f.hit_count) for f in fragments] == [
        ("Rdz", 1, 2),
        ("Rdz", 2, 1),
        ("Rdz", 1, 1),
    ]
    # Rank order inside fragment, not verse-number order.
    assert [v.point_id for v in fragments[0].verses] == ["p1", "p2"]
    assert fragments[0].label == "Rdz 1 · 2 trafienia"
    assert all(not f.continued for f in fragments)


def test_ws7_continuation_marker_on_next_page_fragment() -> None:
    hits = [_hit("p26", chapter=1, verse=10), _hit("p27", chapter=2, verse=1)]
    fragments = group_fragments([shape_verse(h, "światłość") for h in hits], continued_from=(1, 1))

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
    hits = [
        _hit("p1", verse=1, text="Bóg stworzył", sources={DENSE_NAME}),
        _hit("p2", verse=2, text="i światłość", sources={BM25_RAW}),
    ]
    page = shape_page(
        hits,
        query="bog",
        page=2,
        results_per_page=25,
        total_verses=51,
        total_fragments=7,
        continued_from=(1, 1),
    )

    assert set(page) == {"items", "counts", "paging"}
    assert page["counts"] == {"verses": 51, "fragments": 7}
    assert page["paging"] == {"page": 2, "total_pages": 3}
    assert len(page["items"]) == 1
    item = page["items"][0]
    assert item["book_name"] == "Księga Rodzaju"
    assert item["continued"] is True
    assert item["label"] == "Rdz 1 · cd. · 2 trafienia"
    assert [v["badge"] for v in item["verses"]] == ["sens", "słowa"]
    assert item["verses"][0]["underlines"] == [{"start": 0, "length": 3, "style": "dotted"}]


def test_cr17_counts_capped_flag_only_at_depth_boundary() -> None:
    page = shape_page(
        [_hit("p1")],
        query="bog",
        page=1,
        results_per_page=25,
        total_verses=FRAGMENT_COUNT_DEPTH,
        total_fragments=300,
    )
    assert page["counts_capped"] is True
    assert page["counts"] == {"verses": FRAGMENT_COUNT_DEPTH, "fragments": 300}
    assert page["paging"]["total_pages"] == FRAGMENT_COUNT_DEPTH // 25

    uncapped = shape_page(
        [_hit("p1")],
        query="bog",
        page=1,
        results_per_page=25,
        total_verses=FRAGMENT_COUNT_DEPTH - 1,
        total_fragments=300,
    )
    assert "counts_capped" not in uncapped
