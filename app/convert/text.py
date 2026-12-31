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


class _VerseScanner:
    def __init__(self, raw: str, fmt: str) -> None:
        self.raw = raw
        self.allowed = FORMAT_TAGS[fmt]
        self.drop = DROP_TAGS[fmt]
        self.markers = MARKER_TAGS[fmt]
        self.parts: list[str] = []
        self.cursor = 0
        self.pos = 0
        self.dropped = 0
        self.stripped = 0

    def run(self) -> CleanedText:
        while (tag := _TAG_RE.search(self.raw, self.pos)) is not None:
            self._step(tag)
        if "<" in self.raw[self.pos :]:
            raise ConversionError(f"Unclosed '<' in verse: {self.raw[:120]!r}")
        self.parts.append(self.raw[self.cursor :])
        plain = html.unescape("".join(self.parts))
        return CleanedText(re.sub(r"\s+", " ", plain).strip(), self.dropped, self.stripped)

    def _step(self, tag: re.Match[str]) -> None:
        match = _TAG_SHAPE_RE.fullmatch(tag.group(0)[1:-1])
        if match is None:
            # Not tag-shaped: literal text, kept as-is (escaped by the writer).
            self.parts.append(self.raw[self.cursor : tag.end()])
            self.cursor = self.pos = tag.end()
            return
        name = match.group("name").lower()
        self.parts.append(self.raw[self.cursor : tag.start()])
        if name in self.drop:
            self._drop_block(tag, name)
            return
        self._keep_tag(tag, name)

    def _drop_block(self, tag: re.Match[str], name: str) -> None:
        if tag.group(0)[1] == "/":
            raise ConversionError(
                f"Unmatched closing tag {tag.group(0)!r} in verse: {self.raw[:120]!r}"
            )
        # MySword closes with a case-flipped tag (<RF>...<Rf>); XML-style
        # closing tags (</RF>) are accepted too.
        end = re.search(rf"</?\s*{name}\s*>", self.raw[tag.end() :], re.IGNORECASE)
        if end is None:
            raise ConversionError(
                f"Unclosed tag {tag.group(0)!r} in verse: {self.raw[:120]!r}"
            )
        self.dropped += 1
        self.cursor = self.pos = tag.end() + end.end()

    def _keep_tag(self, tag: re.Match[str], name: str) -> None:
        if name in self.markers:
            self.stripped += 1
        elif name not in self.allowed:
            raise ConversionError(f"Unknown tag {tag.group(0)!r} in verse: {self.raw[:120]!r}")
        if name in ("br", "ci") or name in self.markers:
            self.parts.append(" ")
        self.cursor = self.pos = tag.end()


def clean_text(raw: str, fmt: str) -> CleanedText:
    """Return plain verse text, dropped content blocks and stripped markers."""
    return _VerseScanner(raw, fmt).run()
