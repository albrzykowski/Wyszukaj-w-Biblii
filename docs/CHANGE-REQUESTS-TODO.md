# CHANGE-REQUESTS-TODO — zgłoszenia do wdrożenia

Jedno zgłoszenie = jedna sekcja; **status aktualizujemy w miejscu**,
a przy zmianie statusu przenosimy sekcję między
`CHANGE-REQUESTS-TODO.md` i `CHANGE-REQUESTS-DONE.md` i odświeżamy
indeksy w obu plikach. Numery ID są globalnie unikalne i nieodnawialne.
Treści sekcji CR nie edytujemy (zmienia je użytkownik).

Baza: `docs/CHANGE-REQUESTS-TODO.md` (do wdrożenia) ·
`docs/CHANGE-REQUESTS-DONE.md` (wdrożone / cofnięte) · rejestr błędów:
`docs/BUGS-TODO.md` / `docs/BUGS-DONE.md`.

Statusy i zasada zmiany statusu: patrz `AGENTS.md` („Register statuses").

## Indeks

| ID | Tytuł | Status |
|-----|-------|--------|
| CR-32 | Porównanie przekładów wers w wers (osobna strona) | przyjęty, do wdrożenia |

### CR-32 | 2026-12-30 | Porównanie przekładów wers w wers (osobna strona)

*(zgłoszone przez użytkownika 2026-12-30: „I want to store multiple Bibles
editions (available in data/) in a way that will easly allow me to make
a comparions of them. So in example I can select compare Edition1 and
Edition2, than i must select Book and chapter and I see verse to verse
comparition in table"; decyzje z dyskusji: 8 przekładów jako podzbiory
Rdz/Wj 1-2, dokładnie 2 przekłady, tabela bez znaczników różnic,
fizyczny podział na dwie strony z nawigacją, Qdrant jako jedyne
źródło danych)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr32-verse-comparison.md` poza repo); **nie wdrożony** na życzenie
  użytkownika (2026-12-30).
- **Zależność:** wymaga **CR-26** (osobne kolekcje `bible_<id>`,
  `/api/bibles`, parametr `bible`, pole `bible` w payload).
- **Zachowanie:** w GUI nawigacja **„Szukaj" | „Porównaj"** między
  dwiema stronami. Na stronie porównania użytkownik wybiera
  **dokładnie dwa przekłady**, potem Księgę i rozdział; widzi tabelę
  `Wers | <Przekład 1> | <Przekład 2>` — wiersz na werset, **bez**
  znaczników różnic i word-diff (tylko tekst obok siebie). Werset
  obecny tylko w jednym przekładzie → pusta komórka z placeholderem
  (np. `— brak —`); scalanie po numerze wersu `(book, chapter, verse)`.
- **Dane:** na start **wszystkie 8 modułów z `data/`** (BG1875, Wujek
  1599, Poznańska, Tysiąclecia, Warszawska, Warszawsko-Praska, NBG,
  PUBG), lecz **tylko podzbiory Rdz 1-2 + Wj 1-2** (analogicznie do
  `Polish2018Bible-book1-2-ch1-2.xml`, gitignored): konwersja przez
  `app/convert` (CR-18) → wycięcie podzbioru → load z `--bible=<id>`.
  Pełne moduły ładowane na żądanie.
- **Źródło prawdy / brak nowego silnika:** **wyłącznie Qdrant** —
  istniejący odczyt rozdziału z dwóch kolekcji per przekład i scalanie
  w backendzie. Nie dodajemy SQLite ani nie czytamy plików źródłowych
  w czasie zapytania (drugie źródło prawdy, rozjazd przy przebudowie,
  zależność od plików gitignored).
- **API:** nowy endpoint `GET /api/compare?bible1=&bible2=&book=&chapter=`
  — walidacja obu przekładów (nieznany/brakujący → HTTP 400),
  dwóch rozdziałów i scalenie deterministyczne po numerze wersu:
  `{verse, text1, text2, in1, in2}` (posortowane po `verse`).
- **GUI (podział na strony, decyzja użytkownika):**
  `index.html` + `app.js` (Szukaj, bez zmian logiki) oraz nowe
  `compare.html` + `compare.js` (Porównaj); wspólne `common.js`
  (`fetchJson`, walidacje, render selektów Biblii/Księgi/Rozdziału)
  i `styles.css`. Stały nagłówek z linkami **„Szukaj" | „Porównaj"**
  na obu stronach. URL porównania:
  `compare.html?bible1=…&bible2=…&book=…&chapter=…`; link „Szukaj"
  zachowuje query string z CR-31, więc powrót odtwarza listę wyników
  przez auto-search (re-fetch zaakceptowany jako cena podziału).
  CR-31 dla `index.html` bez zmian; reguły GUI (BUG-1/5/6/7/10)
  bez zmian; konwencja statyki w `app/search/` uzupełniona o nowe pliki.
- **Testy:** unit (scalanie dopasowanie/tylko-w-1/tylko-w-2,
  sortowanie, walidacje 400), acceptance (`GET /api/compare` na
  małych kolekcjach, determinizm, spójność z `/api/chapter`,
  `GET /api/bibles`), jsdom (tabela, placeholdery, odtworzenie z
  URL-a, nawigacja; bez regresji wyszukiwania), checklist manualny,
  ruff + unit + acceptance + rebuild i smoke live.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0),
  CR-29 (0.13.1), CR-30 (0.14.0), CR-31 (0.15.0) → **0.16.0**;
  commit `feat(cr-32): ...`.
- **Antytezy:** jedno HTML z przełącznikiem widoku (odrzucone przez
  użytkownika na rzecz fizycznego podziału stron; koszt: re-fetch
  stanu wyszukiwania przy powrocie i wyodrębnienie `common.js`);
  osobna baza SQLite / odczyt plików źródłowych (podwójne źródło
  prawdy); scalanie w GUI przez dwa `/api/chapter` (backend waliduje
  i scala, W-S-7); word-diff / znaczniki różnic / 3+ przekłady
  (odrzucone przez użytkownika, YAGNI).
