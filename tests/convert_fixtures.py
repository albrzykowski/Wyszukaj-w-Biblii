"""Build tiny deterministic MyBible/MySword SQLite modules for tests (CR-18)."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def make_mysword_module(
    path: Path,
    verses: list[tuple[int, int, int, str]],
    *,
    description: str = "Test MySword Module",
) -> Path:
    con = sqlite3.connect(path)
    try:
        con.execute("CREATE TABLE Details (Title TEXT, Description TEXT, Abbreviation TEXT)")
        con.execute(
            "CREATE TABLE Bible (Book INTEGER, Chapter INTEGER, Verse INTEGER, Scripture TEXT)"
        )
        con.execute("INSERT INTO Details VALUES (?, ?, ?)", ("Title", description, "TST"))
        con.executemany("INSERT INTO Bible VALUES (?, ?, ?, ?)", verses)
        con.commit()
    finally:
        con.close()
    return path


def make_mybible_module(
    path: Path,
    verses: list[tuple[int, int, int, str]],
    books: list[tuple[int, str, str]],
    *,
    description: str = "Test MyBible Module",
) -> Path:
    con = sqlite3.connect(path)
    try:
        con.execute("CREATE TABLE info (name TEXT, value TEXT)")
        con.execute(
            "CREATE TABLE books (book_number INTEGER, short_name TEXT, long_name TEXT)"
        )
        con.execute(
            "CREATE TABLE verses (book_number INTEGER, chapter INTEGER, verse INTEGER, text TEXT)"
        )
        con.execute("INSERT INTO info VALUES ('description', ?)", (description,))
        con.executemany("INSERT INTO books VALUES (?, ?, ?)", books)
        con.executemany("INSERT INTO verses VALUES (?, ?, ?, ?)", verses)
        con.commit()
    finally:
        con.close()
    return path
