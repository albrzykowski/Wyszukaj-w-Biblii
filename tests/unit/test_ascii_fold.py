import pytest

from app.load.ascii_fold import fold


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ą", "a"),
        ("ć", "c"),
        ("ę", "e"),
        ("ł", "l"),
        ("ń", "n"),
        ("ó", "o"),
        ("ś", "s"),
        ("ź", "z"),
        ("ż", "z"),
        ("Ą", "A"),
        ("Ć", "C"),
        ("Ę", "E"),
        ("Ł", "L"),
        ("Ń", "N"),
        ("Ó", "O"),
        ("Ś", "S"),
        ("Ź", "Z"),
        ("Ż", "Z"),
    ],
)
def test_fold_polish_diacritics(raw: str, expected: str) -> None:
    # Given / When / Then
    assert fold(raw) == expected


def test_fold_mixed_case_word() -> None:
    # When / Then
    assert fold("Kraków") == "Krakow"
    assert fold("ŁÓDŹ") == "LODZ"


def test_fold_ascii_passthrough() -> None:
    # When / Then
    assert fold("Krakow") == "Krakow"
    assert fold("ABC xyz 123") == "ABC xyz 123"


def test_fold_empty_string() -> None:
    # Given / When / Then
    assert fold("") == ""
