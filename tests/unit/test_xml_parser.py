from pathlib import Path

import pytest

from app.load.xml_parser import VerseRecord, parse_bible_xml


def test_parse_bible_xml_returns_verse_records(fixtures_dir: Path) -> None:
    # Given
    # When
    verses = parse_bible_xml(fixtures_dir / "bible_small.xml")
    # Then
    assert verses == [
        VerseRecord("Old", 1, 1, 1, "Ziemia była pełna życia."),
        VerseRecord("Old", 1, 1, 2, "A woda była czysta."),
        VerseRecord("New", 66, 22, 20, "Tak, wrócę pojutrze."),
        VerseRecord("New", 66, 22, 21, "Łąka dla wszystkich."),
    ]


def test_parse_missing_file_raises() -> None:
    # Given / When / Then
    with pytest.raises(FileNotFoundError):
        parse_bible_xml("nope.xml")


def test_parse_empty_file_raises(tmp_path: Path) -> None:
    # Given
    p = tmp_path / "empty.xml"
    p.write_text("", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="empty"):
        parse_bible_xml(p)


def test_parse_non_xml_raises(tmp_path: Path) -> None:
    # Given
    p = tmp_path / "bad.xml"
    p.write_text("not xml", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="XML"):
        parse_bible_xml(p)


def test_parse_wrong_root_raises(tmp_path: Path) -> None:
    # Given
    p = tmp_path / "bad.xml"
    p.write_text("<root></root>", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="bible"):
        parse_bible_xml(p)
