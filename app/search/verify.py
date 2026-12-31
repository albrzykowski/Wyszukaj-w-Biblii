"""CR-21/CR-23: backend verification — the mode rule decides the final hit set.

Recall (repository match_text filter) is only a superset; this module
applies the mode's rule and returns the underline ranges (all occurrences
of the matched fragment). Two modes (CR-23): `exact` (literal word-bounded
substring on `text` or `text_ascii`) and `forms` (adjacent lemma sequence
on `text_lemma`).
"""

from __future__ import annotations

import re

from app.search.match_mode import MatchSpec

WORD_RE = re.compile(r"\w+")


def _is_word_char(index: int, text: str) -> bool:
    return 0 <= index < len(text) and text[index].isalnum()


def find_literal(haystack: str, needle: str) -> list[tuple[int, int]]:
    """All word-bounded occurrences of `needle` in `haystack` (exact mode)."""
    spans: list[tuple[int, int]] = []
    start = 0
    while needle and (i := haystack.find(needle, start)) >= 0:
        end = i + len(needle)
        if not _is_word_char(i - 1, haystack) and not _is_word_char(end, haystack):
            spans.append((i, end))
        start = i + 1
    return spans


def _verify_exact(
    text: str, text_ascii: str, spec: MatchSpec, *, ignore_case: bool
) -> list[tuple[int, int]]:
    hay = text_ascii if spec.field == "text_ascii" else text
    needle = spec.needle
    if ignore_case:
        hay, needle = hay.lower(), needle.lower()
    return find_literal(hay, needle)


def _verify_forms(text: str, text_lemma: str, spec: MatchSpec) -> list[tuple[int, int]]:
    spans = find_token_sequence(text_lemma, spec.tokens)
    surface = _surface_token_spans(text)
    if len(surface) != len(WORD_RE.findall(text_lemma)):
        return []
    return [(surface[i][0], surface[j - 1][1]) for i, j in spans]


def find_token_sequence(haystack: str, tokens: list[str]) -> list[tuple[int, int]]:
    """Token-index spans where `tokens` occur adjacently (forms mode).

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
    spec: MatchSpec,
    ignore_case: bool,
) -> list[tuple[int, int]]:
    """Char spans in `text` where the mode rule matches; empty = no hit.

    exact: char spans of every word-bounded occurrence (on `text`, or on
    `text_ascii` with the ignore_diacritics option — offsets map 1:1 onto
    text because fold preserves length, guarded at load).
    forms: char spans of the matched token run, mapped onto surface tokens
    by position (CR-12 pairing); when surface and lemma token counts
    disagree the mapping is unreliable, so spans are skipped (the verse
    still counts as a hit — verification ran in lemma space).
    """
    if spec.mode == "exact":
        return _verify_exact(text, text_ascii, spec, ignore_case=ignore_case)
    if spec.mode == "forms":
        return _verify_forms(text, text_lemma, spec)
    raise ValueError(f"unknown match mode: {spec.mode}")
    raise ValueError(f"unknown match mode: {spec.mode}")
