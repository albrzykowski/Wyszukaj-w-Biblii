"""CR-23: two hard match modes — mode table and query transformation.

CR-30: queries may be boolean trees (AND/OR/NOT, quotes as literal);
`transform_query_tree` prepares a parsed tree per mode, while
`transform_query` keeps the single-phrase path (no operators) unchanged.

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
from collections.abc import Callable
from dataclasses import dataclass

from app.load.ascii_fold import fold
from app.load.store import TEXT, TEXT_ASCII, TEXT_LEMMA
from app.search.query_lang import And, Node, Term

MODES = ("exact", "forms")
WORD_RE = re.compile(r"\w+")


@dataclass(frozen=True, slots=True)
class MatchTerm:
    """Prepared leaf: mode-specific needle/words for one raw Term (CR-30)."""

    needle: str  # exact: literal (folded with ignore_diacritics); forms: ""
    words: list[str]  # recall/verification words (exact: of needle; forms: lemmas)
    negated: bool


@dataclass(frozen=True, slots=True)
class MatchAnd:
    children: tuple[MatchNode, ...]


@dataclass(frozen=True, slots=True)
class MatchOr:
    children: tuple[MatchNode, ...]


MatchNode = MatchTerm | MatchAnd | MatchOr


@dataclass(frozen=True, slots=True)
class MatchSpec:
    mode: str
    # Payload field the mode matches on (recall filter + verification).
    field: str
    # Literal string to find with word boundaries (exact mode); the first
    # positive leaf's needle for operator queries.
    needle: str
    # Token sequence for recall (match_text) and forms verification; for
    # operator queries the flattened words of the POSITIVE leaves.
    tokens: list[str]
    # CR-30: parsed boolean tree of prepared terms; None = single positive
    # phrase (no operators) derived from needle/tokens.
    tree: MatchNode | None = None


def spec_tree(spec: MatchSpec) -> MatchNode:
    """The match tree, deriving the legacy single-phrase shape when absent."""
    if spec.tree is not None:
        return spec.tree
    return MatchTerm(needle=spec.needle, words=list(spec.tokens), negated=False)


def transform_query(
    mode: str,
    query: str,
    lemma_query: str,
    *,
    ignore_case: bool = False,
    ignore_diacritics: bool = False,
) -> MatchSpec:
    """Build the MatchSpec for a single-phrase query (no operators).

    `query` is used LITERALLY for exact mode (case and punctuation
    significant) — only the ends are trimmed; folding and lowercasing of
    both sides happen in verification (offsets stay valid). `lemma_query`
    must come from the same lemmatizer as the loader uses (W-4).
    The tree is a single positive MatchTerm (CR-30 unification: queries
    without operators keep the exact legacy behavior).
    """
    if mode == "exact":
        if ignore_diacritics:
            # CR-23: both sides folded; verification compares on text_ascii.
            needle = fold(query.strip())
            term = MatchTerm(needle, _words(needle), negated=False)
            return MatchSpec(mode, TEXT_ASCII, needle, list(term.words), term)
        term = MatchTerm(query.strip(), _words(query.strip()), negated=False)
        return MatchSpec(mode, TEXT, term.needle, list(term.words), term)
    if mode == "forms":
        term = MatchTerm("", _words(lemma_query), negated=False)
        return MatchSpec(mode, TEXT_LEMMA, "", list(term.words), term)
    raise ValueError(f"unknown match mode: {mode}")


def transform_query_tree(
    mode: str,
    tree: Node,
    *,
    ignore_diacritics: bool = False,
    lemmatize: Callable[[str], str] | None = None,
) -> MatchSpec:
    """Build the MatchSpec from a parsed boolean tree (CR-30).

    Normalization (lowercase, folding, lemmatization) applies to term
    texts ONLY — never to the grammar operators. `lemmatize` (forms mode)
    must be the same lemmatizer as the loader uses (W-4).
    """
    if mode not in MODES:
        raise ValueError(f"unknown match mode: {mode}")
    prepared = _prepare_node(tree, mode, ignore_diacritics=ignore_diacritics, lemmatize=lemmatize)
    positives = _positive_terms(prepared)
    tokens = [word for term in positives for word in term.words]
    needle = next((term.needle for term in positives if term.needle), "")
    return MatchSpec(mode, _field(mode, ignore_diacritics), needle, tokens, prepared)


def _field(mode: str, ignore_diacritics: bool) -> str:
    if mode == "exact":
        return TEXT_ASCII if ignore_diacritics else TEXT
    return TEXT_LEMMA


def _prepare_node(node: Node, mode: str, *, ignore_diacritics: bool, lemmatize) -> MatchNode:
    if isinstance(node, Term):
        return _prepare_term(node, mode, ignore_diacritics=ignore_diacritics, lemmatize=lemmatize)
    children = tuple(
        _prepare_node(child, mode, ignore_diacritics=ignore_diacritics, lemmatize=lemmatize)
        for child in node.children
    )
    return MatchAnd(children) if isinstance(node, And) else MatchOr(children)


def _prepare_term(term: Term, mode: str, *, ignore_diacritics: bool, lemmatize) -> MatchTerm:
    text = term.text
    if mode == "exact":
        needle = fold(text) if ignore_diacritics else text
        return MatchTerm(needle, _words(needle), term.negated)
    # forms: lemmatize the normalized term text (case never matters)
    normalized = text.strip().lower()
    lemma = lemmatize(normalized) if lemmatize is not None else normalized
    return MatchTerm("", _words(lemma), term.negated)


def _positive_terms(node: MatchNode) -> list[MatchTerm]:
    if isinstance(node, MatchTerm):
        return [] if node.negated else [node]
    return [term for child in node.children for term in _positive_terms(child)]


def _words(text: str) -> list[str]:
    return WORD_RE.findall(text)
