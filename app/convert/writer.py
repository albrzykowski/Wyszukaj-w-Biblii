"""Write converted books in the exact Beblia XML byte conventions (CR-18)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape


@dataclass(frozen=True, slots=True)
class OutputVerse:
    number: int
    text: str


@dataclass(frozen=True, slots=True)
class OutputChapter:
    number: int
    verses: list[OutputVerse]


@dataclass(frozen=True, slots=True)
class OutputBook:
    number: int
    chapters: list[OutputChapter]


def _attr(value: str) -> str:
    return '"' + escape(value, {'"': "&quot;"}) + '"'


def write_bible_xml(
    path: str | Path,
    *,
    language: str,
    status: str,
    books: list[OutputBook],
) -> None:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<bible language={_attr(language)} status={_attr(status)} link=\"\">",
    ]
    for testament, first, last in (("Old", 1, 40), ("New", 40, 67)):
        group = [b for b in books if first <= b.number < last]
        if not group:
            continue
        lines.append(f'\t<testament name="{testament}">')
        for book in group:
            lines.append(f'\t\t<book number="{book.number}">')
            for chapter in book.chapters:
                lines.append(f'\t\t\t<chapter number="{chapter.number}">')
                for verse in chapter.verses:
                    lines.append(
                        f'\t\t\t\t<verse number="{verse.number}">{escape(verse.text)}</verse>'
                    )
                lines.append("\t\t\t</chapter>")
            lines.append("\t\t</book>")
        lines.append("\t</testament>")
    lines.append("</bible>")
    content = "\ufeff" + "\r\n".join(lines) + "\r\n"
    Path(path).write_bytes(content.encode("utf-8"))
