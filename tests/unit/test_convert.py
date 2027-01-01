import hashlib

import pytest

from app.convert.convert import convert_module, map_books
from app.convert.errors import ConversionError
from app.convert.reader import ModuleData, RawVerse
from tests.convert_fixtures import make_mybible_module, make_mysword_module


def test_cr18_mysword_mapping_direct_and_rejects_deuterocanon() -> None:
    # Given
    data = ModuleData(
        "mysword", "", [RawVerse(31, 1, 1, "a"), RawVerse(67, 1, 1, "b")], {}
    )
    # When
    result = map_books(data)
    # Then
    assert result.source_to_number == {31: 31}
    assert result.rejected == ["67"]
    assert result.rejected_sources == frozenset({67})


def test_cr18_mybible_name_mapping_and_deuterocanon() -> None:
    # Given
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
    # When
    result = map_books(data)
    # Then
    assert result.source_to_number == {10: 1, 310: 31, 620: 62}
    assert result.rejected == ["680 (3 Mach / Trzecia Księga Machabejska)"]
    assert result.rejected_sources == frozenset({680})


def test_cr18_mybible_duplicate_canonical_mapping_aborts() -> None:
    # Given
    data = ModuleData(
        "mybible", "", [], {10: ("Rdz", "Księga Rodzaju"), 20: ("Rdz", "Księga Rodzaju")}
    )
    # When / Then
    with pytest.raises(ConversionError, match="Duplicate book mapping"):
        map_books(data)


def test_cr18_mybible_unknown_name_aborts_with_list() -> None:
    # Given
    data = ModuleData("mybible", "", [], {10: ("??", "Nieznana Księga")})
    # When / Then
    with pytest.raises(ConversionError, match="Nieznana Księga"):
        map_books(data)


def test_cr18_convert_mysword_end_to_end(tmp_path) -> None:
    # Given
    src = make_mysword_module(
        tmp_path / "input.mybible",
        [
            (67, 1, 1, "apokryf"),
            (31, 1, 1, "<TS>Tytuł<Ts>Na <RF q=*>odsyłacz<Rf>polu &amp; <b>końcu</b>."),
        ],
        description="Biblia <br/>Testowa",
    )
    dst = tmp_path / "out.xml"
    # When
    report = convert_module(src, dst)

    # Then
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
    assert '<verse number="1">Na polu &amp; końcu.</verse>' in content
    assert "odsyłacz" not in content
    assert "Tytuł" not in content
    assert "apokryf" not in content


def test_cr18_convert_mybible_end_to_end(tmp_path) -> None:
    # Given
    src = make_mybible_module(
        tmp_path / "input.mybible",
        [(310, 1, 1, "<i>Ziemia</i> &lt; &amp; <sup>1</sup> <br/>  jest")],
        [(310, "Ob", "Abdiasz"), (680, "3 Mach", "Trzecia Księga Machabejska")],
        description="MyBible Test",
    )
    dst = tmp_path / "out.xml"
    # When
    report = convert_module(src, dst)
    # Then
    assert report.books == 1
    assert report.rejected_books == ["680 (3 Mach / Trzecia Księga Machabejska)"]
    assert (
        '<verse number="1">Ziemia &lt; &amp; 1 jest</verse>'
        in dst.read_text(encoding="utf-8-sig")
    )


def test_cr18_verse_zero_and_missing_chapter_abort(tmp_path) -> None:
    # Given
    src = make_mysword_module(tmp_path / "v0.mybible", [(31, 1, 0, "tytuł")])
    # When / Then
    with pytest.raises(ConversionError, match="Verse number 0"):
        convert_module(src, tmp_path / "out.xml")

    # Given
    # Missing chapter in the middle of a book is data corruption -> abort.
    src = make_mysword_module(tmp_path / "gap.mybible", [(43, 1, 1, "a"), (43, 3, 1, "c")])
    # When / Then
    with pytest.raises(ConversionError, match=r"missing chapters \[2\]"):
        convert_module(src, tmp_path / "out.xml")

    # Given
    src = make_mysword_module(tmp_path / "c0.mybible", [(31, 0, 1, "tytuł"), (31, 1, 1, "a")])
    # When / Then
    with pytest.raises(ConversionError, match="Chapter number 0"):
        convert_module(src, tmp_path / "out.xml")


def test_cr18_chapter_count_mismatch_is_warning(tmp_path) -> None:
    # Given
    # NBG-style versification: Joel with 4 chapters (books.py expects 3).
    src = make_mysword_module(
        tmp_path / "jl.mybible",
        [(29, c, 1, f"w{c}") for c in (1, 2, 3, 4)],
    )
    # When
    report = convert_module(src, tmp_path / "out.xml")
    # Then
    assert report.chapters == 4
    assert report.warnings == ["Book 29: 4 chapters, expected 3 (different versification)"]


def test_cr18_empty_chapter_keeps_its_place(tmp_path) -> None:
    # Given
    # Mirror of the corpus precedent: Ml 4 empty in SNP 2018.
    src = make_mysword_module(
        tmp_path / "ml.mybible",
        [(39, 1, 1, "a"), (39, 2, 1, "b"), (39, 3, 1, "c"), (39, 4, 1, "<CM>")],
    )
    # When
    report = convert_module(src, tmp_path / "out.xml")
    # Then
    assert report.chapters == 4
    assert report.verses == 3
    assert report.warnings == ["Empty verse skipped: book 39, 4,1"]
    content = (tmp_path / "out.xml").read_bytes().decode("utf-8-sig")
    assert '<chapter number="4">\r\n\t\t\t</chapter>' in content


def test_cr18_marker_deduplication(tmp_path) -> None:
    # Given
    src = make_mysword_module(
        tmp_path / "bw.mybible",
        [
            # single-chapter books (Ab, Flm, 2 J, 3 J) avoid versification warnings
            # exact double with separator -> collapsed
            (31, 1, 1, "Pokój <CM> Pokój <CM>"),
            # exact double without separator -> collapsed
            (57, 1, 1, "<CM>abab"),
            # marker but NOT a double -> kept as-is
            (63, 1, 1, "a <CM> b"),
            # marker only -> empty verse warning
            (64, 1, 1, "<CM> "),
        ],
    )
    # When
    report = convert_module(src, tmp_path / "out.xml")
    # Then
    assert report.stripped_markers == 5
    assert report.deduplicated == 2
    assert report.books == 4
    assert report.chapters == 4
    assert report.verses == 3
    assert report.warnings == ["Empty verse skipped: book 64, 1,1"]
    content = (tmp_path / "out.xml").read_bytes().decode("utf-8-sig")
    assert '<verse number="1">Pokój</verse>' in content
    assert '<verse number="1">ab</verse>' in content
    assert '<verse number="1">a b</verse>' in content
    # book 64 has only an empty verse: empty book element keeps the structure
    assert (
        '\t\t<book number="64">\r\n'
        '\t\t\t<chapter number="1">\r\n'
        '\t\t\t</chapter>\r\n'
        '\t\t</book>\r\n' in content
    )


def test_cr18_no_dedup_without_marker(tmp_path) -> None:
    # Given
    src = make_mysword_module(tmp_path / "dup.mybible", [(31, 1, 1, "abab")])
    # When
    report = convert_module(src, tmp_path / "out.xml")
    # Then
    assert report.deduplicated == 0
    assert "<verse number=\"1\">abab</verse>" in (tmp_path / "out.xml").read_text(
        encoding="utf-8-sig"
    )


def test_cr18_literal_brackets_survive_conversion(tmp_path) -> None:
    # Given
    src = make_mysword_module(
        tmp_path / "bwp.mybible",
        [(66, 16, 15, "<Oto przychodzę jak złodziej: czuwaj>. Amen.")],
    )
    # When
    convert_module(src, tmp_path / "out.xml")
    # Then
    content = (tmp_path / "out.xml").read_text(encoding="utf-8-sig")
    assert "&lt;Oto przychodzę jak złodziej: czuwaj&gt;. Amen." in content


def test_cr18_warnings_do_not_stop_conversion(tmp_path) -> None:
    # Given
    src = make_mysword_module(
        tmp_path / "warn.mybible",
        [(31, 1, 1, "a"), (31, 1, 3, "c"), (31, 1, 4, "<RF q=*>foot<Rf>")],
    )
    # When
    report = convert_module(src, tmp_path / "out.xml")
    # Then
    assert report.verses == 2
    assert len(report.warnings) == 2
    assert any("gap" in w for w in report.warnings)
    assert any("Empty verse" in w for w in report.warnings)
