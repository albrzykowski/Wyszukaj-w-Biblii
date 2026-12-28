import hashlib

import pytest

from app.convert.convert import convert_module, map_books
from app.convert.errors import ConversionError
from app.convert.reader import ModuleData, RawVerse
from tests.convert_fixtures import make_mybible_module, make_mysword_module


def test_cr18_mysword_mapping_direct_and_rejects_deuterocanon() -> None:
    data = ModuleData(
        "mysword", "", [RawVerse(31, 1, 1, "a"), RawVerse(67, 1, 1, "b")], {}
    )
    result = map_books(data)
    assert result.source_to_number == {31: 31}
    assert result.rejected == ["67"]
    assert result.rejected_sources == frozenset({67})


def test_cr18_mybible_name_mapping_and_deuterocanon() -> None:
    data = ModuleData(
        "mybible",
        "",
        [],
        {
            10: ("Rdz", "Księga Rodzaju"),
            310: ("Ob", "Abdiasz"),
            620: ("1 J", "Pierwszy List św. Jana"),
            680: ("3 Mach", "Trzecia Księga Machabejska"),
        },
    )
    result = map_books(data)
    assert result.source_to_number == {10: 1, 310: 31, 620: 62}
    assert result.rejected == ["680 (3 Mach / Trzecia Księga Machabejska)"]
    assert result.rejected_sources == frozenset({680})


def test_cr18_mybible_duplicate_canonical_mapping_aborts() -> None:
    data = ModuleData(
        "mybible", "", [], {10: ("Rdz", "Księga Rodzaju"), 20: ("Rdz", "Księga Rodzaju")}
    )
    with pytest.raises(ConversionError, match="Duplicate book mapping"):
        map_books(data)


def test_cr18_mybible_unknown_name_aborts_with_list() -> None:
    data = ModuleData("mybible", "", [], {10: ("??", "Nieznana Księga")})
    with pytest.raises(ConversionError, match="Nieznana Księga"):
        map_books(data)


def test_cr18_convert_mysword_end_to_end(tmp_path) -> None:
    src = make_mysword_module(
        tmp_path / "input.mybible",
        [
            (67, 1, 1, "apokryf"),
            (31, 1, 1, "<TS>Tytuł<Ts>Na <RF q=*>odsyłacz<Rf>początku &amp; <b>końcu</b>."),
        ],
        description="Biblia <br/>Testowa",
    )
    dst = tmp_path / "out.xml"
    report = convert_module(src, dst)

    assert report.books == 1
    assert report.chapters == 1
    assert report.verses == 1
    assert report.rejected_books == ["67"]
    assert report.dropped_blocks == 2
    assert report.warnings == []

    content = dst.read_bytes().decode("utf-8-sig")
    assert content.startswith('<?xml version="1.0" encoding="UTF-8"?>\r\n')
    assert 'language="Biblia Testowa"' in content
    assert f"suma SHA-256: {hashlib.sha256(src.read_bytes()).hexdigest()}" in content
    assert '<verse number="1">Na początku &amp; końcu.</verse>' in content
    assert "odsyłacz" not in content
    assert "Tytuł" not in content
    assert "apokryf" not in content


def test_cr18_convert_mybible_end_to_end(tmp_path) -> None:
    src = make_mybible_module(
        tmp_path / "input.mybible",
        [(310, 1, 1, "<i>Bóg</i> &lt; &amp; <sup>1</sup> <br/>  jest")],
        [(310, "Ob", "Abdiasz"), (680, "3 Mach", "Trzecia Księga Machabejska")],
        description="MyBible Test",
    )
    dst = tmp_path / "out.xml"
    report = convert_module(src, dst)
    assert report.books == 1
    assert report.rejected_books == ["680 (3 Mach / Trzecia Księga Machabejska)"]
    assert '<verse number="1">Bóg &lt; &amp; 1 jest</verse>' in dst.read_text(encoding="utf-8-sig")


def test_cr18_verse_zero_and_chapter_mismatch_abort(tmp_path) -> None:
    src = make_mysword_module(tmp_path / "v0.mybible", [(31, 1, 0, "tytuł")])
    with pytest.raises(ConversionError, match="Verse number 0"):
        convert_module(src, tmp_path / "out.xml")

    src = make_mysword_module(tmp_path / "c0.mybible", [(31, 0, 1, "tytuł"), (31, 1, 1, "a")])
    with pytest.raises(ConversionError, match="Chapter number 0"):
        convert_module(src, tmp_path / "out.xml")

    src = make_mysword_module(tmp_path / "bad.mybible", [(31, 1, 1, "a"), (31, 2, 1, "b")])
    with pytest.raises(ConversionError, match="Chapter count mismatch"):
        convert_module(src, tmp_path / "out.xml")


def test_cr18_warnings_do_not_stop_conversion(tmp_path) -> None:
    src = make_mysword_module(
        tmp_path / "warn.mybible",
        [(31, 1, 1, "a"), (31, 1, 3, "c"), (31, 1, 4, "<RF q=*>foot<Rf>")],
    )
    report = convert_module(src, tmp_path / "out.xml")
    assert report.verses == 2
    assert len(report.warnings) == 2
    assert any("gap" in w for w in report.warnings)
    assert any("Empty verse" in w for w in report.warnings)
