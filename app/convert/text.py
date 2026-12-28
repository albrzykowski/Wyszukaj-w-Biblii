"""Verse text cleanup for MyBible and MySword modules (CR-18).

Unknown markup is fatal rather than silently stripped: unrecognised tags would
pollute the verse text and the search index. A `<...>` span that is not shaped
like a tag (ASCII name + optional attributes) is literal text (e.g. the BWP
editorial note in Ap 16:15) and is kept, escaped on output.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from app.convert.errors import ConversionError

_TAG_RE = re.compile(r"<[^>]*>")
# Tag shape: optional closing slash, ASCII-only name, optional attributes
# (name, optionally =value, value possibly quoted), optional trailing slash.
_TAG_SHAPE_RE = re.compile(
    r"/?(?P<name>[A-Za-z][A-Za-z0-9]*)"  # ASCII tag name
    r"(?P<attrs>(?:\s+[A-Za-z_][A-Za-z0-9_:.\-]*(?:=(?:\"[^\"]*\"|'[^']*'|[^ >]*))?)*)"
    r"\s*/?"
)

# Explicit allow-list per format; other well-formed tags abort conversion.
FORMAT_TAGS: dict[str, frozenset[str]] = {
    "mybible": frozenset({"b", "i", "u", "sup", "span", "br"}),
    "mysword": frozenset({"b", "i", "span", "br", "ci"}),
}

# Tags whose content is NOT scripture text and must be dropped together with
# the markup (MySword footnotes/cross-references and module headings).
DROP_TAGS: dict[str, frozenset[str]] = {
    "mybible": frozenset(),
    "mysword": frozenset({"rf", "ts"}),
}

# Layout markers (MySword: <CM> paragraph break, <CL> line break): strip the
# tag, keep the content, count them — verses carrying them may hold the
# module's duplicated-text artifact.
MARKER_TAGS: dict[str, frozenset[str]] = {
    "mybible": frozenset(),
    "mysword": frozenset({"cm", "cl"}),
}


@dataclass(frozen=True, slots=True)
class CleanedText:
    text: str
    dropped_blocks: int = 0
    markers: int = 0


def clean_text(raw: str, fmt: str) -> CleanedText:
    """Return plain verse text, dropped content blocks and stripped markers."""
    allowed = FORMAT_TAGS[fmt]
    drop = DROP_TAGS[fmt]
    markers = MARKER_TAGS[fmt]
    parts: list[str] = []
    cursor = 0
    pos = 0
    dropped = 0
    stripped = 0

    while True:
        tag = _TAG_RE.search(raw, pos)
        if tag is None:
            if "<" in raw[pos:]:
                raise ConversionError(f"Unclosed '<' in verse: {raw[:120]!r}")
            parts.append(raw[cursor:])
            break

        match = _TAG_SHAPE_RE.fullmatch(tag.group(0)[1:-1])
        if match is None:
            # Not tag-shaped: literal text, kept as-is (escaped by the writer).
            parts.append(raw[cursor : tag.end()])
            cursor = tag.end()
            pos = tag.end()
            continue

        name = match.group("name").lower()
        closing = tag.group(0)[1] == "/"
        parts.append(raw[cursor : tag.start()])

        if name in drop:
            if closing:
                raise ConversionError(
                    f"Unmatched closing tag {tag.group(0)!r} in verse: {raw[:120]!r}"
                )
            # MySword closes with a case-flipped tag (<RF>...<Rf>); XML-style
            # closing tags (</RF>) are accepted too.
            end = re.search(rf"</?\s*{name}\s*>", raw[tag.end() :], re.IGNORECASE)
            if end is None:
                raise ConversionError(
                    f"Unclosed tag {tag.group(0)!r} in verse: {raw[:120]!r}"
                )
            dropped += 1
            pos = tag.end() + end.end()
            cursor = pos
            continue

        if name in markers:
            stripped += 1
        elif name not in allowed:
            raise ConversionError(f"Unknown tag {tag.group(0)!r} in verse: {raw[:120]!r}")
        if name in ("br", "ci") or name in markers:
            parts.append(" ")
        cursor = tag.end()
        pos = tag.end()

    plain = html.unescape("".join(parts))
    return CleanedText(re.sub(r"\s+", " ", plain).strip(), dropped, stripped)
