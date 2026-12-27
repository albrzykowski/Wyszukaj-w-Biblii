"""Query normalization (SPEC-SEARCH W-S-3, D-S-5, ADR-11).

Lowercasing of BM25 tokens is guaranteed by the fastembed tokenizer on
both the index and query side (DECISIONS.md ADR-11); this module only
prepares the query text: lowercasing and diacritic detection. ASCII
folding reuses the single shared `fold` function (D-S-5).
"""

from __future__ import annotations

from app.load.ascii_fold import fold


def normalize_query(text: str) -> str:
    """Lowercase the query (W-S-3 step 1), trimmed."""
    return text.strip().lower()


def has_diacritics(text: str) -> bool:
    """True when the text contains characters `fold` would change.

    Mixed queries with a single diacritic count as diacritic queries
    (W-S-3: the decision is made for the whole query).
    """
    return fold(text) != text
