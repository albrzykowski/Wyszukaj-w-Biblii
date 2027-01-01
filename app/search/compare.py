"""CR-32: verse-by-verse merge of two translations' chapters (pure, deterministic)."""

from __future__ import annotations

from typing import Any


def merge_chapters(
    rows1: list[dict[str, Any]], rows2: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Merge two chapter row lists by verse number, sorted by verse.

    A verse present in only one translation gets None text and a False
    `in` flag (the GUI renders a placeholder for it). No diff markers:
    the texts are shown side by side as they are.
    """
    text1 = {int(row.get("verse", 0)): str(row.get("text", "")) for row in rows1}
    text2 = {int(row.get("verse", 0)): str(row.get("text", "")) for row in rows2}
    return [
        {
            "verse": verse,
            "text1": text1.get(verse),
            "text2": text2.get(verse),
            "in1": verse in text1,
            "in2": verse in text2,
        }
        for verse in sorted(set(text1) | set(text2))
    ]
