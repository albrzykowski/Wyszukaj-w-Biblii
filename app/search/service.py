"""Search orchestration (SPEC-SEARCH W-S-2..13, D-S-1/3/7/9; lexical only, CR-19).

Deterministic and read-only. Reference recognition runs before any model
call and ignores filters (W-S-2); text search shares one filter set between
page query, count and global fragment ranking (D-S-9).
"""

from __future__ import annotations

import time
from collections.abc import Iterable, Mapping
from typing import Any

from app.load.ascii_fold import fold
from app.load.bibles import BIBLES, bible_list
from app.load.books import BOOKS, chapter_count, get_book
from app.search.compare import merge_chapters
from app.search.config import SearchConfig
from app.search.embedding import QueryEmbedder
from app.search.match_mode import MODES, transform_query, transform_query_tree
from app.search.query_lang import Node, Term, parse_query, tree_has_words
from app.search.reference import Reference, parse_reference
from app.search.repository import SearchFilters, SearchHit, SearchRepository
from app.search.shaping import FRAGMENT_COUNT_DEPTH, PageMeta, fragment_count, shape_page
from app.search.verify import verify

NO_MATCH_SUGGESTIONS = ["usuń filtry", "sprawdź pisownię"]
INVALID_REF_MESSAGE = "Nie ma takiego miejsca w tej księdze."
INVALID_REF_SUGGESTIONS = ["sprawdź numer rozdziału", "wybierz księgę z listy"]
DB_ERROR_MESSAGE = "Baza danych jest niedostępna. Spróbuj ponownie."
VERSE_OUT_OF_RANGE_NOTICE = "w tym rozdziale nie ma takiego wersetu"
PLACE_NOT_IN_INDEX_NOTICE = "tego miejsca nie ma w indeksie"
OT_BOOKS = 39  # books 1-39 are the Old Testament, 40-66 the New Testament


def validate_match(match: str | None) -> str:
    """CR-23: `match` is REQUIRED, no default (no silent fallback).

    Raises ValueError (API -> HTTP 400) for missing/empty/unknown values,
    including the legacy `words` and the removed `exact_ascii`/`forms_ascii`.
    """
    value = (match or "").strip().lower()
    if not value:
        raise ValueError("missing required parameter: match")
    if value not in MODES:
        raise ValueError(f"unknown match mode: {match}")
    return value


def validate_bible(bible: str | None, known: Iterable[str]) -> str:
    """CR-26: `bible` is REQUIRED on search and chapter (no default).

    Raises ValueError (API -> HTTP 400) for a missing or unknown id.
    """
    value = (bible or "").strip().lower()
    if not value:
        raise ValueError("missing required parameter: bible")
    if value not in known:
        raise ValueError(f"unknown bible: {bible}")
    return value


def validate_ignore_case(ignore_case: str | bool, mode: str) -> bool:
    """CR-21/23: `ignore_case` is boolean, allowed only with `exact`."""
    if isinstance(ignore_case, bool):
        value = ignore_case
    else:
        text = str(ignore_case).strip().lower()
        if text not in ("true", "false"):
            raise ValueError(f"invalid ignore_case value: {ignore_case}")
        value = text == "true"
    if value and mode != "exact":
        raise ValueError("ignore_case is only allowed with match=exact")
    return value


def validate_ignore_diacritics(ignore_diacritics: str | bool, mode: str) -> bool:
    """CR-23: `ignore_diacritics` is boolean, allowed only with `exact`."""
    if isinstance(ignore_diacritics, bool):
        value = ignore_diacritics
    else:
        text = str(ignore_diacritics).strip().lower()
        if text not in ("true", "false"):
            raise ValueError(f"invalid ignore_diacritics value: {ignore_diacritics}")
        value = text == "true"
    if value and mode != "exact":
        raise ValueError("ignore_diacritics is only allowed with match=exact")
    return value


def book_list() -> list[dict[str, Any]]:
    """Book filter data for the GUI (single source: the books table, W-S-2/DRY).

    CR-32: `chapters` feeds the comparison page's chapter select (W-S-2
    step 5: chapter counts come from the books table).
    """
    return [
        {
            "number": book.number,
            "name": book.name,
            "abbr": book.abbr,
            "chapters": book.chapters,
            "testament": "Stary Testament" if book.number <= OT_BOOKS else "Nowy Testament",
        }
        for book in BOOKS
    ]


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


def _parse_testament_filter(testament: str | None) -> str | None:
    if not testament:
        return None
    value = _TESTAMENT_ALIASES.get(fold(testament.strip()).lower())
    if value is None:
        raise ValueError(f"unknown testament filter: {testament}")
    return value


def _parse_book_filter(book: int | str | None) -> int | None:
    if book is None:
        return None
    try:
        candidate = int(book)
    except (TypeError, ValueError):
        candidate = None
    if candidate is not None and not _book_exists(candidate):
        candidate = None
    return candidate


def _book_exists(book_number: int) -> bool:
    try:
        chapter_count(book_number)
    except ValueError:
        return False
    return True


def _validate_chapter_ref(book: int | str, chapter: int | str) -> tuple[int, int]:
    """CR-32: the comparison needs a valid book + chapter (-> HTTP 400)."""
    try:
        book_num = int(book)
        chapter_num = int(chapter)
        max_chapter = chapter_count(book_num)
    except (TypeError, ValueError):
        raise ValueError(f"invalid book or chapter: {book}, {chapter}") from None
    if not 1 <= chapter_num <= max_chapter:
        raise ValueError(f"invalid chapter for book {book_num}: {chapter}")
    return book_num, chapter_num


def build_filters(testament: str | None, book: int | str | None) -> SearchFilters | None:
    """Build the filter set; raises ValueError for an unknown testament
    (ISSUE-1: it used to be silently dropped, so the filter did nothing)."""
    t = _parse_testament_filter(testament)
    b = _parse_book_filter(book)
    if t is None and b is None:
        return None
    return SearchFilters(testament=t, book_number=b)


class SearchService:
    def __init__(
        self,
        *,
        repo: SearchRepository,
        embedder: QueryEmbedder,
        config: SearchConfig,
        collections: Mapping[str, str] | None = None,
    ) -> None:
        self._repo = repo
        self._embedder = embedder
        self._config = config
        # CR-26: bible id -> Qdrant collection; defaults to the registry.
        self._collections = (
            dict(collections) if collections is not None else {b.id: b.collection for b in BIBLES}
        )
        self._repos: dict[str, SearchRepository] = {}
        # Per-stage timings of the last search() call, in seconds (D-S-7).
        self.last_timings: dict[str, float] = {}

    def books(self) -> list[dict[str, Any]]:
        return book_list()

    def compare(
        self, *, bible1: str | None, bible2: str | None, book: int | str, chapter: int | str
    ) -> dict[str, Any]:
        """CR-32: verse-by-verse comparison of two translations.

        Deterministic merge by verse number over the two chapters read from
        the bibles' own collections (Qdrant is the only source of truth).
        Invalid bibles/book/chapter raise ValueError (API -> HTTP 400).
        """
        repo1 = self._repo_for(validate_bible(bible1, self._collections))
        repo2 = self._repo_for(validate_bible(bible2, self._collections))
        book_num, chapter_num = _validate_chapter_ref(book, chapter)
        number, name, abbr = get_book(book_num)
        try:
            rows1 = repo1.chapter(book_number=book_num, chapter=chapter_num)
            rows2 = repo2.chapter(book_number=book_num, chapter=chapter_num)
        except Exception:
            return {"status": "error", "message": DB_ERROR_MESSAGE}
        return {
            "status": "ok",
            "compare": {
                "book_number": number,
                "book_name": name,
                "book_abbr": abbr,
                "chapter": chapter_num,
                "bible1": bible1,
                "bible2": bible2,
                "verses": merge_chapters(rows1, rows2),
            },
        }

    def bibles(self) -> list[dict[str, str]]:
        return bible_list()

    def _repo_for(self, bible_id: str) -> SearchRepository:
        """Repository bound to the bible's collection (cached per id, CR-26)."""
        repo = self._repos.get(bible_id)
        if repo is None:
            repo = self._repo.for_collection(self._collections[bible_id])
            self._repos[bible_id] = repo
        return repo

    def chapter(
        self, *, book: int | str, chapter: int | str, bible: str | None
    ) -> dict[str, Any]:
        repo = self._repo_for(validate_bible(bible, self._collections))
        return self._chapter_response(repo, book=book, chapter=chapter)

    def _chapter_response(
        self, repo: SearchRepository, *, book: int | str, chapter: int | str
    ) -> dict[str, Any]:
        try:
            book_num = int(book)
            chapter_num = int(chapter)
            max_chapter = chapter_count(book_num)
        except (TypeError, ValueError):
            return self._invalid_ref()
        if not 1 <= chapter_num <= max_chapter:
            return self._invalid_ref()
        return self._chapter_ok(repo, book_num, chapter_num)

    def _chapter_ok(
        self, repo: SearchRepository, book_num: int, chapter_num: int
    ) -> dict[str, Any]:
        try:
            return {"status": "ok", "chapter": self._chapter_payload(repo, book_num, chapter_num)}
        except Exception:
            return {"status": "error", "message": DB_ERROR_MESSAGE}

    def search(self, *, query: str, match: str, **params: Any) -> dict[str, Any]:
        ctx = self._search_context(query, match, params)
        if "status" in ctx:
            return ctx
        ranking = self._rank(
            query=ctx["qv"], spec=ctx["spec"], filters=ctx["filters"], repo=ctx["repo"]
        )
        if ranking is None:
            return {"status": "error", "message": DB_ERROR_MESSAGE}
        ctx["timings"]["query"] = time.perf_counter() - ctx["t0"] - sum(ctx["timings"].values())
        return self._results_response(ranking, ctx)

    def _search_context(self, query: str, match: str, params: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        opts = self._search_options(match, params)
        repo = self._repo_for(validate_bible(params.get("bible"), self._collections))
        early, tree = self._early_search_result(query, repo)
        if early is not None:
            return early
        timings: dict[str, float] = {"normalize": time.perf_counter() - t0}
        qv = self._embedder.embed_query(query)
        spec = self._build_spec(opts, qv, tree)
        timings["embed"] = time.perf_counter() - t0 - sum(timings.values())
        return {
            "t0": t0,
            "qv": qv,
            "spec": spec,
            "repo": repo,
            "filters": build_filters(params.get("testament"), params.get("book")),
            "page": parse_page(params.get("page", 1)),
            "case_insensitive": opts["case_insensitive"],
            "timings": timings,
        }

    def _build_spec(self, opts: dict[str, Any], qv: Any, tree: Node) -> Any:
        """Single-phrase queries keep the legacy transform (CR-30: no drift);
        operator queries get the prepared boolean tree."""
        if isinstance(tree, Term) and not tree.negated:
            return transform_query(
                opts["mode"], tree.text, qv.lemma_query,
                ignore_case=opts["case_insensitive"], ignore_diacritics=opts["no_diacritics"],
            )
        return transform_query_tree(
            opts["mode"], tree,
            ignore_diacritics=opts["no_diacritics"], lemmatize=self._embedder.lemmatize,
        )

    def _search_options(self, match: str, params: dict[str, Any]) -> dict[str, Any]:
        mode = validate_match(match)
        no_diacritics = validate_ignore_diacritics(params.get("ignore_diacritics", False), mode)
        return {
            "mode": mode,
            "case_insensitive": validate_ignore_case(params.get("ignore_case", False), mode),
            "no_diacritics": no_diacritics,
        }

    def _early_search_result(
        self, query: str, repo: SearchRepository
    ) -> tuple[dict[str, Any] | None, Node | None]:
        """Reference/wordless short-circuits; returns (early_result, tree)."""
        parsed = parse_reference(query)  # W-S-2: before models, ignores filters
        ref_result = self._reference_result(parsed, repo)
        if ref_result is not None:
            return ref_result, None
        # CR-30: parse the RAW query before any normalization; syntax errors
        # raise ValueError (API -> HTTP 400).
        tree = parse_query(query)
        if tree is None or not tree_has_words(tree):
            # CR-13: wordless queries (punctuation/whitespace only) have
            # nothing to search -> no_matches without model or DB calls.
            return self._no_matches(), None
        return None, tree

    def _reference_result(self, parsed: Any, repo: SearchRepository) -> dict[str, Any] | None:
        if parsed.kind == "invalid_ref":
            return self._invalid_ref()
        if parsed.kind == "reference" and parsed.reference is not None:
            return self._reference_view(parsed.reference, repo)
        return None

    def _rank(
        self,
        *,
        query: Any,
        spec: Any,
        filters: SearchFilters | None,
        repo: SearchRepository,
    ) -> list[SearchHit] | None:
        try:
            return repo.ranking(query=query, spec=spec, filters=filters, depth=FRAGMENT_COUNT_DEPTH)
        except Exception:
            return None

    def _verify_hits(
        self, ranking: list[SearchHit], spec: Any, case_insensitive: bool
    ) -> tuple[list[SearchHit], dict[Any, list[tuple[int, int]]]]:
        underline_spans: dict[Any, list[tuple[int, int]]] = {}
        verified: list[SearchHit] = []
        for hit in ranking:
            payload = hit.payload
            # CR-30: (matched, spans) — a pure-negation match has empty spans
            # but still counts as a hit.
            matched, spans = verify(
                text=str(payload.get("text", "")),
                text_ascii=str(payload.get("text_ascii", "")),
                text_lemma=str(payload.get("text_lemma", "")),
                spec=spec,
                ignore_case=case_insensitive,
            )
            if matched:
                verified.append(hit)
                underline_spans[hit.point_id] = spans
        return verified, underline_spans

    def _results_response(self, ranking: list[SearchHit], ctx: dict[str, Any]) -> dict[str, Any]:
        verified, underline_spans = self._verify_hits(
            ranking, ctx["spec"], ctx["case_insensitive"]
        )
        per_page = self._config.results_per_page
        offset = (ctx["page"] - 1) * per_page
        hits = verified[offset : offset + per_page]
        if not hits:
            self._store_timings(ctx["timings"])
            return self._no_matches()
        result = self._shape_verified(hits, verified, underline_spans, ctx, offset)
        ctx["timings"]["shape"] = time.perf_counter() - ctx["t0"] - sum(ctx["timings"].values())
        self._store_timings(ctx["timings"])
        return {"status": "ok", "type": "results", **result}

    def _shape_verified(
        self,
        hits: list[SearchHit],
        verified: list[SearchHit],
        underline_spans: dict[Any, list[tuple[int, int]]],
        ctx: dict[str, Any],
        offset: int,
    ) -> dict[str, Any]:
        # BUG-10: "cd." marks a chapter with hits on the immediately previous
        # page (the window [offset - per_page, offset)); consecutive-run
        # detection cannot work with an interleaved ranking.
        per_page = self._config.results_per_page
        previous = verified[max(0, offset - per_page) : offset] if offset else []
        continued = frozenset(
            (int(p.payload["book_number"]), int(p.payload["chapter"])) for p in previous
        )
        return shape_page(
            hits,
            meta=PageMeta(
                page=ctx["page"],
                results_per_page=per_page,
                total_verses=len(verified),
                total_fragments=fragment_count(
                    (hit.payload["book_number"], hit.payload["chapter"]) for hit in verified
                ),
                # CR-28: the best VERIFIED hit defines 100 % — an unverified
                # top-of-ranking hit is not a result and must not dim the
                # real best hit below 100.
                max_score=max((hit.score for hit in verified), default=0.0),
            ),
            underline_spans=underline_spans,
            spec=ctx["spec"],
            continued_chapters=continued,
        )

    def _store_timings(self, timings: dict[str, float]) -> None:
        # Per-stage durations in seconds (D-S-7); read by tests/monitoring.
        rounded = {stage: round(seconds, 6) for stage, seconds in timings.items()}
        rounded["total"] = round(sum(rounded.values()), 6)
        self.last_timings = rounded

    def _chapter_payload(
        self, repo: SearchRepository, book_number: int, chapter: int
    ) -> dict[str, Any]:
        number, name, abbr = get_book(book_number)
        rows = repo.chapter(book_number=book_number, chapter=chapter)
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

    def _reference_view(self, ref: Reference, repo: SearchRepository) -> dict[str, Any]:
        response = self._chapter_response(repo, book=ref.book_number, chapter=ref.chapter)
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
