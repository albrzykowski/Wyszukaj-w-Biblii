from app.load.books import BOOKS, get_book


def test_books_has_66_entries() -> None:
    assert len(BOOKS) == 66
    assert [b.number for b in BOOKS] == list(range(1, 67))


def test_known_books() -> None:
    assert get_book(1) == (1, "Księga Rodzaju", "Rdz")
    assert get_book(66) == (66, "Apokalipsa św. Jana", "Ap")
    assert get_book(40)[2] == "Mt"
    assert get_book(43)[2] == "J"
