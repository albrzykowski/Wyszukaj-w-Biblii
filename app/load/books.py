from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Book:
    number: int
    name: str
    abbr: str


# D-4: 66 książek, kolejność stała.
BOOKS: tuple[Book, ...] = (
    Book(1, "Księga Rodzaju", "Rdz"),
    Book(2, "Księga Wyjścia", "Wj"),
    Book(3, "Księga Kapłańska", "Kpł"),
    Book(4, "Księga Liczb", "Lb"),
    Book(5, "Księga Powtórzonego Prawa", "Pwt"),
    Book(6, "Księga Jozuego", "Joz"),
    Book(7, "Księga Sędziów", "Sdz"),
    Book(8, "Księga Rut", "Rt"),
    Book(9, "Pierwsza Księga Samuela", "1 Sm"),
    Book(10, "Druga Księga Samuela", "2 Sm"),
    Book(11, "Pierwsza Księga Królewska", "1 Krl"),
    Book(12, "Druga Księga Królewska", "2 Krl"),
    Book(13, "Pierwsza Księga Kronik", "1 Krn"),
    Book(14, "Druga Księga Kronik", "2 Krn"),
    Book(15, "Księga Ezdrasza", "Ezd"),
    Book(16, "Księga Nehemiasza", "Ne"),
    Book(17, "Księga Estery", "Est"),
    Book(18, "Księga Hioba", "Hi"),
    Book(19, "Księga Psalmów", "Ps"),
    Book(20, "Księga Przysłów", "Prz"),
    Book(21, "Księga Kaznodziei Salomona", "Koh"),
    Book(22, "Pieśń nad Pieśniami", "Pnp"),
    Book(23, "Księga Izajasza", "Iz"),
    Book(24, "Księga Jeremiasza", "Jr"),
    Book(25, "Lamentacje", "Lm"),
    Book(26, "Księga Ezechiela", "Ez"),
    Book(27, "Księga Daniela", "Dn"),
    Book(28, "Księga Ozeasza", "Oz"),
    Book(29, "Księga Joela", "Jl"),
    Book(30, "Księga Amosa", "Am"),
    Book(31, "Księga Abdiasza", "Ab"),
    Book(32, "Księga Jonasza", "Jon"),
    Book(33, "Księga Micheasza", "Mi"),
    Book(34, "Księga Nahuma", "Na"),
    Book(35, "Księga Habakuka", "Ha"),
    Book(36, "Księga Sofoniasza", "So"),
    Book(37, "Księga Aggeusza", "Ag"),
    Book(38, "Księga Zachariasza", "Za"),
    Book(39, "Księga Malachiasza", "Ml"),
    Book(40, "Ewangelia wg św. Mateusza", "Mt"),
    Book(41, "Ewangelia wg św. Marka", "Mk"),
    Book(42, "Ewangelia wg św. Łukasza", "Łk"),
    Book(43, "Ewangelia wg św. Jana", "J"),
    Book(44, "Dzieje Apostolskie", "Dz"),
    Book(45, "List do Rzymian", "Rz"),
    Book(46, "Pierwszy List do Koryntian", "1 Kor"),
    Book(47, "Drugi List do Koryntian", "2 Kor"),
    Book(48, "List do Galatów", "Ga"),
    Book(49, "List do Efezjan", "Ef"),
    Book(50, "List do Filipian", "Flp"),
    Book(51, "List do Kolosan", "Kol"),
    Book(52, "Pierwszy List do Tesaloniczan", "1 Tes"),
    Book(53, "Drugi List do Tesaloniczan", "2 Tes"),
    Book(54, "Pierwszy List do Tymoteusza", "1 Tm"),
    Book(55, "Drugi List do Tymoteusza", "2 Tm"),
    Book(56, "List do Tytusa", "Tt"),
    Book(57, "List do Filemona", "Flm"),
    Book(58, "List do Hebrajczyków", "Hbr"),
    Book(59, "List św. Jakuba", "Jk"),
    Book(60, "Pierwszy List św. Piotra", "1 P"),
    Book(61, "Drugi List św. Piotra", "2 P"),
    Book(62, "Pierwszy List św. Jana", "1 J"),
    Book(63, "Drugi List św. Jana", "2 J"),
    Book(64, "Trzeci List św. Jana", "3 J"),
    Book(65, "List św. Judy", "Jud"),
    Book(66, "Apokalipsa św. Jana", "Ap"),
)

_BY_NUMBER: dict[int, Book] = {b.number: b for b in BOOKS}


def get_book(number: int) -> tuple[int, str, str]:
    b = _BY_NUMBER[number]
    return (b.number, b.name, b.abbr)
