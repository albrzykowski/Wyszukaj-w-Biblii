"""CR-21: hard match modes — mode table and query transformation.

`match` has NO default (Z-S-6 analog): the API layer rejects missing or
unknown values with HTTP 400. Verification (verify.py) makes the final
call; this module only derives the transformed query and its payload field.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.load.ascii_fold import fold
from app.load.store import TEXT, TEXT_ASCII, TEXT_LEMMA, TEXT_LEMMA_ASCII

MODES = ("exact", "exact_ascii", "forms", "forms_ascii")
WORD_RE = re.compile(r"\w+")


@dataclass(frozen=True, slots=True)
class MatchSpec:
    mode: str
    # Payload field the mode matches on (recall filter + verification).
    field: str
    # Literal string to find with word boundaries (exact/exact_ascii only).
    needle: str
    # Token sequence to find adjacent (forms/forms_ascii only).
    tokens: list[str]
    # Lemma tokens of the query, for dashed underline tooltips (CR-12).
    query_lemmas: list[str]


def transform_query(
    mode: str, query: str, lemma_query: str
) -> MatchSpec:
    """Build the MatchSpec from the raw query and its lemmatized form.

    `query` is used LITERALLY for exact modes (case and punctuation
    significant); only the ends are trimmed. `lemma_query` must come from
    the same lemmatizer as the loader uses (W-4).
    """
    if mode == "exact":
        needle = query.strip()
        return MatchSpec(mode, TEXT, needle, _words(needle), _words(lemma_query))
    if mode == "exact_ascii":
        needle = fold(query.strip())
        return MatchSpec(mode, TEXT_ASCII, needle, _words(needle), _words(lemma_query))
    if mode == "forms":
        return MatchSpec(mode, TEXT_LEMMA, "", _words(lemma_query), _words(lemma_query))
    if mode == "forms_ascii":
        folded = fold(lemma_query)
        return MatchSpec(mode, TEXT_LEMMA_ASCII, "", _words(folded), _words(lemma_query))
    raise ValueError(f"unknown match mode: {match_mode_error(mode)}")


def match_mode_error(mode: str | None) -> str:
    return f"unknown match mode: {mode}"


def _words(text: str) -> list[str]:
    return WORD_RE.findall(text)
