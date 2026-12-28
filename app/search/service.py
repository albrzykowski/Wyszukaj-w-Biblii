"""Search orchestration (SPEC-SEARCH W-S-2..13, D-S-1/3/7/9).

Deterministic and read-only. Reference recognition runs before any model
call and ignores filters (W-S-2); text search shares one filter set between
page query, count and global fragment ranking (D-S-9).
"""

from __future__ import annotations

import time
from typing import Any

from app.load.ascii_fold import fold
from app.load.books import BOOKS, chapter_count, get_book
from app.search.config import SearchConfig
from app.search.embedding import QueryEmbedder
from app.search.normalize import has_word_char, normalize_query
from app.search.reference import Reference, parse_reference
from app.search.repository import SearchFilters, SearchRepository
from app.search.rerank import Reranker
from app.search.shaping import FRAGMENT_COUNT_DEPTH, fragment_count, shape_page

MODES = frozenset({"sens", "słowa", "oba"})
RERANK_MODES = frozenset({"sens", "oba"})

NO_MATCH_SUGGESTIONS = ["zmień tryb dopasowania", "usuń filtry", "sprawdź pisownię"]
INVALID_REF_MESSAGE = "Nie ma takiego miejsca w tej księdze."
INVALID_REF_SUGGESTIONS = ["sprawdź numer rozdziału", "wybierz księgę z listy"]
DB_ERROR_MESSAGE = "Baza danych jest niedostępna. Spróbuj ponownie."
VERSE_OUT_OF_RANGE_NOTICE = "w tym rozdziale nie ma takiego wersetu"
PLACE_NOT_IN_INDEX_NOTICE = "tego miejsca nie ma w indeksie"
OT_BOOKS = 39  # books 1-39 are the Old Testament, 40-66 the New Testament


def book_list() -> list[dict[str, Any]]:
    """Book filter data for the GUI (single source: the books table, W-S-2/DRY)."""
    return [
        {
            "number": book.number,
            "name": book.name,
            "abbr": book.abbr,
            "testament": "Stary Testament" if book.number <= OT_BOOKS else "Nowy Testament",
        }
        for book in BOOKS
    ]


def normalize_mode(mode: str | None) -> str:
    """Canonical mode name; None/empty means the default (Z-S-6).

    Raises ValueError for unknown values (ISSUE-1: silent fallback to the
    default masked typos); the API layer turns that into HTTP 400.
    """
    folded = fold((mode or "").strip()).lower()
    if not folded:
        return "oba"  # default mode (Z-S-6)
    if folded in {"sens", "oba"}:
        return folded
    if folded == "slowa":
        return "słowa"
    raise ValueError(f"unknown search mode: {mode}")


def parse_page(value: int | str | None) -> int:
    """Page number for the search request (W-S-13, D-S-1).

    None/empty means the first page; anything else must be a positive
    integer — invalid values raise ValueError (ISSUE-4: they used to be
    silently normalized to 1); the API layer turns that into HTTP 400.
    """
    if value is None or value == "":
        return 1
    text = str(value).strip()
    if not text.isdigit() or int(text) < 1:
        raise ValueError(f"invalid page number: {value}")
    return int(text)


_TESTAMENT_ALIASES = {
    "stary testament": "Stary Testament",
    "nowy testament": "Nowy Testament",
}


def build_filters(testament: str | None, book: int | str | None) -> SearchFilters | None:
    """Build the filter set; raises ValueError for an unknown testament
    (ISSUE-1: it used to be silently dropped, so the filter did nothing)."""
    t: str | None = None
    if testament:
        t = _TESTAMENT_ALIASES.get(fold(testament.strip()).lower())
        if t is None:
            raise ValueError(f"unknown testament filter: {testament}")
    b: int | None = None
    if book is not None:
        try:
            candidate = int(book)
        except (TypeError, ValueError):
            candidate = 0
        try:
            chapter_count(candidate)
        except ValueError:
            pass
        else:
            b = candidate
    return SearchFilters(testament=t, book_number=b) if (t or b is not None) else None


class SearchService:
    def __init__(
        self,
        *,
        repo: SearchRepository,
        embedder: QueryEmbedder,
        reranker: Reranker,
        config: SearchConfig,
    ) -> None:
        self._repo = repo
        self._embedder = embedder
        self._reranker = reranker
        self._config = config
        # Per-stage timings of the last search() call, in seconds (D-S-7).
        self.last_timings: dict[str, float] = {}

    def books(self) -> list[dict[str, Any]]:
        return book_list()

    def chapter(self, *, book: int | str, chapter: int | str) -> dict[str, Any]:
        try:
            book_num = int(book)
            chapter_num = int(chapter)
            max_chapter = chapter_count(book_num)
        except (TypeError, ValueError):
            return self._invalid_ref()
        if not 1 <= chapter_num <= max_chapter:
            return self._invalid_ref()
        try:
            return {"status": "ok", "chapter": self._chapter_payload(book_num, chapter_num)}
        except Exception:
            return {"status": "error", "message": DB_ERROR_MESSAGE}

    def search(
        self,
        *,
        query: str,
        mode: str | None = None,
        testament: str | None = None,
        book: int | str | None = None,
        page: int | str = 1,
    ) -> dict[str, Any]:
        canonical_mode = normalize_mode(mode)
        t0 = time.perf_counter()
        parsed = parse_reference(query)  # W-S-2: before models, ignores filters
        if parsed.kind == "invalid_ref":
            return self._invalid_ref()
        if parsed.kind == "reference" and parsed.reference is not None:
            return self._reference_view(parsed.reference)

        normalized = normalize_query(query)
        if not has_word_char(normalized):
            # CR-13: wordless queries (punctuation/whitespace only) have
            # nothing to search -> no_matches without model or DB calls (W-S-11).
            return self._no_matches()

        p = parse_page(page)
        per_page = self._config.results_per_page
        offset = (p - 1) * per_page
        filters = build_filters(testament, book)

        timings: dict[str, float] = {"normalize": time.perf_counter() - t0}
        qv = self._embedder.embed_query(query)
        timings["embed"] = time.perf_counter() - t0 - sum(timings.values())

        try:
            ranking = self._repo.ranking(
                query=qv,
                mode=canonical_mode,
                filters=filters,
                depth=FRAGMENT_COUNT_DEPTH,
                ascii_fallback_threshold=self._config.ascii_fallback_threshold,
                min_dense_score=self._config.min_dense_score,
            )
        except Exception:
            return {"status": "error", "message": DB_ERROR_MESSAGE}
        timings["query"] = time.perf_counter() - t0 - sum(timings.values())

        # D-S-9/W-S-7: one stable ranking (depth 10 000) is the single source
        # for the page slice, the verse counter and the fragment counter, so
        # the counter always describes the same set as the list and pages
        # cannot overlap (Qdrant's RRF order is not stable across different
        # limits, so limit/offset pagination against separate queries can
        # duplicate or skip hits at page boundaries).
        total_verses = len(ranking)
        hits = ranking[offset : offset + per_page]
        if total_verses == 0 or not hits:
            self._store_timings(timings)
            return self._no_matches()

        # W-S-6: rerank only the first page, and never in "słowa" mode.
        if p == 1 and canonical_mode in RERANK_MODES:
            hits = self._reranker.rerank(normalized, hits)
        timings["rerank"] = time.perf_counter() - t0 - sum(timings.values())

        continued_from = None
        if offset > 0:
            previous = ranking[offset - 1].payload
            continued_from = (int(previous["book_number"]), int(previous["chapter"]))

        result = shape_page(
            hits,
            query=normalized,
            page=p,
            results_per_page=per_page,
            total_verses=total_verses,
            total_fragments=fragment_count(
                (hit.payload["book_number"], hit.payload["chapter"]) for hit in ranking
            ),
            lemma_query=qv.lemma_query,
            continued_from=continued_from,
        )
        timings["shape"] = time.perf_counter() - t0 - sum(timings.values())
        self._store_timings(timings)
        return {"status": "ok", "type": "results", **result}

    def _store_timings(self, timings: dict[str, float]) -> None:
        # Per-stage durations in seconds (D-S-7); read by tests/monitoring.
        rounded = {stage: round(seconds, 6) for stage, seconds in timings.items()}
        rounded["total"] = round(sum(rounded.values()), 6)
        self.last_timings = rounded

    def _chapter_payload(self, book_number: int, chapter: int) -> dict[str, Any]:
        number, name, abbr = get_book(book_number)
        rows = self._repo.chapter(book_number=book_number, chapter=chapter)
        verses = [
            {"verse": int(row.get("verse", 0)), "text": str(row.get("text", ""))} for row in rows
        ]
        return {
            "book_number": number,
            "book_name": name,
            "book_abbr": abbr,
            "chapter": chapter,
            "verses": verses,
        }

    def _reference_view(self, ref: Reference) -> dict[str, Any]:
        response = self.chapter(book=ref.book_number, chapter=ref.chapter)
        if response["status"] != "ok":
            return response
        chapter = response["chapter"]
        max_verse = max((v["verse"] for v in chapter["verses"]), default=0)
        highlight = ref.verse if ref.verse is not None and 1 <= ref.verse <= max_verse else None
        return {
            "status": "ok",
            "type": "chapter_view",
            "chapter": chapter,
            "highlight": highlight,
            "notice": self._reference_notice(chapter, ref.verse, highlight),
        }

    @staticmethod
    def _reference_notice(
        chapter: dict[str, Any], verse: int | None, highlight: int | None
    ) -> str | None:
        if not chapter["verses"]:
            # ISSUE-7: the place is valid per the books table but missing
            # from the index (e.g. the test corpus) — the whole chapter is
            # absent, not just the verse.
            return PLACE_NOT_IN_INDEX_NOTICE
        if verse is not None and highlight is None:
            return VERSE_OUT_OF_RANGE_NOTICE
        return None

    @staticmethod
    def _no_matches() -> dict[str, Any]:
        return {"status": "no_matches", "suggestions": list(NO_MATCH_SUGGESTIONS)}

    @staticmethod
    def _invalid_ref() -> dict[str, Any]:
        return {
            "status": "invalid_ref",
            "message": INVALID_REF_MESSAGE,
            "suggestions": list(INVALID_REF_SUGGESTIONS),
        }
