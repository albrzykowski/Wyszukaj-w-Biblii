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
| CR-37 | Dwie nowe strony: lista przekładów (z BIBLES.md) i instrukcja wyszukiwania, obie po angielsku | przyjęty, do wdrożenia |

### CR-37 | 2027-01-01 | Dwie nowe strony: lista przekładów (z BIBLES.md) i instrukcja wyszukiwania, obie po angielsku

*(zgłoszone przez użytkownika 2027-01-01: "I want two additional sites:
1) contains the list of Bibles as described in BIBLES.md; 2) the page
that explains how to search for a non-technical user. Both in English.
The search-help link should be visible only on the search page, not on
the compare page". Doprecyzowane przez użytkownika: adresy /bibles
i /help; link do listy przekładów widoczny na obu stronach; cała treść
BIBLES.md po angielsku)*

- **Status:** przyjęty, do wdrożenia.
- **Cel:** dwie nowe strony informacyjne, obie wyłącznie po angielsku
  (odrębne od polskiego GUI):
  1. `/bibles` — lista przekładów: pełna treść BIBLES.md po angielsku
     (tabela główna, metadane modułów z tabeli `Details`, uwagi
     i przypisy).
  2. `/help` — instrukcja wyszukiwania dla użytkownika nietechnicznego:
     tryby dopasowania (exact / forms), operatory AND / OR / NOT,
     opcje (ignore case, ignore diacritics), puste zapytanie =
     przeglądanie, porównywanie przekładów, stronicowanie i liczniki
     (w tym oznaczenie „+" przy licznikach ograniczonych do 10 000),
     podkreślenia trafień.
- **Zachowanie docelowe:**
  - `GET /bibles` i `GET /help` — nowe trasy bez rozszerzeń
    (konwencja CR-36), serwowane z `no-cache` jak pozostałe statyki;
  - link do `/help` widoczny WYŁĄCZNIE na stronie wyszukiwania (`/`),
    nie na stronie porównania;
  - link do `/bibles` widoczny na obu stronach (wyszukiwanie
    i porównanie);
  - czysty HTML/CSS bez frameworków, spójne z obecnym stylem GUI.
- **Nie zmieniamy:** kontraktu API, semantyki wyszukiwania, istniejących
  stron i adresów, języka GUI (polski).
- **Testy:** unit API (trasy 200 + `no-cache`), e2e: link „Help”
  obecny na `/` i nieobecny na `/compare`; link „Bibles” obecny na obu
  stronach; nawigacja między stronami; treść stron (nagłówki sekcji);
  README (nowe adresy), checklist manualny.
- **Wersja:** 0.18.0 (nowe funkcje UI); commit `feat(cr-37): ...`.
- **Uzasadnienie (antytezy):** generowanie strony z BIBLES.md w czasie
  działania aplikacji — odrzucone (BIBLES.md jest po polsku i poza
  aplikacją; treść stron jest statyczna); tłumaczenie całego GUI
  na angielski — poza zakresem zgłoszenia; dynamiczna lista przekładów
  z API — YAGNI (lista zmienia się bardzo rzadko); jeden wspólny link
  „Info” do obu stron — odrzucone (użytkownik zażądał osobnych stron
  o różnej widoczności).
