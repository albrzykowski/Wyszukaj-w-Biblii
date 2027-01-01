"""CR-21/CR-23 unit tests: backend verification (Tabela 2, krok 2).
CR-30: boolean tree evaluation (AND/OR/NOT, quotes as literal)."""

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
    # Wzorcowy 1 (CR-21): word-bounded literal match, not inflections.
    text = "Niech się stanie światło! I stało się światłość."
    assert verify(
        text=text,
        text_ascii="Niech sie stanie swiatlo! I stalo sie swiatlosc.",
        text_lemma=text,
        spec=spec("exact", "światłość"),
        ignore_case=False,
    ) == (True, [(38, 47)])
    # inflected "światło" is NOT hit by exact query "światłość"
    assert (
        verify(
            text="światło w nocy",
            text_ascii="światło w nocy",
            text_lemma="światło w nocy",
            spec=spec("exact", "światłość"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_exact_literal_punctuation_and_case() -> None:
    # Wzorcowy 2: comma between words BREAKS the literal phrase.
    text = "Baranek, Boży"
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text,
            spec=spec("exact", "Baranek Boży"),
            ignore_case=False,
        )
        == (False, [])
    )
    # Wzorcowy 3: exclamation is literal.
    assert verify(
        text="Światło!",
        text_ascii="Swiatlosc!",
        text_lemma="Światło!",
        spec=spec("exact", "Światło!"),
        ignore_case=False,
    ) == (True, [(0, 8)])
    # word boundary: "światłość" does not match inside "światłości"
    text = "pełna światłości"
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text,
            spec=spec("exact", "światłość"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_exact_multiple_occurrences_all_spanned() -> None:
    text = "światłość i znów światłość"
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma=text,
        spec=spec("exact", "światłość"),
        ignore_case=False,
    ) == (True, [(0, 9), (17, 26)])


def test_exact_ignore_case() -> None:
    # Wzorcowy 5: case-insensitive on both sides.
    assert verify(
        text="Na początku",
        text_ascii="Na poczatku",
        text_lemma="na początku",
        spec=spec("exact", "NA POCZĄTKU"),
        ignore_case=True,
    ) == (True, [(0, 11)])


def test_exact_ignore_diacritics_maps_offsets_1_to_1_onto_text() -> None:
    # Wzorcowy 6 (CR-23): folding is symmetric; case stays significant.
    # Offsets found in text_ascii map 1:1 onto text (fold keeps length).
    text = "pełna światłość"
    assert verify(
        text=text,
        text_ascii="pelna swiatlosc",
        text_lemma=text,
        spec=spec("exact", "swiatlosc", ignore_diacritics=True),
        ignore_case=False,
    ) == (True, [(6, 15)])
    # A capital S does NOT match — ignore_diacritics ignores diacritics only.
    assert (
        verify(
            text=text,
            text_ascii="pelna swiatlosc",
            text_lemma=text,
            spec=spec("exact", "Swiatlosc", ignore_diacritics=True),
            ignore_case=False,
        )
        == (False, [])
    )


def test_forms_adjacent_lemmas_punctuation_does_not_break() -> None:
    # CR-21 Table 1: "Baranek, Boży" DOES match in forms mode.
    spans = find_token_sequence("baranek, boży", ["Baranek", "Boży"])
    assert spans == [(0, 2)]

    text = "Oto Baranek, Boży wspaniały"
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma="oto baranek , boży wspaniały",
        spec=spec("forms", "Baranek Boży", "Baranek Boży"),
        ignore_case=False,
    ) == (True, [(4, 17)])


def test_forms_maps_spans_to_surface_tokens() -> None:
    # Wzorcowy 7: lemma sequence matches inflected surface forms.
    text = "pełna światłości"
    matched, spans = verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny światłość",
        spec=spec("forms", "światłości", "światłość"),
        ignore_case=False,
    )
    assert matched is True
    assert spans == [(6, 16)]
    assert text[6:16] == "światłości"


def test_forms_skips_underlines_when_counts_misalign() -> None:
    # CR-12: pairing is positional; mismatched counts skip spans (the verse
    # is not a hit: the positive leaf did not match).
    assert (
        verify(
            text="światłość",
            text_ascii="światłość",
            text_lemma="pełny światłość dodatkowy",
            spec=spec("forms", "światłości", "światłość"),
            ignore_case=False,
        )
        == (False, [])
    )


def test_find_literal_word_boundaries() -> None:
    assert find_literal("światłości", "światłość") == []
    assert find_literal("światłość.", "światłość") == [(0, 9)]
    assert find_literal("", "x") == []
    assert find_literal("abc", "") == []


def test_verify_unknown_mode_raises() -> None:
    bogus = MatchSpec("bogus", "text", "q", ["q"])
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
    spec = tree_spec("exact", "światło AND wierność")
    text = "światło w nocy i wierność w dzień"
    assert _verify_tree(spec, text) == (True, [(0, 7), (17, 25)])
    assert _verify_tree(spec, "światło w nocy") == (False, [])
    assert _verify_tree(spec, "wierność w dzień") == (False, [])
    # adjacency NOT required between AND branches; spans in tree order
    assert _verify_tree(spec, "wierność, bo światło") == (True, [(13, 20), (0, 8)])


def test_cr30_or_is_inclusive() -> None:
    spec = tree_spec("exact", "światło OR ciemność")
    assert _verify_tree(spec, "światło w nocy")[0] is True
    assert _verify_tree(spec, "ciemność zapadła")[0] is True
    assert _verify_tree(spec, "światło i ciemność")[0] is True  # both -> hit (not XOR)
    assert _verify_tree(spec, "ani jedno ani drugie") == (False, [])


def test_cr30_or_not_is_classical_disjunction() -> None:
    # p OR NOT q: p or (not q) — rejection ONLY when (not p) and q.
    spec = tree_spec("exact", "światło OR NOT ciemność")
    assert _verify_tree(spec, "światło")[0] is True  # p
    assert _verify_tree(spec, "ciemność")[0] is False  # ¬p ∧ q
    assert _verify_tree(spec, "nic z tego")[0] is True  # ¬p ∧ ¬q
    assert _verify_tree(spec, "światło i ciemność")[0] is True  # p ∧ q
    # a match decided by the NOT branch carries no underlines
    assert _verify_tree(spec, "nic z tego") == (True, [])


def test_cr30_and_not_excludes() -> None:
    spec = tree_spec("exact", "światło AND NOT ciemność")
    assert _verify_tree(spec, "światło w nocy") == (True, [(0, 7)])
    assert _verify_tree(spec, "światło i ciemność") == (False, [])
    assert _verify_tree(spec, "ciemność") == (False, [])


def test_cr30_precedence_in_verification() -> None:
    # a AND b OR c == (a AND b) OR c
    spec = tree_spec("exact", "a AND b OR c")
    assert _verify_tree(spec, "a b")[0] is True
    assert _verify_tree(spec, "c")[0] is True
    assert _verify_tree(spec, "a c")[0] is True  # via c, a alone is not enough
    assert _verify_tree(spec, "a") == (False, [])
    assert _verify_tree(spec, "b") == (False, [])


def test_cr30_negated_leaf_contributes_no_underlines() -> None:
    spec = tree_spec("exact", "światło AND NOT ciemność")
    matched, spans = _verify_tree(spec, "światło bez cienia")
    assert matched is True
    assert spans == [(0, 7)]


def test_cr30_forms_mode_boolean() -> None:
    # forms: lemma sequences per leaf; AND = independent presence.
    spec = tree_spec("forms", "światłość AND wierność")
    text = "pełna światłości i wierności"
    matched, spans = verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny światłość i wierność",
        spec=spec,
        ignore_case=False,
    )
    assert matched is True
    assert spans == [(6, 16), (19, 28)]


def test_cr30_quoted_operators_are_literal_words() -> None:
    spec = tree_spec("exact", '"AND" OR światło')
    assert _verify_tree(spec, "poznaj AND")[0] is True
    assert _verify_tree(spec, "światło")[0] is True
    assert _verify_tree(spec, "nic") == (False, [])
