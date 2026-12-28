"""CR-23: two hard match modes — mode table and query transformation.

`match` has NO default (Z-S-6 analog): the API layer rejects missing or
unknown values with HTTP 400. Two modes only:
- `exact` — literal query on `text` (or folded on `text_ascii` with the
  `ignore_diacritics` option); case significant unless `ignore_case`;
- `forms` — lemmatized query on `text_lemma`, always case-insensitive.

Options are exclusive to `exact`; `forms_ascii` was removed (CR-23) — the
lemmatizer does not know un-diacritic-ed inflected forms, so the mode lied.
Verification (verify.py) makes the final call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.load.ascii_fold import fold
from app.load.store import TEXT, TEXT_ASCII, TEXT_LEMMA

MODES = ("exact", "forms")
WORD_RE = re.compile(r"\w+")


@dataclass(frozen=True, slots=True)
class MatchSpec:
    mode: str
    # Payload field the mode matches on (recall filter + verification).
    field: str
    # Literal string to find with word boundaries (exact mode).
    needle: str
    # Token sequence for recall (match_text) and forms verification.
    tokens: list[str]


def transform_query(
    mode: str,
    query: str,
    lemma_query: str,
    *,
    ignore_case: bool = False,
    ignore_diacritics: bool = False,
) -> MatchSpec:
    """Build the MatchSpec from the raw query and its lemmatized form.

    `query` is used LITERALLY for exact mode (case and punctuation
    significant) — only the ends are trimmed; folding and lowercasing of
    both sides happen in verification (offsets stay valid). `lemma_query`
    must come from the same lemmatizer as the loader uses (W-4).
    """
    if mode == "exact":
        if ignore_diacritics:
            # CR-23: both sides folded; verification compares on text_ascii.
            needle = fold(query.strip())
            return MatchSpec(mode, TEXT_ASCII, needle, _words(needle))
        return MatchSpec(mode, TEXT, query.strip(), _words(query.strip()))
    if mode == "forms":
        return MatchSpec(mode, TEXT_LEMMA, "", _words(lemma_query))
    raise ValueError(f"unknown match mode: {mode}")


def _words(text: str) -> list[str]:
    return WORD_RE.findall(text)
