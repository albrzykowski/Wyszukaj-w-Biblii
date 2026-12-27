"""Reference recognition (SPEC-SEARCH W-S-2, Z-S-7).

Deterministic, model-free: normalize the query (ASCII-folded, lowercase),
apply the spec regex, match the book name against the books table
(SPEC-LOAD D-4), validate the chapter against the book's chapter count.
A recognized reference opens a chapter; anything else falls through to
regular search. Verse out of range is decided by the caller after
fetching the chapter (W-S-2 step 5), so it stays a valid reference here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from app.load.ascii_fold import fold
from app.load.books import BOOKS, chapter_count

# W-S-2: syntax after ASCII+lowercase normalization.
_REF_RE = re.compile(r"^([a-z0-9]+(?: [a-z0-9]+){0,2}) (\d{1,3})(?:[, ]+(\d{1,3}))?$")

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
    match = _REF_RE.match(_normalize(query))
    if match is None:
        return ParsedQuery(kind="text")

    name, chapter_text, verse_text = match.groups()
    book_number = _BOOK_INDEX.get(name)
    if book_number is None:
        return ParsedQuery(kind="text")

    chapter = int(chapter_text)
    if not 1 <= chapter <= chapter_count(book_number):
        return ParsedQuery(
            kind="invalid_ref",
            reference=Reference(book_number=book_number, chapter=chapter, verse=None),
        )

    verse = int(verse_text) if verse_text is not None else None
    return ParsedQuery(
        kind="reference", reference=Reference(book_number=book_number, chapter=chapter, verse=verse)
    )
