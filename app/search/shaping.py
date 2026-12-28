"""Result shaping: badges, underlines, fragments, counts, paging (W-S-7/8/13).

Pure and deterministic. The backend returns ready list items; the frontend
only renders them (W-S-7).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from math import ceil
from typing import Any

from app.load.ascii_fold import fold
from app.load.books import get_book
from app.load.store import DENSE_NAME
from app.search.normalize import WORD_RE, normalize_query
from app.search.repository import SearchHit

LEXICAL_SOURCES = frozenset({"bm25_raw", "bm25_lemma", "bm25_ascii"})
FRAGMENT_COUNT_DEPTH = 10_000


@dataclass(frozen=True, slots=True)
class Underline:
    start: int
    length: int
    style: str  # "full" | "dotted" (ASCII-folded) | "dashed" (lemma, CR-12)


@dataclass(frozen=True, slots=True)
class ShapedVerse:
    point_id: Any
    book_number: int
    chapter: int
    reference: str
    verse: int
    text: str
    badge: str
    underlines: list[Underline]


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


def badge_for(sources: set[str] | frozenset[str]) -> str:
    has_dense = DENSE_NAME in sources
    has_lexical = bool(sources & LEXICAL_SOURCES)
    if has_dense and has_lexical:
        return "oba"
    if has_dense:
        return "sens"
    if has_lexical:
        return "słowa"
    raise ValueError("hit has no search source")


def underlines_for(
    text: str, query: str, lemma_query: str = "", text_lemma: str = ""
) -> list[Underline]:
    """Match query words in verse text with character offsets (W-S-8, CR-12).

    Precedence per surface word: exact -> "full", ASCII-folded -> "dotted",
    lemma match -> "dashed". Lemma matching aligns surface tokens with
    `text_lemma` tokens by position (spaCy lemmatizes token-wise); mismatched
    counts skip dashed underlines rather than risk underlining the wrong word.
    """
    qtokens = set(WORD_RE.findall(normalize_query(query)))
    qfolded = {fold(token) for token in qtokens}
    qlemmas = {fold(token) for token in WORD_RE.findall(normalize_query(lemma_query))}
    if not qtokens and not qlemmas:
        return []
    surface = list(WORD_RE.finditer(text))
    lemmas = WORD_RE.findall(text_lemma) if qlemmas else []
    aligned = bool(qlemmas) and len(surface) == len(lemmas)
    underlines: list[Underline] = []
    for i, match in enumerate(surface):
        token = match.group().lower()
        if token in qtokens:
            style = "full"
        elif fold(token) in qfolded:
            style = "dotted"
        elif aligned and fold(lemmas[i].lower()) in qlemmas:
            style = "dashed"
        else:
            continue
        underlines.append(Underline(start=match.start(), length=len(token), style=style))
    return underlines


def shape_verse(hit: SearchHit, query: str, lemma_query: str = "") -> ShapedVerse:
    payload = hit.payload
    text = str(payload.get("text", ""))
    return ShapedVerse(
        point_id=hit.point_id,
        book_number=int(payload.get("book_number", 0)),
        chapter=int(payload.get("chapter", 0)),
        reference=str(payload.get("reference", "")),
        verse=int(payload.get("verse", 0)),
        text=text,
        badge=badge_for(hit.sources),
        underlines=underlines_for(
            text, query, lemma_query=lemma_query, text_lemma=str(payload.get("text_lemma", ""))
        ),
    )


def group_fragments(
    verses: list[ShapedVerse], *, continued_from: tuple[int, int] | None = None
) -> list[Fragment]:
    """Group consecutive rank-ordered verses of the same chapter (W-S-7)."""
    fragments: list[Fragment] = []
    current: Fragment | None = None
    for verse in verses:
        key = (verse.book_number, verse.chapter)
        if current is None or (current.book_number, current.chapter) != key:
            book_number, book_name, book_abbr = get_book(verse.book_number)
            current = Fragment(
                book_number=book_number,
                book_name=book_name,
                book_abbr=book_abbr,
                chapter=verse.chapter,
                continued=continued_from == key,
                verses=[],
            )
            fragments.append(current)
        current.verses.append(verse)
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


def shape_page(
    hits: list[SearchHit],
    *,
    query: str,
    page: int,
    results_per_page: int,
    total_verses: int,
    total_fragments: int,
    lemma_query: str = "",
    continued_from: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Build the D-S-1 `results` payload for one page of hits."""
    verses = [shape_verse(hit, query, lemma_query=lemma_query) for hit in hits]
    fragments = group_fragments(verses, continued_from=continued_from)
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
        "counts": {"verses": total_verses, "fragments": total_fragments},
        "paging": {"page": page, "total_pages": total_pages(total_verses, results_per_page)},
    }
    if total_verses >= FRAGMENT_COUNT_DEPTH:
        # CR-17: the ranking reached its depth, so both counters are lower bounds.
        payload["counts_capped"] = True
    return payload
