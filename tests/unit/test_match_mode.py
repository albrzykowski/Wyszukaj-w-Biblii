"""CR-23 unit tests: match mode table (exact/forms + options)."""

from __future__ import annotations

import pytest

from app.search.match_mode import transform_query


class FakeLemmatizer:
    def lemmatize(self, text: str) -> str:
        return {"ziemi": "ziemia", "ziemię": "ziemia"}.get(
            text.lower(), text.lower()
        )


def test_exact_mode_uses_literal_query_on_text() -> None:
    # Given / When
    spec = transform_query("exact", "  Żywa ziemia  ", "lematyzowane")
    # Then
    assert spec.field == "text"
    assert spec.needle == "Żywa ziemia"  # trimmed ends, case kept
    assert spec.tokens == ["Żywa", "ziemia"]  # recall words (superset)


def test_exact_with_ignore_case_keeps_needle_case_for_now() -> None:
    # Given
    # CR-23: lowercasing happens in verification (both sides), not in the spec.
    # Given / When
    spec = transform_query("exact", "ŻYWA ZIEMIA", "lem", ignore_case=True)
    # Then
    assert spec.field == "text"
    assert spec.needle == "ŻYWA ZIEMIA"


def test_exact_with_ignore_diacritics_folds_and_switches_field() -> None:
    # Given / When
    spec = transform_query("exact", "Żubra!", "x", ignore_diacritics=True)
    # Then
    assert spec.field == "text_ascii"
    assert spec.needle == "Zubra!"
    assert spec.tokens == ["Zubra"]


def test_exact_with_both_options() -> None:
    # Given / When
    spec = transform_query(
        "exact", "Żubra!", "x", ignore_case=True, ignore_diacritics=True
    )
    # Then
    assert spec.field == "text_ascii"
    assert spec.needle == "Zubra!"  # case lowering stays in verification


def test_forms_mode_uses_lemmas() -> None:
    # Given / When
    spec = transform_query("forms", "ziemi", "ziemia")
    # Then
    assert spec.field == "text_lemma"
    assert spec.needle == ""
    assert spec.tokens == ["ziemia"]


def test_unknown_mode_raises() -> None:
    # Given / When
    for mode in ("exact_ascii", "forms_ascii", "words", "abc", "", None):
        # Then
        with pytest.raises(ValueError, match="unknown match mode"):
            transform_query(mode, "q", "l")  # type: ignore[arg-type]
