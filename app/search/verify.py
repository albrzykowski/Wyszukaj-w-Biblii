"""CR-21: backend verification — the mode rule decides the final hit set.

Recall (repository match_text filter) is only a superset; this module
applies the mode's rule from CR-21 Table 1 and returns the underline
ranges (all occurrences of the matched fragment).
"""

from __future__ import annotations

import re

from app.search.match_mode import MatchSpec

WORD_RE = re.compile(r"\w+")


def _is_word_char(index: int, text: str) -> bool:
    return 0 <= index < len(text) and text[index].isalnum()


def find_literal(haystack: str, needle: str) -> list[tuple[int, int]]:
    """All word-bounded occurrences of `needle` in `haystack` (exact modes)."""
    if not needle:
        return []
    spans: list[tuple[int, int]] = []
    start = 0
    while True:
        i = haystack.find(needle, start)
        if i < 0:
            return spans
        end = i + len(needle)
        if not _is_word_char(i - 1, haystack) and not _is_word_char(end, haystack):
            spans.append((i, end))
        start = i + 1


def find_token_sequence(haystack: str, tokens: list[str]) -> list[tuple[int, int]]:
    """Token-index spans where `tokens` occur adjacently (forms modes).

    Case-insensitive; punctuation between words does not break the sequence
    (tokens come from a word regex, so it never enters the token list).
    """
    if not tokens:
        return []
    hay = [t.lower() for t in WORD_RE.findall(haystack)]
    needle = [t.lower() for t in tokens]
    n = len(needle)
    return [
        (i, i + n)
        for i in range(len(hay) - n + 1)
        if hay[i : i + n] == needle
    ]


def _surface_token_spans(text: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in WORD_RE.finditer(text)]


def verify(
    *,
    text: str,
    text_ascii: str,
    text_lemma: str,
    text_lemma_ascii: str,
    spec: MatchSpec,
    ignore_case: bool,
) -> list[tuple[int, int]]:
    """Char spans in `text` where the mode rule matches; empty = no hit.

    exact/exact_ascii: char spans of every word-bounded occurrence.
    forms/forms_ascii: char spans of the matched token run, mapped onto
    surface tokens by position (CR-12 pairing); when surface and lemma
    token counts disagree the mapping is unreliable, so spans are skipped
    (the verse still counts as a hit — verification ran in lemma space).
    """
    if spec.mode == "exact":
        hay, needle = text, spec.needle
        if ignore_case:
            hay, needle = hay.lower(), needle.lower()
        return find_literal(hay, needle)
    if spec.mode == "exact_ascii":
        hay = text_ascii if not ignore_case else text_ascii.lower()
        needle = spec.needle if not ignore_case else spec.needle.lower()
        # fold preserves length, so offsets map 1:1 onto text (load-side guard).
        return find_literal(hay, needle)
    if spec.mode in ("forms", "forms_ascii"):
        hay = text_lemma if spec.mode == "forms" else text_lemma_ascii
        spans = find_token_sequence(hay, spec.tokens)
        surface = _surface_token_spans(text)
        if len(surface) != len(WORD_RE.findall(hay)):
            return []
        return [(surface[i][0], surface[j - 1][1]) for i, j in spans]
    raise ValueError(f"unknown match mode: {spec.mode}")


def underlines(
    *,
    text: str,
    spans: list[tuple[int, int]],
    spec: MatchSpec,
) -> list[tuple[int, int, str]]:
    """Underline triples (start, length, style) from verified char spans."""
    style = "full" if spec.mode in ("exact", "exact_ascii") else "dashed"
    return [(start, end - start, style) for start, end in spans if end > start]


__all__ = ["find_literal", "find_token_sequence", "verify", "underlines"]
