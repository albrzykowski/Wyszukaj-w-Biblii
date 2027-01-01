"""CR-21/CR-23/CR-30: backend verification — the mode rule decides the final hit set.

Recall (repository filter) is only a superset; this module applies the
mode's rule and returns the underline ranges. CR-30: the MatchSpec tree
is evaluated per verse — a phrase leaf = adjacent sequence, AND = every
branch present, OR = (inclusive) any branch, NOT = absence. The result
is `(matched, spans)`: spans cover the matched POSITIVE terms (empty for
a pure-negation match, e.g. `a OR NOT b` decided by the NOT branch).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.search.match_mode import MatchAnd, MatchNode, MatchOr, MatchSpec, MatchTerm, spec_tree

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


@dataclass(frozen=True, slots=True)
class _Ctx:
    text: str
    text_ascii: str
    text_lemma: str
    spec: MatchSpec
    ignore_case: bool


def verify(
    *,
    text: str,
    text_ascii: str,
    text_lemma: str,
    spec: MatchSpec,
    ignore_case: bool,
) -> tuple[bool, list[tuple[int, int]]]:
    """Evaluate the match tree against one verse; `(matched, spans)`.

    exact: char spans of every word-bounded occurrence (on `text`, or on
    `text_ascii` with the ignore_diacritics option — offsets map 1:1 onto
    text because fold preserves length, guarded at load).
    forms: char spans of the matched token run, mapped onto surface tokens
    by position (CR-12 pairing); when surface and lemma token counts
    disagree the mapping is unreliable, so spans are skipped (the verse
    still counts as a hit — verification ran in lemma space).
    """
    ctx = _Ctx(text, text_ascii, text_lemma, spec, ignore_case)
    return _eval(spec_tree(spec), ctx)


def _eval(node: MatchNode, ctx: _Ctx) -> tuple[bool, list[tuple[int, int]]]:
    if isinstance(node, MatchTerm):
        return _eval_term(node, ctx)
    if isinstance(node, MatchAnd):
        return _eval_and(node, ctx)
    return _eval_or(node, ctx)


def _eval_term(node: MatchTerm, ctx: _Ctx) -> tuple[bool, list[tuple[int, int]]]:
    spans = _term_spans(node, ctx)
    if node.negated:
        return not spans, []  # a negated leaf contributes no underlines
    return bool(spans), spans


def _eval_and(node: MatchAnd, ctx: _Ctx) -> tuple[bool, list[tuple[int, int]]]:
    spans: list[tuple[int, int]] = []
    for child in node.children:
        ok, child_spans = _eval(child, ctx)
        if not ok:
            return False, []
        spans.extend(child_spans)
    return True, spans


def _eval_or(node: MatchOr, ctx: _Ctx) -> tuple[bool, list[tuple[int, int]]]:
    for child in node.children:  # inclusive OR: first matching branch wins
        ok, child_spans = _eval(child, ctx)
        if ok:
            return True, child_spans
    return False, []


def _term_spans(term: MatchTerm, ctx: _Ctx) -> list[tuple[int, int]]:
    if ctx.spec.mode == "exact":
        hay = ctx.text_ascii if ctx.spec.field == "text_ascii" else ctx.text
        needle = term.needle
        if ctx.ignore_case:
            hay, needle = hay.lower(), needle.lower()
        return find_literal(hay, needle)
    if ctx.spec.mode == "forms":
        return _forms_spans(ctx.text, ctx.text_lemma, term.words)
    raise ValueError(f"unknown match mode: {ctx.spec.mode}")


def _forms_spans(
    text: str, text_lemma: str, tokens: list[str]
) -> list[tuple[int, int]]:
    spans = find_token_sequence(text_lemma, tokens)
    surface = _surface_token_spans(text)
    if len(surface) != len(WORD_RE.findall(text_lemma)):
        return []
    return [(surface[i][0], surface[j - 1][1]) for i, j in spans]
