import sqlite3

import pytest

from app.convert.errors import ConversionError
from app.convert.reader import read_module
from tests.convert_fixtures import make_mybible_module, make_mysword_module


def test_cr18_detects_mysword_schema(tmp_path) -> None:
    # Given
    path = make_mysword_module(
        tmp_path / "m.bbl.mybible", [(31, 1, 1, "text")], description="BG test"
    )
    # When
    data = read_module(path)
    # Then
    assert data.fmt == "mysword"
    assert data.language == "BG test"
    assert [(v.book, v.chapter, v.verse, v.text) for v in data.verses] == [(31, 1, 1, "text")]


def test_cr18_detects_mybible_schema(tmp_path) -> None:
    # Given
    path = make_mybible_module(
        tmp_path / "m.mybible",
        [(310, 1, 1, "text")],
        [(310, "Ob", "Abdiasz")],
        description="MyBible test",
    )
    # When
    data = read_module(path)
    # Then
    assert data.fmt == "mybible"
    assert data.language == "MyBible test"
    assert data.book_names == {310: ("Ob", "Abdiasz")}
    assert [(v.book, v.chapter, v.verse, v.text) for v in data.verses] == [(310, 1, 1, "text")]


def test_cr18_non_sqlite_and_unknown_schema_abort(tmp_path) -> None:
    # Given
    bogus = tmp_path / "bogus.mybible"
    bogus.write_bytes(b"not a sqlite file")
    # When / Then
    with pytest.raises(ConversionError, match=r"Cannot open sqlite|SQLite"):
        read_module(bogus)

    # Given
    empty = tmp_path / "empty.sqlite"
    con = sqlite3.connect(empty)
    con.execute("CREATE TABLE unrelated (x INT)")
    con.commit()
    con.close()
    # When / Then
    with pytest.raises(ConversionError, match="Unrecognised module schema"):
        read_module(empty)


def test_cr18_reader_does_not_modify_source(tmp_path) -> None:
    # Given
    path = make_mysword_module(tmp_path / "m.mybible", [(31, 1, 1, "text")])
    before = path.read_bytes()
    # When
    read_module(path)
    # Then
    assert path.read_bytes() == before
