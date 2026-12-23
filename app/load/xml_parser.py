from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class VerseRecord:
    testament: str  # "Old" | "New"
    book_number: int
    chapter: int
    verse: int
    text: str


def parse_bible_xml(path: str | Path) -> list[VerseRecord]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Plik nie istnieje: {p}")
    if p.stat().st_size == 0:
        raise ValueError("Plik jest pusty")

    try:
        root = ET.parse(p).getroot()
    except ET.ParseError as e:
        raise ValueError(f"Plik nie jest poprawnym XML: {e}") from e

    if root.tag != "bible":
        raise ValueError("Oczekiwano elementu głównego <bible>")

    try:
        verses = _parse_root(root)
    except (KeyError, TypeError) as e:
        raise ValueError(f"Niepoprawna struktura XML: {e}") from e
    if not verses:
        raise ValueError("Brak wersetów w pliku XML")
    return verses


def _parse_root(root: ET.Element) -> list[VerseRecord]:
    verses: list[VerseRecord] = []
    for testament_el in root.findall("testament"):
        testament = testament_el.attrib["name"]
        if testament not in {"Old", "New"}:
            raise ValueError(f"Nieznany testament: {testament!r}")
        for book_el in testament_el.findall("book"):
            book_number = int(book_el.attrib["number"])
            for chapter_el in book_el.findall("chapter"):
                chapter = int(chapter_el.attrib["number"])
                for verse_el in chapter_el.findall("verse"):
                    verse = int(verse_el.attrib["number"])
                    text = (verse_el.text or "").strip()
                    verses.append(VerseRecord(testament, book_number, chapter, verse, text))
    return verses
