"""CR-18 orchestration: map books, clean verses, validate and write Beblia XML."""

from __future__ import annotations

import hashlib
import html
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from app.convert.errors import ConversionError
from app.convert.reader import ModuleData, RawVerse, read_module
from app.convert.text import CleanedText, clean_text
from app.convert.writer import OutputBook, OutputChapter, OutputVerse, write_bible_xml
from app.load.ascii_fold import fold
from app.load.books import BOOKS, chapter_count

# Polish name variants beyond the canonical book names and abbreviations.
_NAME_ALIASES: dict[str, int] = {
    "1 Mojżeszowa": 1,
    "I Mojżeszowa": 1,
    "1 Księga Mojżeszowa": 1,
    "I Księga Mojżeszowa": 1,
    "Rodzaju": 1,
    "2 Mojżeszowa": 2,
    "II Mojżeszowa": 2,
    "2 Księga Mojżeszowa": 2,
    "II Księga Mojżeszowa": 2,
    "Wyjścia": 2,
    "3 Mojżeszowa": 3,
    "III Mojżeszowa": 3,
    "Kapłańska": 3,
    "4 Mojżeszowa": 4,
    "IV Mojżeszowa": 4,
    "Liczb": 4,
    "5 Mojżeszowa": 5,
    "V Mojżeszowa": 5,
    "Powtórzonego Prawa": 5,
    "Psalmy": 19,
    "Pieśń Salomona": 22,
    "Ob": 31,
    "Abdiasz": 31,
    "Ewangelia Mateusza": 40,
    "Ewangelia Marka": 41,
    "Ewangelia Łukasza": 42,
    "Ewangelia Jana": 43,
    "Jan": 43,
    "1Jn": 62,
    "1 Jn": 62,
    "1 Jan": 62,
    "2Jn": 63,
    "2 Jan": 63,
    "3Jn": 64,
    "3 Jan": 64,
    "Objawienie Janowe": 66,
    "Objawienie": 66,
    "Apokalipsa": 66,
}


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", fold(name).lower()).strip()


_NAME_TO_NUMBER: dict[str, int] = {}
for _book in BOOKS:
    _NAME_TO_NUMBER[_normalize_name(_book.name)] = _book.number
    _NAME_TO_NUMBER[_normalize_name(_book.abbr)] = _book.number
for _alias, _number in _NAME_ALIASES.items():
    _NAME_TO_NUMBER[_normalize_name(_alias)] = _number


@dataclass(frozen=True, slots=True)
class BookMapping:
    source_to_number: dict[int, int]
    rejected: list[str]
    rejected_sources: frozenset[int]


@dataclass(frozen=True, slots=True)
class CleanedVerse:
    book: int
    chapter: int
    verse: int
    text: str
    dropped_blocks: int
    stripped_markers: int
    warning: str
    deduplicated: bool = False


@dataclass(slots=True)
class Report:
    books: int = 0
    chapters: int = 0
    verses: int = 0
    rejected_books: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dropped_blocks: int = 0
    stripped_markers: int = 0
    deduplicated: int = 0

    def summary(self) -> str:
        lines = [
            f"Converted {self.books} books, {self.chapters} chapters, {self.verses} verses.",
            f"Rejected books: {', '.join(self.rejected_books) if self.rejected_books else 'none'}",
            f"Removed markup blocks: {self.dropped_blocks}",
            f"Stripped markers: {self.stripped_markers}",
            f"Deduplicated verses: {self.deduplicated}",
            f"Warnings: {len(self.warnings)}",
            *self.warnings,
        ]
        return "\n".join(lines)


def convert_module(input_path: str | Path, output_path: str | Path) -> Report:
    """Convert a MyBible/MySword module into a Beblia-format XML file."""
    src = Path(input_path)
    dst = Path(output_path)
    module = read_module(src)
    book_map = map_books(module)
    cleaned = _clean_verses(module.verses, book_map, module.fmt)
    books, chapter_warnings = _validate_and_group(cleaned)

    language = _clean_description(module.language)
    status = (
        f"Konwersja z modułu MyBible: {src.name}, "
        f"suma SHA-256: {_sha256(src)}"
    )
    write_bible_xml(dst, language=language, status=status, books=books)
    return Report(
        books=len(books),
        chapters=sum(len(b.chapters) for b in books),
        verses=sum(len(c.verses) for b in books for c in b.chapters),
        rejected_books=book_map.rejected,
        warnings=[c.warning for c in cleaned if c.warning] + chapter_warnings,
        dropped_blocks=sum(c.dropped_blocks for c in cleaned),
        stripped_markers=sum(c.stripped_markers for c in cleaned),
        deduplicated=sum(1 for c in cleaned if c.deduplicated),
    )


def _map_mysword_books(verses: list[RawVerse]) -> BookMapping:
    mapping: dict[int, int] = {}
    rejected: list[str] = []
    rejected_sources: set[int] = set()
    for number in sorted({v.book for v in verses}):
        if number < 1:
            raise ConversionError(f"Invalid book number: {number}")
        if number > 66:
            rejected.append(str(number))
            rejected_sources.add(number)
            continue
        mapping[number] = number
    return BookMapping(mapping, rejected, frozenset(rejected_sources))


def _resolve_mybible_book(short: str, long: str) -> int | None:
    found = {
        _NAME_TO_NUMBER.get(_normalize_name(name))
        for name in (short, long)
        if name
    } - {None}
    if len(found) != 1:
        return None
    return found.pop()


@dataclass
class _MyBibleBooks:
    mapping: dict[int, int] = field(default_factory=dict)
    rejected: list[str] = field(default_factory=list)
    rejected_sources: set[int] = field(default_factory=set)
    unresolved: list[str] = field(default_factory=list)

    def add(self, number: int, short: str, long: str) -> None:
        if number > 660:
            self._reject(number, short, long)
        elif number < 10 or number % 10 != 0:
            raise ConversionError(f"Invalid PalmBible+ book number: {number}")
        else:
            self._assign(number, short, long)

    def _assign(self, number: int, short: str, long: str) -> None:
        mapped = _resolve_mybible_book(short, long)
        if mapped is None:
            self.unresolved.append(f"{number}: {short!r} / {long!r}")
        elif mapped in self.mapping.values():
            raise ConversionError(f"Duplicate book mapping to {mapped}")
        else:
            self.mapping[number] = mapped

    def _reject(self, number: int, short: str, long: str) -> None:
        label = " / ".join(part for part in (short, long) if part) or "unnamed"
        self.rejected.append(f"{number} ({label})")
        self.rejected_sources.add(number)

    def result(self) -> BookMapping:
        if self.unresolved:
            raise ConversionError("Unrecognised book names: " + "; ".join(self.unresolved))
        return BookMapping(self.mapping, self.rejected, frozenset(self.rejected_sources))


def _map_mybible_books(book_names: dict[int, tuple[str, str]]) -> BookMapping:
    # PalmBible+ canonical book numbers are 10, 20, ..., 660; 670+ are deuterocanonical.
    collector = _MyBibleBooks()
    for number, (short, long) in sorted(book_names.items()):
        collector.add(number, short, long)
    return collector.result()


def map_books(module: ModuleData) -> BookMapping:
    """Map source book numbers to 1-66 and list rejected deuterocanonical books."""
    if module.fmt == "mysword":
        return _map_mysword_books(module.verses)
    return _map_mybible_books(module.book_names)


def _validate_coordinates(raw: RawVerse, number: int) -> None:
    if raw.chapter <= 0:
        raise ConversionError(
            f"Chapter number {raw.chapter} in book {number}, verse {raw.verse}"
        )
    if raw.verse <= 0:
        raise ConversionError(
            f"Verse number {raw.verse} in book {number}, chapter {raw.chapter}"
        )


def _clean_verse_text(raw: RawVerse, fmt: str) -> tuple[CleanedText, str, bool]:
    result = clean_text(raw.text, fmt)
    text, deduplicated = result.text, False
    if result.markers and text:
        collapsed = _deduplicate(text)
        if collapsed is not None:
            text, deduplicated = collapsed, True
    return result, text, deduplicated


def _sequence_warning(cleaned: list[CleanedVerse], number: int, raw: RawVerse) -> str:
    if not cleaned or cleaned[-1].book != number or cleaned[-1].chapter != raw.chapter:
        return ""
    previous = cleaned[-1].verse
    warning = ""
    if raw.verse == previous:
        warning = f"Duplicate verse in book {number}, {raw.chapter},{raw.verse}"
    elif raw.verse != previous + 1:
        warning = (
            f"Verse numbering gap in book {number}, "
            f"chapter {raw.chapter}: {previous} -> {raw.verse}"
        )
    return warning


def _verse_warning(cleaned: list[CleanedVerse], number: int, raw: RawVerse, text: str) -> str:
    if not text:
        return f"Empty verse skipped: book {number}, {raw.chapter},{raw.verse}"
    return _sequence_warning(cleaned, number, raw)


def _clean_verse(
    cleaned: list[CleanedVerse], raw: RawVerse, book_map: BookMapping, fmt: str
) -> CleanedVerse | None:
    if raw.book in book_map.rejected_sources:
        return None
    if raw.book not in book_map.source_to_number:
        raise ConversionError(f"Verse from unmapped book number {raw.book}")
    number = book_map.source_to_number[raw.book]
    _validate_coordinates(raw, number)
    result, text, deduplicated = _clean_verse_text(raw, fmt)
    return CleanedVerse(
        number,
        raw.chapter,
        raw.verse,
        text,
        result.dropped_blocks,
        result.markers,
        _verse_warning(cleaned, number, raw, text),
        deduplicated,
    )


def _clean_verses(
    verses: list[RawVerse], book_map: BookMapping, fmt: str
) -> list[CleanedVerse]:
    cleaned: list[CleanedVerse] = []
    for raw in sorted(verses, key=lambda v: (v.book, v.chapter, v.verse)):
        item = _clean_verse(cleaned, raw, book_map, fmt)
        if item is not None:
            cleaned.append(item)
    return cleaned


def _deduplicate(text: str) -> str | None:
    """Collapse 'A A' (exact double, with or without a space) to A."""
    half = len(text) // 2
    if half and text[:half] == text[half:]:
        return text[:half]
    if len(text) % 2 == 1 and text[half] == " " and text[:half] == text[half + 1 :]:
        return text[:half]
    return None


def _chapter_warning(number: int, chapters: set[int]) -> str:
    expected = chapter_count(number)
    keys = sorted(chapters)
    # A missing chapter in the middle is data corruption; a different total
    # count (contiguous numbering) is just a different versification.
    missing = [c for c in range(keys[0], keys[-1] + 1) if c not in chapters]
    if missing:
        raise ConversionError(f"Book {number}: missing chapters {missing}")
    if len(keys) != expected or keys[-1] != expected:
        return (
            f"Book {number}: {len(keys)} chapters, expected {expected}"
            " (different versification)"
        )
    return ""


def _validate_and_group(
    cleaned: list[CleanedVerse],
) -> tuple[list[OutputBook], list[str]]:
    by_book: dict[int, dict[int, list[OutputVerse]]] = defaultdict(lambda: defaultdict(list))
    chapters_present: dict[int, set[int]] = defaultdict(set)
    for item in cleaned:
        chapters_present[item.book].add(item.chapter)
        if item.text:
            by_book[item.book][item.chapter].append(OutputVerse(item.verse, item.text))

    warnings = [
        warning
        for number, chapters in sorted(chapters_present.items())
        if (warning := _chapter_warning(number, chapters))
    ]

    books = [
        OutputBook(
            number,
            [
                # A chapter whose every verse is empty still keeps its place
                # (the corpus itself has an empty chapter: Ml 4 in SNP 2018).
                OutputChapter(chapter, by_book[number].get(chapter, []))
                for chapter in sorted(chapters_present[number])
            ],
        )
        for number in sorted(chapters_present)
    ]
    return books, warnings


def _clean_description(description: str) -> str:
    plain = html.unescape(re.sub(r"<[^>]*>", " ", description))
    return re.sub(r"\s+", " ", plain).strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
