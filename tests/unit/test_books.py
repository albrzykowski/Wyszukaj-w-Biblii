import pytest

from app.load.books import BOOKS, chapter_count, get_book


def test_books_has_66_entries() -> None:
    # When / Then
    assert len(BOOKS) == 66
    assert [b.number for b in BOOKS] == list(range(1, 67))


def test_known_books() -> None:
    # When / Then
    assert get_book(1) == (1, "Księga Rodzaju", "Rdz")
    assert get_book(66) == (66, "Apokalipsa św. Jana", "Ap")
    assert get_book(40)[2] == "Mt"
    assert get_book(43)[2] == "J"


def test_books_have_positive_chapter_counts() -> None:
    # Given / When / Then
    assert all(book.chapters >= 1 for book in BOOKS)


def test_chapter_count_known_values() -> None:
    # When / Then
    # Counts verified against data/Polish2018Bible.xml (W-S-2 step 5).
    assert chapter_count(1) == 50  # Rdz
    assert chapter_count(19) == 150  # Ps
    assert chapter_count(39) == 4  # Ml (chapter 4 exists but is empty)
    assert chapter_count(62) == 5  # 1 J
    assert chapter_count(66) == 22  # Ap


def test_chapter_count_unknown_book_raises() -> None:
    # When / Then
    with pytest.raises(ValueError, match="unknown book number"):
        chapter_count(0)
    with pytest.raises(ValueError, match="unknown book number"):
        chapter_count(67)
