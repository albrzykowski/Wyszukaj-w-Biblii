"""CR-21 unit tests: match mode table (Tabela 2, krok 1)."""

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
    assert spec.needle == "Na początku"  # trimmed ends, case and case kept
    assert spec.tokens == ["Na", "początku"]  # recall words (superset)


def test_exact_ascii_mode_folds_both() -> None:
    spec = transform_query("exact_ascii", "Światłość!", "x")
    assert spec.field == "text_ascii"
    assert spec.needle == "Swiatlosc!"
    assert spec.tokens == ["Swiatlosc"]


def test_forms_mode_uses_lemmas() -> None:
    spec = transform_query("forms", "światłości", "światłość")
    assert spec.field == "text_lemma"
    assert spec.needle == ""
    assert spec.tokens == ["światłość"]
    assert spec.query_lemmas == ["światłość"]


def test_forms_ascii_folds_after_lemmatization() -> None:
    spec = transform_query("forms_ascii", "światłości", "światłość")
    assert spec.field == "text_lemma_ascii"
    assert spec.tokens == ["swiatlosc"]  # CR-21: fold AFTER lemmatization


def test_unknown_mode_raises() -> None:
    for mode in ("words", "abc", "", None):
        with pytest.raises(ValueError, match="unknown match mode"):
            transform_query(mode, "q", "l")  # type: ignore[arg-type]
