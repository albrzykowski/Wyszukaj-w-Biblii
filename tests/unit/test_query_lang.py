"""CR-30 unit tests: boolean query parser (query_lang.py)."""

from __future__ import annotations

import pytest

from app.search.query_lang import And, Or, Term, parse_query, tree_has_words


def test_no_operators_is_a_single_phrase_term() -> None:
    # Given / When / Then
    assert parse_query("ziemia") == Term("ziemia")
    assert parse_query("  Żywa ziemia  ") == Term("Żywa ziemia")
    # internal spacing preserved verbatim (needle semantics unchanged)
    assert parse_query("Żywa  ziemia") == Term("Żywa  ziemia")
    assert parse_query("słowo.") == Term("słowo.")


def test_and_or_and_precedence_and_over_or() -> None:
    # Given / When / Then
    assert parse_query("a AND b") == And((Term("a"), Term("b")))
    assert parse_query("a OR b") == Or((Term("a"), Term("b")))
    # AND binds stronger: a AND b OR c == (a AND b) OR c
    assert parse_query("a AND b OR c") == Or((And((Term("a"), Term("b"))), Term("c")))
    assert parse_query("a OR b AND c") == Or((Term("a"), And((Term("b"), Term("c")))))
    # left-to-right on the same level: a AND b AND c
    assert parse_query("a AND b AND c") == And((Term("a"), Term("b"), Term("c")))


def test_not_only_after_an_operator() -> None:
    # Given / When / Then
    assert parse_query("a AND NOT b") == And((Term("a"), Term("b", negated=True)))
    assert parse_query("a OR NOT b") == Or((Term("a"), Term("b", negated=True)))
    assert parse_query("a AND NOT b OR c") == Or(
        (And((Term("a"), Term("b", negated=True))), Term("c"))
    )
    # Given / When
    for bad in ("a NOT b", "NOT a", "a AND NOT", "NOT"):
        # Then
        with pytest.raises(ValueError, match="query syntax error"):
            parse_query(bad)


def test_operators_are_uppercase_only() -> None:
    # Given / When / Then
    # lowercase and/or/not are ordinary query words (one phrase element)
    assert parse_query("sto and lat") == Term("sto and lat")
    assert parse_query("nie ma") == Term("nie ma")


def test_words_are_case_sensitive_terms() -> None:
    # Given / When / Then
    assert parse_query("Ziemia AND woda") == And((Term("Ziemia"), Term("woda")))


def test_phrases_are_maximal_runs_of_words() -> None:
    # Given / When / Then
    assert parse_query("ziemia sucha AND deszcz") == And(
        (Term("ziemia sucha"), Term("deszcz"))
    )
    assert parse_query("a b OR c d") == Or((Term("a b"), Term("c d")))


def test_quotes_disable_operator_recognition_and_are_neutral() -> None:
    # Given / When / Then
    assert parse_query('"AND" OR ziemia') == Or((Term("AND"), Term("ziemia")))
    assert parse_query('"On"') == Term("On")  # ≡ On
    assert parse_query('"a AND b"') == Term("a AND b")
    # a quoted phrase next to words forms one element
    assert parse_query('abc "def" ghi') == Term("abc def ghi")


def test_syntax_errors() -> None:
    # Given / When
    for bad in (
        '"On',  # unclosed quote
        "a AND",  # missing term
        "a OR OR b",
        "AND",
        "OR a",
        "a AND OR b",
        'a AND "b',  # unclosed quote inside
    ):
        # Then
        with pytest.raises(ValueError, match="query syntax error"):
            parse_query(bad)


def test_empty_query_returns_none() -> None:
    # Given / When / Then
    assert parse_query("") is None
    assert parse_query("   ") is None


def test_tree_has_words_for_the_wordless_check() -> None:
    # Given / When / Then
    assert tree_has_words(parse_query("??? AND słowo") ) is True
    assert tree_has_words(parse_query("??? !!!")) is False
    assert tree_has_words(parse_query("???")) is False
