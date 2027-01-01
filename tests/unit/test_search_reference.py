import pytest

from app.search.reference import Reference, parse_reference


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        # Basic forms (acceptance criteria 2 and 8).
        ("Rdz 1,3", Reference(1, 1, 3)),
        ("J 3,16", Reference(43, 3, 16)),
        ("Rdz 1", Reference(1, 1, None)),
        # Multi-word abbreviations.
        ("1 J 3", Reference(62, 3, None)),
        ("1 J 3,16", Reference(62, 3, 16)),
        ("1 Sm 31,5", Reference(9, 31, 5)),
        ("2 Kor 5,17", Reference(47, 5, 17)),
        # Case-insensitive (W-S-2: "Rodzaju", "rodzaju", "rdz" work the same).
        ("rdz 1,3", Reference(1, 1, 3)),
        ("RDZ 1", Reference(1, 1, None)),
        ("Rodzaju 1", Reference(1, 1, None)),
        ("rodzaju 1", Reference(1, 1, None)),
        ("Księga Rodzaju 1", Reference(1, 1, None)),
        ("KSIEGA RODZAJU 2", Reference(1, 2, None)),
        # Diacritics in book names are folded before matching.
        ("Łk 5,1", Reference(42, 5, 1)),
        ("Pieśń nad Pieśniami 2", Reference(22, 2, None)),
        # Whitespace and punctuation tolerance.
        ("  Rdz   1 ,  3  ", Reference(1, 1, 3)),
        ("Rdz 1.", Reference(1, 1, None)),
        ("Rdz 1,3.", Reference(1, 1, 3)),
        ("1. J 3", Reference(62, 3, None)),
        # Space is a valid verse separator (W-S-2 step 3; BUG-2 regression:
        # the greedy book group used to swallow the chapter number).
        ("Rdz 1 3", Reference(1, 1, 3)),
        ("rdz 1 3", Reference(1, 1, 3)),
        ("1 J 3 16", Reference(62, 3, 16)),
        ("Księga Rodzaju 1 3", Reference(1, 1, 3)),
        # Empty parts are dropped (W-S-2 step 1; BUG-4 regression).
        ("Rdz 1,", Reference(1, 1, None)),
        (",Rdz 1", Reference(1, 1, None)),
        ("Rdz ,1,3,", Reference(1, 1, 3)),
        ("rdz 1  3", Reference(1, 1, 3)),
        # Single-chapter books.
        ("Jud 1", Reference(65, 1, None)),
        ("3 J 1", Reference(64, 1, None)),
    ],
)
def test_ws2_reference_recognized(query: str, expected: Reference) -> None:
    # Given / When
    parsed = parse_reference(query)
    # Then
    if expected is None:
        assert parsed.kind == "text"
    else:
        assert parsed.kind == "reference"
        assert parsed.reference == expected


@pytest.mark.parametrize(
    ("query", "book_number", "chapter"),
    [
        ("Rdz 200,1", 1, 200),  # acceptance criterion 8
        ("Ps 151", 19, 151),
        ("3 J 5", 64, 5),  # 3 J has 1 chapter
        ("Rdz 0,1", 1, 0),
    ],
)
def test_ws2_chapter_out_of_range_is_invalid_ref(
    query: str, book_number: int, chapter: int
) -> None:
    # Given / When
    parsed = parse_reference(query)
    # Then
    assert parsed.kind == "invalid_ref"
    assert parsed.reference == Reference(book_number, chapter, None)


def test_ws2_verse_zero_stays_a_reference() -> None:
    # Verse out of range is decided after fetching the chapter (W-S-2 step 5).
    # Given / When
    parsed = parse_reference("Rdz 1,0")
    # Then
    assert parsed.kind == "reference"
    assert parsed.reference == Reference(1, 1, 0)


@pytest.mark.parametrize(
    "query",
    [
        "Abc 4,12",  # acceptance criterion 8: unknown book -> regular search
        "przebaczenie",
        "ziemia jest płaska",
        "Rdz",  # no chapter
        "1 2 3",  # no book matches
        "",
        "   ",
        "5",
    ],
)
def test_ws2_non_reference_falls_through_to_search(query: str) -> None:
    # Given / When / Then
    assert parse_reference(query).kind == "text"


@pytest.mark.parametrize(
    "query",
    [
        "rdz 1,3,4",  # trailing garbage
        "rdz 1 3 5",  # too many numeric parts after the book
        "żubr 1,2",  # diacritics not folded to a book name
    ],
)
def test_ws2_malformed_places_fall_through_to_search(query: str) -> None:
    # Given / When / Then
    assert parse_reference(query).kind == "text"


def test_ws2_parsing_is_deterministic() -> None:
    # Given / When
    results = [parse_reference("Rdz 1,3") for _ in range(5)]
    # Then
    assert results == [parse_reference("Rdz 1,3")] * 5
