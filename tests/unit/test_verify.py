"""CR-21/CR-23 unit tests: backend verification (Tabela 2, krok 2).
CR-30: boolean tree evaluation (AND/OR/NOT, quotes as literal).
CR-35: neutral vocabulary only — no words tied to the Bible/faith."""

from __future__ import annotations

import pytest

from app.search.match_mode import MatchSpec, transform_query, transform_query_tree
from app.search.query_lang import parse_query
from app.search.verify import find_literal, find_token_sequence, verify


def spec(mode: str, query: str, lemma: str = "", **opts) -> MatchSpec:
    return transform_query(mode, query, lemma, **opts)


def tree_spec(mode: str, query: str, lemmatize=None, **opts) -> MatchSpec:
    return transform_query_tree(
        mode, parse_query(query), lemmatize=lemmatize, **opts
    )


def test_exact_word_bounded_substring() -> None:
    # Wzorcowy 1 (CR-21): word-bounded literal match, not other word forms.
    # Given
    text = "Zaorano ziemię wiosną."
    # When / Then
    assert verify(
        text=text,
        text_ascii="Zaorano ziemie wiosna.",
        text_lemma=text.lower(),
        spec=spec("exact", "ziemię"),
        ignore_case=False,
    ) == (True, [(8, 14)])
    # a different word form ("ziemi") is NOT hit by exact query "ziemię"
    assert (
        verify(
            text="ziemi w nocy",
            text_ascii="ziemi w nocy",
            text_lemma="ziemi w nocy",
            spec=spec("exact", "ziemię"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_exact_literal_punctuation_and_case() -> None:
    # Wzorcowy 2: comma between words BREAKS the literal phrase.
    # Given
    text = "Ziemia, jałowa"
    # When / Then
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text.lower(),
            spec=spec("exact", "Ziemia jałowa"),
            ignore_case=False,
        )
        == (False, [])
    )
    # Wzorcowy 3: exclamation is literal.
    assert verify(
        text="Żubra!",
        text_ascii="Zubra!",
        text_lemma="żubra!",
        spec=spec("exact", "Żubra!"),
        ignore_case=False,
    ) == (True, [(0, 6)])
    # word boundary: "ziemia" does not match inside "ziemię"
    text = "pełna ziemię"
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text,
            spec=spec("exact", "ziemia"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_exact_multiple_occurrences_all_spanned() -> None:
    # Given
    text = "ziemię i znów ziemię"
    # When / Then
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma=text,
        spec=spec("exact", "ziemię"),
        ignore_case=False,
    ) == (True, [(0, 6), (14, 20)])


def test_exact_ignore_case() -> None:
    # Wzorcowy 5: case-insensitive on both sides.
    # Given / When / Then
    assert verify(
        text="Żywa ziemia",
        text_ascii="Zywa ziemia",
        text_lemma="żywa ziemia",
        spec=spec("exact", "ŻYWA ZIEMIA"),
        ignore_case=True,
    ) == (True, [(0, 11)])


def test_exact_ignore_diacritics_maps_offsets_1_to_1_onto_text() -> None:
    # Wzorcowy 6 (CR-23): folding is symmetric; case stays significant.
    # Offsets found in text_ascii map 1:1 onto text (fold keeps length).
    # Given
    text = "pełna ziemię"
    # When / Then
    assert verify(
        text=text,
        text_ascii="pelna ziemie",
        text_lemma=text,
        spec=spec("exact", "ziemie", ignore_diacritics=True),
        ignore_case=False,
    ) == (True, [(6, 12)])
    # A capital Z does NOT match — ignore_diacritics ignores diacritics only.
    assert (
        verify(
            text=text,
            text_ascii="pelna ziemie",
            text_lemma=text,
            spec=spec("exact", "Ziemie", ignore_diacritics=True),
            ignore_case=False,
        )
        == (False, [])
    )


def test_forms_adjacent_lemmas_punctuation_does_not_break() -> None:
    # CR-21 Table 1: "Ziemia, jałowa" DOES match in forms mode.
    # Given / When / Then
    spans = find_token_sequence("ziemia, jałowa", ["Ziemia", "jałowa"])
    assert spans == [(0, 2)]

    # Given
    text = "To ziemia, jałowa leżała"
    # When / Then
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma="to ziemia , jałowa leżała",
        spec=spec("forms", "ziemia jałowa", "ziemia jałowa"),
        ignore_case=False,
    ) == (True, [(3, 17)])


def test_forms_maps_spans_to_surface_tokens() -> None:
    # Wzorcowy 7: lemma sequence matches inflected surface forms.
    # Given
    text = "pełna ziemi"
    # When
    matched, spans = verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny ziemia",
        spec=spec("forms", "ziemi", "ziemia"),
        ignore_case=False,
    )
    # Then
    assert matched is True
    assert spans == [(6, 11)]
    assert text[6:11] == "ziemi"


def test_forms_skips_underlines_when_counts_misalign() -> None:
    # CR-12: pairing is positional; mismatched counts skip spans (the verse
    # is not a hit: the positive leaf did not match).
    # Given / When / Then
    assert (
        verify(
            text="ziemia",
            text_ascii="ziemia",
            text_lemma="pełny ziemia dodatkowy",
            spec=spec("forms", "ziemi", "ziemia"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_find_literal_word_boundaries() -> None:
    # Given / When / Then
    assert find_literal("ziemię", "ziemia") == []
    assert find_literal("ziemia.", "ziemia") == [(0, 6)]
    assert find_literal("", "x") == []
    assert find_literal("abc", "") == []


def test_verify_unknown_mode_raises() -> None:
    # Given
    bogus = MatchSpec("bogus", "text", "q", ["q"])
    # When / Then
    with pytest.raises(ValueError, match="unknown match mode"):
        verify(text="", text_ascii="", text_lemma="", spec=bogus, ignore_case=False)


# ---- CR-30: boolean trees --------------------------------------------------


def _verify_tree(spec: MatchSpec, text: str) -> tuple[bool, list[tuple[int, int]]]:
    return verify(
        text=text,
        text_ascii=text,
        text_lemma=text.lower(),
        spec=spec,
        ignore_case=False,
    )


def test_cr30_and_requires_both_branches_independently() -> None:
    # Given
    spec = tree_spec("exact", "ziemia AND cień")
    text = "ziemia w nocy i cień w dzień"
    # When / Then
    assert _verify_tree(spec, text) == (True, [(0, 6), (16, 20)])
    assert _verify_tree(spec, "ziemia w nocy") == (False, [])
    assert _verify_tree(spec, "cień w dzień") == (False, [])
    # adjacency NOT required between AND branches; spans in tree order
    assert _verify_tree(spec, "cień, bo ziemia") == (True, [(9, 15), (0, 4)])


def test_cr30_or_is_inclusive() -> None:
    # Given
    spec = tree_spec("exact", "ziemia OR cień")
    # When / Then
    assert _verify_tree(spec, "ziemia w nocy")[0] is True
    assert _verify_tree(spec, "cień zapadł")[0] is True
    assert _verify_tree(spec, "ziemia i cień")[0] is True  # both -> hit (not XOR)
    assert _verify_tree(spec, "ani jedno ani drugie") == (False, [])


def test_cr30_or_not_is_classical_disjunction() -> None:
    # p OR NOT q: p or (not q) — rejection ONLY when (not p) and q.
    # Given
    spec = tree_spec("exact", "ziemia OR NOT cień")
    # When / Then
    assert _verify_tree(spec, "ziemia")[0] is True  # p
    assert _verify_tree(spec, "cień")[0] is False  # (not p) and q
    assert _verify_tree(spec, "nic z tego")[0] is True  # (not p) and (not q)
    assert _verify_tree(spec, "ziemia i cień")[0] is True  # p and q
    # a match decided by the NOT branch carries no underlines
    assert _verify_tree(spec, "nic z tego") == (True, [])


def test_cr30_and_not_excludes() -> None:
    # Given
    spec = tree_spec("exact", "ziemia AND NOT cień")
    # When / Then
    assert _verify_tree(spec, "ziemia w nocy") == (True, [(0, 6)])
    assert _verify_tree(spec, "ziemia i cień") == (False, [])
    assert _verify_tree(spec, "cień") == (False, [])


def test_cr30_precedence_in_verification() -> None:
    # a AND b OR c == (a AND b) OR c
    # Given
    spec = tree_spec("exact", "a AND b OR c")
    # When / Then
    assert _verify_tree(spec, "a b")[0] is True
    assert _verify_tree(spec, "c")[0] is True
    assert _verify_tree(spec, "a c")[0] is True  # via c, a alone is not enough
    assert _verify_tree(spec, "a") == (False, [])
    assert _verify_tree(spec, "b") == (False, [])


def test_cr30_negated_leaf_contributes_no_underlines() -> None:
    # Given
    spec = tree_spec("exact", "ziemia AND NOT cień")
    # When
    matched, spans = _verify_tree(spec, "ziemia bez cienia")
    # Then
    assert matched is True
    assert spans == [(0, 6)]


def test_cr30_forms_mode_boolean() -> None:
    # forms: lemma sequences per leaf; AND = independent presence.
    # Given
    spec = tree_spec("forms", "ziemia AND cień")
    text = "pełna ziemi i cienia"
    # When
    matched, spans = verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny ziemia i cień",
        spec=spec,
        ignore_case=False,
    )
    # Then
    assert matched is True
    assert spans == [(6, 11), (14, 20)]


def test_cr30_quoted_operators_are_literal_words() -> None:
    # Given
    spec = tree_spec("exact", '"AND" OR ziemia')
    # When / Then
    assert _verify_tree(spec, "poznaj AND")[0] is True
    assert _verify_tree(spec, "ziemia")[0] is True
    assert _verify_tree(spec, "nic") == (False, [])
