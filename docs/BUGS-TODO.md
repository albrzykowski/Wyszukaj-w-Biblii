# BUGS-TODO — otwarte błędy

Jeden błąd = jedna sekcja; **status aktualizujemy w miejscu**, a przy
zmianie statusu przenosimy sekcję między `BUGS-TODO.md` i `BUGS-DONE.md`
i odświeżamy indeksy w obu plikach. Numery ID są globalnie unikalne
i nieodnawialne.

Baza: `docs/BUGS-TODO.md` (otwarte) · `docs/BUGS-DONE.md` (naprawione)
· rejestr CR: `docs/CHANGE-REQUESTS-TODO.md` / `docs/CHANGE-REQUESTS-DONE.md`.

## Statusy (jednolita tabela)

| Typ | Status kanoniczny | Plik | Znaczenie |
|-----|-------------------|------|-----------|
| BUG | `NOWY` | `BUGS-TODO.md` | zgłoszony, nie naprawiony |
| BUG | `NAPRAWIONY` | `BUGS-DONE.md` | naprawiony; dopuszczalny dopisek `przez USUNIĘCIE funkcji`, data lub commit |
| CR | `przyjęty, do wdrożenia` | `CHANGE-REQUESTS-TODO.md` | przyjęty, **nie wdrożony** na życzenie użytkownika |
| CR | `wdrożony` | `CHANGE-REQUESTS-DONE.md` | zaimplementowany; dopuszczalny dopisek `wstecznie`, data lub commit |
| CR | `COFNIĘTY` | `CHANGE-REQUESTS-DONE.md` | wdrożony, a następnie wycofany |

Zmiana statusu = aktualizacja linii `- **Status:**`, przeniesienie całej sekcji
między plikami TODO/DONE i odświeżenie indeksów w obu plikach; indeks zawsze
używa etykiety kanonicznej z tabeli (z opcjonalnym dopiskiem w nawiasie).

## Indeks

| ID | Tytuł | Status |
|-----|-------|--------|
| BUG-8 | Korpus SNP 2018 nie zawiera treści Jl 3:6-21 (hebr. Jl 4) | NOWY |

## BUG-8 | 2026-12-28 | Korpus SNP 2018 nie zawiera treści Jl 3:6-21 (hebr. Jl 4)

- **Status:** NOWY (2026-12-28). Uwaga: to wada DANYCH źródłowych
  (`data/Polish2018Bible.xml`, plik z Beblii; gitignored), nie kodu —
  loader wiernie wczytuje to, co jest w pliku. Wymaga weryfikacji ze
  źródłem OSIS przekładu i naprawy u źródła (nowy plik), nie w kodzie.
- **Objaw:** księga Joela w korpusie SNP kończy się na Jl 3,5
  („Wtedy każdy, kto wezwie imienia PANA, będzie wybawiony…").
  Treść sądu nad narodami (hebrajski rozdział 4 / chrześcijańskie
  Jl 3,1-21: „dolina Josafata", „Egipt", „dzień PANA") nie występuje
  w pliku nigdzie — w całej księdze Jl nie ma ani jednego wersetu
  ze słowem „Egipt".
- **Wykrycie:** porównanie adresów wersetów SNP 2018 (31 150) z
  konwersją BG1875 (`data/BG1875.bbl.mybible`, 31 171; konwerter CR-18).
  Różnica netto +21 dla BG1875 to W CAŁOŚCI Joels: BG ma 26 adresów
  w Jl, SNP tylko 5. Pozostałe księgi bilansują się do zera
  (renumeracja hebrajska vs chrześcijańska — ta sama treść pod innymi
  adresami: np. SNP Ml 3,19-24 = BG Ml 4,1-6; SNP 1 Krn 5,27-41 =
  BG 1 Krn 6,1-15; SNP Ne 3,33-38 = BG Ne 4,1-6 — NIE są błędami).
- **Reprodukcja:**
  `python -m app.convert --input=data/BG1875.bbl.mybible --output=/tmp/bg1875.xml`,
  następnie porównanie zbiorów `(book, chapter, verse)` obu plików
  XML; `Jl 3,6..21` istnieje tylko w BG1875, a treści (Jl 3,1-21 BG)
  nie ma w SNP pod żadnym adresem.
- **Oczekiwanie:** korpus ma zawierać pełny tekst przekładu; Jl po
  hebrajsku ma 4 rozdziały, po chrześcijańsku 3 (z 21 wersetami w rozdz.
  3) — SNP ma 3 rozdziały, ale rozdz. 3 ma tylko 5 wersetów
  (= BG Jl 2,28-32, perykopa o Duchu); brakuje ~16 wersetów treści.
- **Możliwe przyczyny (do weryfikacji):** błąd w pliku źródłowym Beblii
  (utraty przy konwersji źródła do XML) albo celowy skrót w tym wydaniu
  cyfrowym. Do rozstrzygnięcia porównaniem ze źródłem OSIS projektu
  SNP 2018 i z wydaniem papierowym.
- **Dalsze kroki (po weryfikacji):** poprawiony plik źródłowy → pełny
  `python -m app.load --force`; do tego czasu wyszukiwanie w Jl zwraca
  niepełny rozdział 3.
