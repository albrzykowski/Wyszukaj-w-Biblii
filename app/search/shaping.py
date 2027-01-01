"""Result shaping: underlines, fragments, counts, paging (W-S-7/13).

Pure and deterministic. The backend returns ready list items; the frontend
only renders them (W-S-7). CR-21: badges are gone; underline spans come
from the backend verification (verify.py).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from math import ceil
from typing import Any

from app.load.books import get_book
from app.search.match_mode import MatchSpec
from app.search.repository import SearchHit

FRAGMENT_COUNT_DEPTH = 10_000


@dataclass(frozen=True, slots=True)
class Underline:
    start: int
    length: int
    style: str  # "full" (literal modes) | "dashed" (lemma modes, CR-12)


@dataclass(frozen=True, slots=True)
class ShapedVerse:
    point_id: Any
    book_number: int
    chapter: int
    reference: str
    verse: int
    text: str
    underlines: list[Underline]
    relevance: int  # CR-28: relative relevance in percent (best hit = 100)


@dataclass(frozen=True, slots=True)
class Fragment:
    book_number: int
    book_name: str
    book_abbr: str
    chapter: int
    continued: bool
    verses: list[ShapedVerse]

    @property
    def hit_count(self) -> int:
        return len(self.verses)

    @property
    def label(self) -> str:
        parts = [f"{self.book_abbr} {self.chapter}"]
        if self.continued:
            parts.append("cd.")
        parts.append(format_hit_count(self.hit_count))
        return " · ".join(parts)


def format_hit_count(count: int) -> str:
    if count % 10 == 1 and count % 100 != 11:
        return f"{count} trafienie"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return f"{count} trafienia"
    return f"{count} trafień"


def underlines_for(
    spans: list[tuple[int, int]], spec: MatchSpec
) -> list[Underline]:
    """Underline objects from verified char spans (CR-21).

    exact/exact_ascii -> "full", forms/forms_ascii -> "dashed" (machinery
    CR-12: paired lemma/surface tokens; see verify.py).
    """
    style = "full" if spec.mode in ("exact", "exact_ascii") else "dashed"
    return [Underline(start=s, length=e - s, style=style) for s, e in spans]


def relevance_percent(score: float, max_score: float) -> int:
    """CR-28: relative relevance in percent; the best hit of the query = 100.

    Normalization uses the maximum over the FULL verified ranking (ADR-14),
    so a verse keeps the same percentage on every page; at the CR-17 depth
    cap the maximum of the fetched depth is the denominator. A degenerate
    all-zero maximum maps to 0 (no ranking information).
    """
    if max_score <= 0:
        return 0
    return round(100 * score / max_score)


def shape_verse(hit: SearchHit, underlines: list[Underline], relevance: int) -> ShapedVerse:
    payload = hit.payload
    return ShapedVerse(
        point_id=hit.point_id,
        book_number=int(payload.get("book_number", 0)),
        chapter=int(payload.get("chapter", 0)),
        reference=str(payload.get("reference", "")),
        verse=int(payload.get("verse", 0)),
        text=str(payload.get("text", "")),
        underlines=underlines,
        relevance=relevance,
    )


def group_fragments(
    verses: list[ShapedVerse],
    *,
    continued_chapters: frozenset[tuple[int, int]] | set[tuple[int, int]] = frozenset(),
) -> list[Fragment]:
    """Group verses BY CHAPTER (within the page slice) per W-S-7.

    BUG-10: the ranking interleaves chapters for frequent words (e.g. "ziemi"
    appears in nearly every verse with similar BM25 profile), so
    consecutive-run grouping split one chapter into multiple fragments and
    the fragment counter stopped matching the rendered list. Now all
    same-chapter verses of the page form ONE fragment; fragment order =
    first occurrence in the ranking; verse order = ranking order.
    "cd." marks a fragment whose chapter had hits on the immediately
    preceding page.
    """
    fragments: list[Fragment] = []
    by_chapter: dict[tuple[int, int], Fragment] = {}
    for verse in verses:
        key = (verse.book_number, verse.chapter)
        if key not in by_chapter:
            book_number, book_name, book_abbr = get_book(verse.book_number)
            by_chapter[key] = Fragment(
                book_number=book_number,
                book_name=book_name,
                book_abbr=book_abbr,
                chapter=verse.chapter,
                continued=key in continued_chapters,
                verses=[],
            )
            fragments.append(by_chapter[key])
        by_chapter[key].verses.append(verse)
    return fragments


def fragment_count(
    chapters: Iterable[tuple[int, int]], *, max_depth: int = FRAGMENT_COUNT_DEPTH
) -> int:
    """Distinct chapters in the global ranking up to max_depth (W-S-7)."""
    seen: set[tuple[int, int]] = set()
    for index, chapter in enumerate(chapters):
        if index >= max_depth:
            break
        seen.add(chapter)
    return len(seen)


def total_pages(total_verses: int, results_per_page: int) -> int:
    return max(1, ceil(total_verses / results_per_page))


@dataclass(frozen=True, slots=True)
class PageMeta:
    page: int
    results_per_page: int
    total_verses: int
    total_fragments: int
    max_score: float  # CR-28: best score of the full verified ranking


def shape_page(
    hits: list[SearchHit],
    *,
    meta: PageMeta,
    underline_spans: dict[Any, list[tuple[int, int]]],
    spec: MatchSpec,
    continued_chapters: frozenset[tuple[int, int]] | set[tuple[int, int]] = frozenset(),
) -> dict[str, Any]:
    """Build the D-S-1 `results` payload for one page of hits."""
    verses = [
        shape_verse(
            hit,
            underlines_for(underline_spans.get(hit.point_id, []), spec),
            relevance_percent(hit.score, meta.max_score),
        )
        for hit in hits
    ]
    fragments = group_fragments(verses, continued_chapters=continued_chapters)
    items = [
        {
            "book_number": f.book_number,
            "book_name": f.book_name,
            "book_abbr": f.book_abbr,
            "chapter": f.chapter,
            "label": f.label,
            "continued": f.continued,
            "hit_count": f.hit_count,
            "verses": [asdict(v) for v in f.verses],
        }
        for f in fragments
    ]
    payload: dict[str, Any] = {
        "items": items,
        "counts": {"verses": meta.total_verses, "fragments": meta.total_fragments},
        "paging": {
            "page": meta.page,
            "total_pages": total_pages(meta.total_verses, meta.results_per_page),
        },
    }
    if meta.total_verses >= FRAGMENT_COUNT_DEPTH:
        # CR-17: the ranking reached its depth, so both counters are lower bounds.
        payload["counts_capped"] = True
    return payload
