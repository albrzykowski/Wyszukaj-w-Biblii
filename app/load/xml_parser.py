from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class VerseRecord:
    testament: str
    book_number: int
    chapter: int
    verse: int
    text: str


def parse_bible_xml(path: str | Path) -> list[VerseRecord]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")
    if p.stat().st_size == 0:
        raise ValueError("File is empty")
    root = _parse_root_element(p)
    if root.tag != "bible":
        raise ValueError("Expected root element <bible>")
    return _validated_verses(root)


def _parse_root_element(path: Path) -> ET.Element:
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as e:
        raise ValueError(f"File is not valid XML: {e}") from e


def _validated_verses(root: ET.Element) -> list[VerseRecord]:
    try:
        verses = _parse_root(root)
    except (KeyError, TypeError) as e:
        raise ValueError(f"Invalid XML structure: {e}") from e
    if not verses:
        raise ValueError("No verses found in XML file")
    return verses


def _testament_name(testament_el: ET.Element) -> str:
    testament = testament_el.attrib["name"]
    if testament not in {"Old", "New"}:
        raise ValueError(f"Unknown testament: {testament!r}")
    return testament


def _parse_root(root: ET.Element) -> list[VerseRecord]:
    verses: list[VerseRecord] = []
    for testament_el in root.findall("testament"):
        testament = _testament_name(testament_el)
        for book_el in testament_el.findall("book"):
            book_number = int(book_el.attrib["number"])
            for chapter_el in book_el.findall("chapter"):
                chapter = int(chapter_el.attrib["number"])
                for verse_el in chapter_el.findall("verse"):
                    verse = int(verse_el.attrib["number"])
                    text = (verse_el.text or "").strip()
                    verses.append(VerseRecord(testament, book_number, chapter, verse, text))
    return verses
