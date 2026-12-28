"""CR-23 unit tests: match mode table (exact/forms + options)."""

from __future__ import annotations

import pytest

from app.search.match_mode import transform_query


class FakeLemmatizer:
    def lemmatize(self, text: str) -> str:
        return {"światłości": "światłość", "swiatlosci": "swiatlosc"}.get(
            text.lower(), text.lower()
        )


def test_exact_mode_uses_literal_query_on_text() -> None:
    spec = transform_query("exact", "  Na początku  ", "lematyzowane")
    assert spec.field == "text"
    assert spec.needle == "Na początku"  # trimmed ends, case kept
    assert spec.tokens == ["Na", "początku"]  # recall words (superset)


def test_exact_with_ignore_case_keeps_needle_case_for_now() -> None:
    # CR-23: lowercasing happens in verification (both sides), not in the spec.
    spec = transform_query("exact", "NA POCZĄTKU", "lem", ignore_case=True)
    assert spec.field == "text"
    assert spec.needle == "NA POCZĄTKU"


def test_exact_with_ignore_diacritics_folds_and_switches_field() -> None:
    spec = transform_query("exact", "Światłość!", "x", ignore_diacritics=True)
    assert spec.field == "text_ascii"
    assert spec.needle == "Swiatlosc!"
    assert spec.tokens == ["Swiatlosc"]


def test_exact_with_both_options() -> None:
    spec = transform_query(
        "exact", "Światłość!", "x", ignore_case=True, ignore_diacritics=True
    )
    assert spec.field == "text_ascii"
    assert spec.needle == "Swiatlosc!"  # case lowering stays in verification


def test_forms_mode_uses_lemmas() -> None:
    spec = transform_query("forms", "światłości", "światłość")
    assert spec.field == "text_lemma"
    assert spec.needle == ""
    assert spec.tokens == ["światłość"]


def test_unknown_mode_raises() -> None:
    for mode in ("exact_ascii", "forms_ascii", "words", "abc", "", None):
        with pytest.raises(ValueError, match="unknown match mode"):
            transform_query(mode, "q", "l")  # type: ignore[arg-type]
