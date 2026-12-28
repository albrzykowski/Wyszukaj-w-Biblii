import pytest

from app.load.ascii_fold import fold
from app.search.normalize import has_diacritics, has_word_char, normalize_query


def test_ws3_normalize_query_lowercases_and_strips() -> None:
    assert normalize_query("  Światłość ") == "światłość"
    assert normalize_query("Bóg") == "bóg"


def test_ws3_has_diacritics_detects_diacritic_query() -> None:
    assert has_diacritics("łaska")
    assert has_diacritics("ŚWIATŁOŚĆ")
    assert has_diacritics("bóg")
    assert has_diacritics("bóg jest miłością")


def test_ws3_mixed_query_counts_as_diacritic() -> None:
    # W-S-3: the decision is made for the whole query; one diacritic is enough.
    assert has_diacritics("łaska i pokoj")


def test_ws3_has_diacritics_false_without_diacritics() -> None:
    assert not has_diacritics("laska")
    assert not has_diacritics("swiatlosc")
    assert not has_diacritics("bog")
    assert not has_diacritics("")
    assert not has_diacritics("123")


def test_ds5_search_reuses_load_side_fold() -> None:
    # D-S-5: one shared fold function; the ASCII form has no diacritics left.
    assert fold("światłość") == "swiatlosc"
    assert fold("Łaska") == "Laska"
    assert not has_diacritics(fold("światłość"))


@pytest.mark.parametrize("text", ["a", "Bóg", "123", "światło!", "Rdz 1,3", "_"])
def test_cr13_has_word_char_true(text: str) -> None:
    assert has_word_char(text) is True


@pytest.mark.parametrize("text", ["", "   ", "  ,,  ", "---", "???", "!@#$%^&*()"])
def test_cr13_has_word_char_false(text: str) -> None:
    assert has_word_char(text) is False
