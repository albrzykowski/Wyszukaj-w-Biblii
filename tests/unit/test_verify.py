"""CR-21 unit tests: backend verification (Tabela 2, krok 2)."""

from __future__ import annotations

import pytest

from app.search.match_mode import transform_query
from app.search.verify import find_literal, find_token_sequence, verify


def spec(mode: str, query: str, lemma: str = ""):
    return transform_query(mode, query, lemma)


def test_exact_word_bounded_substring() -> None:
    # Wzorcowy 1: "światłość" hits the exact word, not inflections.
    text = "Niech się stanie światło! I stało się światłość."
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma=text,
        text_lemma_ascii=text,
        spec=spec("exact", "światłość"),
        ignore_case=False,
    ) == [(38, 47)]
    # inflected "światło" is NOT hit by exact query "światłość"
    assert verify(
        text="światło w nocy",
        text_ascii="światło w nocy",
        text_lemma="światło w nocy",
        text_lemma_ascii="światło w nocy",
        spec=spec("exact", "światłość"),
        ignore_case=False,
    ) == []


def test_exact_literal_punctuation_and_case() -> None:
    # Wzorcowy 2: comma between words BREAKS the literal phrase.
    text = "Baranek, Boży"
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text,
            text_lemma_ascii=text,
            spec=spec("exact", "Baranek Boży"),
            ignore_case=False,
        )
        == []
    )
    # Wzorcowy 3: exclamation is literal.
    assert verify(
        text="Światło!",
        text_ascii="Swiatlosc!",
        text_lemma="Światło!",
        text_lemma_ascii="Swiatlosc!",
        spec=spec("exact", "Światło!"),
        ignore_case=False,
    ) == [(0, 8)]
    # word boundary: "światłość" does not match inside "światłości"
    text = "pełna światłości"
    assert (
        verify(
            text=text,
            text_ascii=text,
            text_lemma=text,
            text_lemma_ascii=text,
            spec=spec("exact", "światłość"),
            ignore_case=False,
        )
        == []
    )


def test_exact_multiple_occurrences_all_spanned() -> None:
    text = "światłość i znów światłość"
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma=text,
        text_lemma_ascii=text,
        spec=spec("exact", "światłość"),
        ignore_case=False,
    ) == [(0, 9), (17, 26)]


def test_exact_ignore_case() -> None:
    # Wzorcowy 5: case-insensitive on both sides.
    assert verify(
        text="Na początku",
        text_ascii="Na poczatku",
        text_lemma="na początku",
        text_lemma_ascii="na poczatku",
        spec=spec("exact", "NA POCZĄTKU"),
        ignore_case=True,
    ) == [(0, 11)]


def test_exact_ascii_maps_offsets_1_to_1_onto_text() -> None:
    # Wzorcowy 6: folding is symmetric; case stays significant in exact_ascii.
    # Offsets found in text_ascii map 1:1 onto text (fold keeps length).
    text = "pełna światłość"
    assert verify(
        text=text,
        text_ascii="pelna swiatlosc",
        text_lemma=text,
        text_lemma_ascii="pelna swiatlosc",
        spec=spec("exact_ascii", "swiatlosc"),
        ignore_case=False,
    ) == [(6, 15)]
    # A capital S does NOT match — exact_ascii ignores diacritics only.
    assert (
        verify(
            text=text,
            text_ascii="pelna swiatlosc",
            text_lemma=text,
            text_lemma_ascii="pelna swiatlosc",
            spec=spec("exact_ascii", "Swiatlosc"),
            ignore_case=False,
        )
        == []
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
        text_lemma_ascii=text,
        spec=spec("forms", "Baranek Boży", "Baranek Boży"),
        ignore_case=False,
    ) == [(4, 17)]


def test_forms_maps_spans_to_surface_tokens() -> None:
    # Wzorcowy 7: lemma sequence matches inflected surface forms.
    text = "pełna światłości"
    spans = verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny światłość",
        text_lemma_ascii=text,
        spec=spec("forms", "światłości", "światłość"),
        ignore_case=False,
    )
    assert spans == [(6, 16)]
    assert text[6:16] == "światłości"


def test_forms_skips_underlines_when_counts_misalign() -> None:
    # CR-12: pairing is positional; mismatched counts skip spans (still a hit
    # is decided by the caller from spans emptiness — here spans are empty).
    assert (
        verify(
            text="światłość",
            text_ascii="światłość",
            text_lemma="pełny światłość dodatkowy",
            text_lemma_ascii="światłość",
            spec=spec("forms", "światłości", "światłość"),
            ignore_case=False,
        )
        == []
    )


def test_forms_ascii_folded_lemma_space() -> None:
    # Wzorcowy 8: folded lemma sequence; known limitation NOT covered here
    # (the lemmatizer just does not know un-diacritic-ed inflected forms).
    text = "pełna światłości"
    assert verify(
        text=text,
        text_ascii=text,
        text_lemma="pełny światłość",
        text_lemma_ascii="pelny swiatlosc",
        spec=spec("forms_ascii", "swiatlosc", "swiatlosc"),
        ignore_case=False,
    ) == [(6, 16)]


def test_find_literal_word_boundaries() -> None:
    assert find_literal("światłości", "światłość") == []
    assert find_literal("światłość.", "światłość") == [(0, 9)]
    assert find_literal("", "x") == []
    assert find_literal("abc", "") == []


def test_verify_unknown_mode_raises() -> None:
    from app.search.match_mode import MatchSpec

    bogus = MatchSpec("bogus", "text", "q", ["q"], ["q"])
    with pytest.raises(ValueError, match="unknown match mode"):
        verify(
            text="", text_ascii="", text_lemma="", text_lemma_ascii="",
            spec=bogus, ignore_case=False,
        )
