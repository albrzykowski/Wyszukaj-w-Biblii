import pytest

from app.load.ascii_fold import fold
from app.search.normalize import has_diacritics, has_word_char, normalize_query


def test_ws3_normalize_query_lowercases_and_strips() -> None:
    # Given / When / Then
    assert normalize_query("  Żubra ") == "żubra"
    assert normalize_query("Ziemia") == "ziemia"


def test_ws3_has_diacritics_detects_diacritic_query() -> None:
    # Given / When / Then
    assert has_diacritics("łąka")
    assert has_diacritics("ŻUBRA")
    assert has_diacritics("gęś")
    assert has_diacritics("gęś i łąka")


def test_ws3_mixed_query_counts_as_diacritic() -> None:
    # Given / When / Then
    # W-S-3: the decision is made for the whole query; one diacritic is enough.
    assert has_diacritics("łąka i pokoj")


def test_ws3_has_diacritics_false_without_diacritics() -> None:
    # Given / When / Then
    assert not has_diacritics("laska")
    assert not has_diacritics("swiatlosc")
    assert not has_diacritics("bog")
    assert not has_diacritics("")
    assert not has_diacritics("123")


def test_ds5_search_reuses_load_side_fold() -> None:
    # Given / When / Then
    # D-S-5: one shared fold function; the ASCII form has no diacritics left.
    assert fold("żubrówka") == "zubrowka"
    assert fold("Łąka") == "Laka"
    assert not has_diacritics(fold("żubrówka"))


@pytest.mark.parametrize("text", ["a", "żubr", "123", "łąka!", "Rdz 1,3", "_"])
def test_cr13_has_word_char_true(text: str) -> None:
    # Given / When / Then
    assert has_word_char(text) is True


@pytest.mark.parametrize("text", ["", "   ", "  ,,  ", "---", "???", "!@#$%^&*()"])
def test_cr13_has_word_char_false(text: str) -> None:
    # Given / When / Then
    assert has_word_char(text) is False
