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
| CR-34 | Ujednolicone podkreślenie trafień: pełne w każdym trybie; usunięcie objaśnień podkreśleń z interfejsu | przyjęty, do wdrożenia |

### CR-34 | 2027-01-01 | Ujednolicone podkreślenie trafień: pełne w każdym trybie; usunięcie objaśnień podkreśleń z interfejsu

*(zmiana CR-34 przez użytkownika 2027-01-01 przed wdrożeniem — uproszczenie:
„I don't want to have different styles of underline. Regardless of search
mode I want to have solid underline. Also remove explanation of underlines
from GUI"; poprzednia koncepcja stylu per słowo — ODRZUCONA)*

- **Status:** przyjęty, do wdrożenia.
- **Problem:** podkreślenia mają dwa style (pełne = tryb „dokładnie",
  kreskowane = tryb „formy", CR-12) oraz objaśnienia: legendę nad listą
  i tooltipy na znacznikach. To zbędna złożoność prezentacji; użytkownik
  chce jednego, czytelnego sygnału.
- **Zachowanie docelowe:**
  - podkreślenia trafień: ZAWSZE pełne (solidne), w każdym trybie
    dopasowania („dokładnie" i „formy");
  - usunięte z interfejsu: legenda podkreśleń (blok nad listą wyników)
    oraz tooltipy na znacznikach (atrybut `title`);
  - obszar statusu pozostaje wyłącznie dla komunikatów (błędy, brak
    wyników, podpowiedzi).
- **Mechanizm:**
  - `verify.py`: zakresy bez stylu (powrót do `(matched, [(start, end)])`);
  - `shaping.py`: `underlines_for` bez decyzji o stylu; pole `style`
    znika z kontraktu `underlines` (lista `{start, length}`);
  - frontend (`app.js`): `UNDERLINE_STYLE` i `mark.title` usunięte;
    jeden styl `<mark>`; `styles.css`: reguły `mark.full`/`mark.dashed`
    → jedno podkreślenie; usunięcie bloku legendy (`#legend`,
    `status-legend`) z `index.html` i logiki legendy z `app.js`
    (`showStatus`/`hideStatusIfTransient` bez opcji legendy);
  - testy: e2e — bez asercji legendy/tooltipów, jeden styl; jednostkowe
    verify/shaping — zakresy bez stylu; reguły BUG-3, CR-12, BUG-5
    WYGAŠAJĄ (usunięte wraz z legendą/tooltipami — odnotowane w macierzy
    migracji).
- **Nie zmieniamy:** semantyki dopasowania (tryby, operatory, opcje),
  liczników, paginacji, stanów aplikacji, pracy w URL.
- **Wersja:** 0.17.0 (kontrakt `underlines` traci pole `style`; UI traci
  legendę/tooltipy); commit `feat(cr-34): ...`.
- **Uzasadnienie (antytezy):** styl per słowo (poprzednia koncepcja CR-34)
  — ODRZUCONA przez użytkownika (zbędna złożoność); pozostawienie legendy
  tylko dla trybu „formy" — odrzucone (bez drugiego stylu legenda nie ma
  treści); pozostawienie pola `style` w API „na zapas" — odrzucone (YAGNI).
