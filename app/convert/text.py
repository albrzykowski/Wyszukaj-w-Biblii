"""Verse text cleanup for MyBible and MySword modules (CR-18).

Unknown markup is fatal rather than silently stripped: unrecognised tags would
pollute the verse text and the search index.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from app.convert.errors import ConversionError

_TAG_RE = re.compile(r"<[^>]*>")
_TAG_NAME_RE = re.compile(r"</?\s*([A-Za-z][A-Za-z0-9]*)\b[^>]*>")

# Explicit allow-list per format; other tags abort conversion.
FORMAT_TAGS: dict[str, frozenset[str]] = {
    "mybible": frozenset({"b", "i", "u", "sup", "span", "br"}),
    "mysword": frozenset({"b", "i", "span", "br"}),
}

# Tags whose content is NOT scripture text and must be dropped together with
# the markup (MySword footnotes/cross-references and module headings).
DROP_TAGS: dict[str, frozenset[str]] = {
    "mybible": frozenset(),
    "mysword": frozenset({"rf", "ts"}),
}


@dataclass(frozen=True, slots=True)
class CleanedText:
    text: str
    dropped_blocks: int = 0


def clean_text(raw: str, fmt: str) -> CleanedText:
    """Return plain verse text plus the number of dropped content blocks."""
    allowed = FORMAT_TAGS[fmt]
    drop = DROP_TAGS[fmt]
    parts: list[str] = []
    cursor = 0
    pos = 0
    dropped = 0

    while True:
        tag = _TAG_RE.search(raw, pos)
        if tag is None:
            if "<" in raw[pos:]:
                raise ConversionError(f"Malformed markup in verse: {raw[:120]!r}")
            parts.append(raw[cursor:])
            break

        match = _TAG_NAME_RE.fullmatch(tag.group(0))
        if match is None:
            raise ConversionError(f"Unknown markup {tag.group(0)!r} in verse: {raw[:120]!r}")
        name = match.group(1).lower()
        closing = tag.group(0).lstrip("<").startswith("/")

        parts.append(raw[cursor : tag.start()])

        if name in drop:
            if closing:
                raise ConversionError(
                    f"Unmatched closing tag {tag.group(0)!r} in verse: {raw[:120]!r}"
                )
            # MySword closes with a case-flipped tag (<RF>...<Rf>); XML-style
            # closing tags (</RF>) are accepted too.
            end = re.search(rf"</?\s*{match.group(1)}\s*>", raw[tag.end() :], re.IGNORECASE)
            if end is None:
                raise ConversionError(
                    f"Unclosed tag {tag.group(0)!r} in verse: {raw[:120]!r}"
                )
            dropped += 1
            pos = tag.end() + end.end()
            cursor = pos
            continue

        if name not in allowed:
            raise ConversionError(f"Unknown tag {tag.group(0)!r} in verse: {raw[:120]!r}")
        if name == "br":
            parts.append(" ")
        cursor = tag.end()
        pos = tag.end()

    plain = html.unescape("".join(parts))
    return CleanedText(re.sub(r"\s+", " ", plain).strip(), dropped)
