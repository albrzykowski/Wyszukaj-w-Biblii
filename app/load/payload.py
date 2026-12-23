from __future__ import annotations

from typing import Any

from app.load.ascii_fold import fold
from app.load.books import get_book

TESTAMENT_MAP = {"Old": "Stary Testament", "New": "Nowy Testament"}


def make_reference(book_abbr: str, chapter: int, verse: int) -> str:
    return f"{book_abbr} {chapter},{verse}"


def build_payload(
    *,
    testament: str,
    book_number: int,
    chapter: int,
    verse: int,
    text: str,
    text_lemma: str,
    doc_hash: str,
    verse_hash_value: str,
) -> dict[str, Any]:
    number, book_name, book_abbr = get_book(book_number)
    return {
        "testament": TESTAMENT_MAP[testament],
        "book_number": number,
        "book_name": book_name,
        "book_abbr": book_abbr,
        "chapter": chapter,
        "verse": verse,
        "reference": make_reference(book_abbr, chapter, verse),
        "text": text,
        "text_lemma": text_lemma,
        "text_ascii": fold(text),
        "doc_hash": doc_hash,
        "verse_hash": verse_hash_value,
    }
