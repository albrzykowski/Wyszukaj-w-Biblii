"""Read MyBible and MySword SQLite modules without modifying the source file."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from app.convert.errors import ConversionError

MYBIBLE_TABLES = frozenset({"info", "books", "verses"})
MYSWORD_TABLES = frozenset({"Bible", "Details"})


@dataclass(frozen=True, slots=True)
class RawVerse:
    book: int
    chapter: int
    verse: int
    text: str


@dataclass(frozen=True, slots=True)
class ModuleData:
    fmt: str
    language: str
    verses: list[RawVerse]
    # MyBible only: PalmBible+ book number -> (short_name, long_name).
    book_names: dict[int, tuple[str, str]]


def _table_names(con: sqlite3.Connection) -> set[str]:
    return {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _read_by_schema(con: sqlite3.Connection, tables: set[str], name: str) -> ModuleData:
    if tables >= MYSWORD_TABLES:
        return _read_mysword(con)
    if tables >= MYBIBLE_TABLES:
        return _read_mybible(con)
    raise ConversionError(
        f"Unrecognised module schema in {name}: tables {sorted(tables)}; "
        f"expected {sorted(MYSWORD_TABLES)} or {sorted(MYBIBLE_TABLES)}"
    )


def _read_connection(con: sqlite3.Connection, p: Path) -> ModuleData:
    try:
        con.row_factory = sqlite3.Row
        return _read_by_schema(con, _table_names(con), p.name)
    except sqlite3.Error as e:
        raise ConversionError(f"Invalid SQLite module {p}: {e}") from e
    finally:
        con.close()


def read_module(path: str | Path) -> ModuleData:
    p = Path(path)
    if not p.is_file():
        raise ConversionError(f"Input file not found: {p}")
    return _read_connection(_connect(p), p)


def _connect(path: Path) -> sqlite3.Connection:
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.Error as e:
        raise ConversionError(f"Cannot open SQLite module {path}: {e}") from e


def _read_mysword(con: sqlite3.Connection) -> ModuleData:
    row = con.execute("SELECT Description FROM Details LIMIT 1").fetchone()
    language = str(row[0] or "") if row else ""
    rows = con.execute(
        "SELECT Book, Chapter, Verse, Scripture FROM Bible ORDER BY Book, Chapter, Verse"
    ).fetchall()
    verses = [_raw(row["Book"], row["Chapter"], row["Verse"], row["Scripture"]) for row in rows]
    return ModuleData("mysword", language, verses, {})


def _read_mybible(con: sqlite3.Connection) -> ModuleData:
    info = {row["name"]: row["value"] for row in con.execute("SELECT name, value FROM info")}
    language = str(info.get("description") or "")
    book_names: dict[int, tuple[str, str]] = {}
    for row in con.execute("SELECT * FROM books"):
        keys = row.keys()
        short = str(row["short_name"] or "") if "short_name" in keys else ""
        long = str(row["long_name"] or "") if "long_name" in keys else ""
        book_names[int(row["book_number"])] = (short, long)
    rows = con.execute(
        "SELECT book_number, chapter, verse, text FROM verses "
        "ORDER BY book_number, chapter, verse"
    ).fetchall()
    verses = [
        _raw(row["book_number"], row["chapter"], row["verse"], row["text"]) for row in rows
    ]
    return ModuleData("mybible", language, verses, book_names)


def _raw(book: object, chapter: object, verse: object, text: object) -> RawVerse:
    try:
        return RawVerse(int(book), int(chapter), int(verse), str(text or ""))
    except (TypeError, ValueError) as e:
        raise ConversionError(f"Invalid verse coordinates: {book!r}, {chapter!r}, {verse!r}") from e
