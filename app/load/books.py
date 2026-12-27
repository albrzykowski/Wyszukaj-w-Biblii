from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Book:
    number: int
    name: str
    abbr: str
    # SPEC-SEARCH W-S-2 step 5: chapter counts come from this table.
    # Values verified against data/Polish2018Bible.xml (max chapter per book).
    chapters: int


# D-4: 66 books, fixed order.
BOOKS: tuple[Book, ...] = (
    Book(1, "Księga Rodzaju", "Rdz", 50),
    Book(2, "Księga Wyjścia", "Wj", 40),
    Book(3, "Księga Kapłańska", "Kpł", 27),
    Book(4, "Księga Liczb", "Lb", 36),
    Book(5, "Księga Powtórzonego Prawa", "Pwt", 34),
    Book(6, "Księga Jozuego", "Joz", 24),
    Book(7, "Księga Sędziów", "Sdz", 21),
    Book(8, "Księga Rut", "Rt", 4),
    Book(9, "Pierwsza Księga Samuela", "1 Sm", 31),
    Book(10, "Druga Księga Samuela", "2 Sm", 24),
    Book(11, "Pierwsza Księga Królewska", "1 Krl", 22),
    Book(12, "Druga Księga Królewska", "2 Krl", 25),
    Book(13, "Pierwsza Księga Kronik", "1 Krn", 29),
    Book(14, "Druga Księga Kronik", "2 Krn", 36),
    Book(15, "Księga Ezdrasza", "Ezd", 10),
    Book(16, "Księga Nehemiasza", "Ne", 13),
    Book(17, "Księga Estery", "Est", 10),
    Book(18, "Księga Hioba", "Hi", 42),
    Book(19, "Księga Psalmów", "Ps", 150),
    Book(20, "Księga Przysłów", "Prz", 31),
    Book(21, "Księga Kaznodziei Salomona", "Koh", 12),
    Book(22, "Pieśń nad Pieśniami", "Pnp", 8),
    Book(23, "Księga Izajasza", "Iz", 66),
    Book(24, "Księga Jeremiasza", "Jr", 52),
    Book(25, "Lamentacje", "Lm", 5),
    Book(26, "Księga Ezechiela", "Ez", 48),
    Book(27, "Księga Daniela", "Dn", 12),
    Book(28, "Księga Ozeasza", "Oz", 14),
    Book(29, "Księga Joela", "Jl", 3),
    Book(30, "Księga Amosa", "Am", 9),
    Book(31, "Księga Abdiasza", "Ab", 1),
    Book(32, "Księga Jonasza", "Jon", 4),
    Book(33, "Księga Micheasza", "Mi", 7),
    Book(34, "Księga Nahuma", "Na", 3),
    Book(35, "Księga Habakuka", "Ha", 3),
    Book(36, "Księga Sofoniasza", "So", 3),
    Book(37, "Księga Aggeusza", "Ag", 2),
    Book(38, "Księga Zachariasza", "Za", 14),
    Book(39, "Księga Malachiasza", "Ml", 4),  # chapter 4 exists in the source but is empty
    Book(40, "Ewangelia wg św. Mateusza", "Mt", 28),
    Book(41, "Ewangelia wg św. Marka", "Mk", 16),
    Book(42, "Ewangelia wg św. Łukasza", "Łk", 24),
    Book(43, "Ewangelia wg św. Jana", "J", 21),
    Book(44, "Dzieje Apostolskie", "Dz", 28),
    Book(45, "List do Rzymian", "Rz", 16),
    Book(46, "Pierwszy List do Koryntian", "1 Kor", 16),
    Book(47, "Drugi List do Koryntian", "2 Kor", 13),
    Book(48, "List do Galatów", "Ga", 6),
    Book(49, "List do Efezjan", "Ef", 6),
    Book(50, "List do Filipian", "Flp", 4),
    Book(51, "List do Kolosan", "Kol", 4),
    Book(52, "Pierwszy List do Tesaloniczan", "1 Tes", 5),
    Book(53, "Drugi List do Tesaloniczan", "2 Tes", 3),
    Book(54, "Pierwszy List do Tymoteusza", "1 Tm", 6),
    Book(55, "Drugi List do Tymoteusza", "2 Tm", 4),
    Book(56, "List do Tytusa", "Tt", 3),
    Book(57, "List do Filemona", "Flm", 1),
    Book(58, "List do Hebrajczyków", "Hbr", 13),
    Book(59, "List św. Jakuba", "Jk", 5),
    Book(60, "Pierwszy List św. Piotra", "1 P", 5),
    Book(61, "Drugi List św. Piotra", "2 P", 3),
    Book(62, "Pierwszy List św. Jana", "1 J", 5),
    Book(63, "Drugi List św. Jana", "2 J", 1),
    Book(64, "Trzeci List św. Jana", "3 J", 1),
    Book(65, "List św. Judy", "Jud", 1),
    Book(66, "Apokalipsa św. Jana", "Ap", 22),
)

_BY_NUMBER: dict[int, Book] = {b.number: b for b in BOOKS}


def get_book(number: int) -> tuple[int, str, str]:
    b = _BY_NUMBER[number]
    return (b.number, b.name, b.abbr)


def chapter_count(number: int) -> int:
    """Number of chapters for a book number (W-S-2 step 5)."""
    book = _BY_NUMBER.get(number)
    if book is None:
        raise ValueError(f"unknown book number: {number}")
    return book.chapters
