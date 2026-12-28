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
from app.convert.text import clean_text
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
    warning: str


@dataclass(slots=True)
class Report:
    books: int = 0
    chapters: int = 0
    verses: int = 0
    rejected_books: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dropped_blocks: int = 0

    def summary(self) -> str:
        lines = [
            f"Converted {self.books} books, {self.chapters} chapters, {self.verses} verses.",
            f"Rejected books: {', '.join(self.rejected_books) if self.rejected_books else 'none'}",
            f"Removed markup blocks: {self.dropped_blocks}",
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
    books = _validate_and_group(cleaned)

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
        warnings=[c.warning for c in cleaned if c.warning],
        dropped_blocks=sum(c.dropped_blocks for c in cleaned),
    )


def map_books(module: ModuleData) -> BookMapping:
    """Map source book numbers to 1-66 and list rejected deuterocanonical books."""
    if module.fmt == "mysword":
        mapping: dict[int, int] = {}
        rejected: list[str] = []
        rejected_sources: set[int] = set()
        for number in sorted({v.book for v in module.verses}):
            if 1 <= number <= 66:
                mapping[number] = number
            elif number > 66:
                rejected.append(str(number))
                rejected_sources.add(number)
            else:
                raise ConversionError(f"Invalid book number: {number}")
        return BookMapping(mapping, rejected, frozenset(rejected_sources))

    mapping = {}
    rejected = []
    rejected_sources = set()
    unresolved: list[str] = []
    # PalmBible+ canonical book numbers are 10, 20, ..., 660; 670+ are deuterocanonical.
    for number, (short, long) in sorted(module.book_names.items()):
        if number > 660:
            label = " / ".join(part for part in (short, long) if part) or "unnamed"
            rejected.append(f"{number} ({label})")
            rejected_sources.add(number)
            continue
        if number < 10 or number % 10 != 0:
            raise ConversionError(f"Invalid PalmBible+ book number: {number}")
        found = {
            _NAME_TO_NUMBER.get(_normalize_name(name))
            for name in (short, long)
            if name
        } - {None}
        if len(found) != 1:
            unresolved.append(f"{number}: {short!r} / {long!r}")
            continue
        mapped = found.pop()
        if mapped in mapping.values():
            raise ConversionError(f"Duplicate book mapping to {mapped}")
        mapping[number] = mapped
    if unresolved:
        raise ConversionError("Unrecognised book names: " + "; ".join(unresolved))
    return BookMapping(mapping, rejected, frozenset(rejected_sources))


def _clean_verses(
    verses: list[RawVerse], book_map: BookMapping, fmt: str
) -> list[CleanedVerse]:
    cleaned: list[CleanedVerse] = []
    for raw in sorted(verses, key=lambda v: (v.book, v.chapter, v.verse)):
        if raw.book in book_map.rejected_sources:
            continue
        if raw.book not in book_map.source_to_number:
            raise ConversionError(f"Verse from unmapped book number {raw.book}")
        number = book_map.source_to_number[raw.book]
        if raw.chapter <= 0:
            raise ConversionError(
                f"Chapter number {raw.chapter} in book {number}, verse {raw.verse}"
            )
        if raw.verse <= 0:
            raise ConversionError(
                f"Verse number {raw.verse} in book {number}, chapter {raw.chapter}"
            )
        result = clean_text(raw.text, fmt)
        warning = ""
        if not result.text:
            warning = f"Empty verse skipped: book {number}, {raw.chapter},{raw.verse}"
        elif cleaned and cleaned[-1].book == number and cleaned[-1].chapter == raw.chapter:
            previous_verse = cleaned[-1].verse
            if raw.verse == previous_verse:
                warning = f"Duplicate verse in book {number}, {raw.chapter},{raw.verse}"
            elif raw.verse != previous_verse + 1:
                warning = (
                    f"Verse numbering gap in book {number}, "
                    f"chapter {raw.chapter}: {previous_verse} -> {raw.verse}"
                )
        cleaned.append(
            CleanedVerse(
                number, raw.chapter, raw.verse, result.text, result.dropped_blocks, warning
            )
        )
    return cleaned


def _validate_and_group(cleaned: list[CleanedVerse]) -> list[OutputBook]:
    by_book: dict[int, dict[int, list[OutputVerse]]] = defaultdict(lambda: defaultdict(list))
    chapters_present: dict[int, set[int]] = defaultdict(set)
    for item in cleaned:
        chapters_present[item.book].add(item.chapter)
        if item.text:
            by_book[item.book][item.chapter].append(OutputVerse(item.verse, item.text))

    mismatches = []
    for number, chapters in sorted(chapters_present.items()):
        expected = chapter_count(number)
        if len(chapters) != expected or max(chapters) > expected:
            mismatches.append(f"book {number}: {len(chapters)} chapters, expected {expected}")
    if mismatches:
        raise ConversionError("Chapter count mismatch: " + "; ".join(mismatches))

    return [
        OutputBook(
            number,
            [
                OutputChapter(chapter, by_book[number][chapter])
                for chapter in sorted(by_book[number])
            ],
        )
        for number in sorted(by_book)
    ]


def _clean_description(description: str) -> str:
    plain = html.unescape(re.sub(r"<[^>]*>", " ", description))
    return re.sub(r"\s+", " ", plain).strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
