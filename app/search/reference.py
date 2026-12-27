"""Reference recognition (SPEC-SEARCH W-S-2, Z-S-7).

Deterministic, model-free: normalize the query (ASCII-folded, lowercase),
split it into parts (spaces and commas), match 1-3 leading parts against
the books table (SPEC-LOAD D-4) longest-first — falling back to shorter
prefixes when the lookup fails (BUG-2: "rdz 1 3" = Rdz + chapter + verse) —
then parse the next part as the chapter and the optional one as the verse.
A recognized reference opens a chapter; anything else falls through to
regular search. Verse out of range is decided by the caller after fetching
the chapter (W-S-2 step 5), so it stays a valid reference here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from app.load.ascii_fold import fold
from app.load.books import BOOKS, chapter_count

# W-S-2 steps 2-3: chapter and verse are 1-3 digit numbers.
_NUMBER_RE = re.compile(r"\d{1,3}")

Kind = Literal["reference", "invalid_ref", "text"]


@dataclass(frozen=True, slots=True)
class Reference:
    book_number: int
    chapter: int
    verse: int | None


@dataclass(frozen=True, slots=True)
class ParsedQuery:
    kind: Kind
    reference: Reference | None = None


def _strip_ksiega_prefix(name: str) -> str | None:
    # "Księga Rodzaju" also matches as "Rodzaju" (W-S-2 example).
    prefix = "Księga "
    if name.startswith(prefix):
        return name[len(prefix) :]
    return None


def _build_book_index() -> dict[str, int]:
    index: dict[str, int] = {}
    for book in BOOKS:
        names = [book.name, book.abbr]
        without_prefix = _strip_ksiega_prefix(book.name)
        if without_prefix is not None:
            names.append(without_prefix)
        for name in names:
            index[fold(name).lower()] = book.number
    return index


_BOOK_INDEX = _build_book_index()


def _normalize(text: str) -> str:
    folded = fold(text).lower()
    without_dots = re.sub(r"(?<=\d)\.", "", folded)
    return " ".join(without_dots.split())


def parse_reference(query: str) -> ParsedQuery:
    """Classify the query: a valid reference, an invalid one, or plain text."""
    # W-S-2 step 1: parts are separated by spaces and commas; empty parts
    # (trailing comma, double separators) are not parts at all (BUG-4).
    parts = [part for part in re.split(r"[,\s]+", _normalize(query)) if part]
    if not parts:
        return ParsedQuery(kind="text")

    # W-S-2 steps 2-3: the book name is 1-3 leading parts; try longest
    # first and fall back to shorter prefixes when the books-table lookup
    # fails (BUG-2: "rdz 1 3" = Rdz + chapter 1 + verse 3).
    for take in (3, 2, 1):
        if len(parts) < take + 1:
            continue
        book_number = _BOOK_INDEX.get(" ".join(parts[:take]))
        if book_number is None:
            continue
        rest = parts[take:]
        if len(rest) > 2:
            return ParsedQuery(kind="text")
        chapter_text = rest[0]
        verse_text = rest[1] if len(rest) == 2 else None
        if not _NUMBER_RE.fullmatch(chapter_text) or (
            verse_text is not None and not _NUMBER_RE.fullmatch(verse_text)
        ):
            return ParsedQuery(kind="text")
        chapter = int(chapter_text)
        if not 1 <= chapter <= chapter_count(book_number):
            return ParsedQuery(
                kind="invalid_ref",
                reference=Reference(book_number=book_number, chapter=chapter, verse=None),
            )
        verse = int(verse_text) if verse_text is not None else None
        return ParsedQuery(
            kind="reference",
            reference=Reference(book_number=book_number, chapter=chapter, verse=verse),
        )
    return ParsedQuery(kind="text")
