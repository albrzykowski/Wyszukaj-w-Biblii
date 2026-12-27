# BUGS — zarejestrowane błędy

Rejestr błędów znalezionych podczas testowania. Jeden błąd = jedna sekcja;
status aktualizujemy w miejscu (nowe / w naprawie / naprawiony w commit X).

## BUG-1 | 2026-12-27 | Klik w wynik z innej księgi nie przeładowuje rozdziału

- **Status:** w naprawie (wdrożone poprawki, czeka na potwierdzenie
  użytkownika w przeglądarce).
- **Objaw:** po wyszukiwaniu „Bóg" w trybie „słowa" lista wyników pokazuje
  fragmenty z kilku ksiąg (pierwszy: Rdz 1). Klik w wynik z Księgi Wyjścia
  (Wj) zaznacza wynik, ALE prawa kolumna dalej pokazuje poprzedni rozdział
  (Rdz 1) — treść rozdziału się nie przeładowuje.
- **Oczekiwanie:** klik na wynik ma pokazać rozdział ostatnio wybranego
  trafienia i podświetlić werset (SPEC-SEARCH W-S-9; Z-S-5).
- **Reprodukcja:** 1) wyszukaj „Bóg", tryb „słowa"; 2) poczekaj na render
  listy i rozdziału Rdz 1 po prawej; 3) kliknij wynik z Wj (np. Wj 1,20).
- **Zbadane:** API zwraca poprawne dane (`GET /api/chapter?book=2&chapter=1`
  → 200, status „ok"); kontener serwuje aktualny `app.js` (sumy kontrolne
  zgodne). Błąd leży po stronie przeglądarki, w ścieżce pobrania rozdziału.
- **Podejrzane miejsca (`app/search/static/app.js`):**
  - `ensureChapter()`: każda odpowiedź nie-„ok" („invalid_ref"/„error")
    oraz odrzucona obietnica `fetch` (błąd sieci) są połykane po cichu —
    brak komunikatu i ponowienia; rozdział zostaje stary;
  - brak zabezpieczenia przed wyścigiem odpowiedzi: wolniejsza odpowiedź
    dla starszego rozdziału może nadpisać nowszą;
  - `onResultClick()`: brak obsługi `NaN` z `Number(dataset...)`;
  - możliwe przyczyny środowiskowe: stary `app.js` w cache przeglądarki
    (brak nagłówków `Cache-Control` na `/static/*`).
- **Plan naprawy:** obsługa stanów błędu w `ensureChapter` (komunikat
  wg W-S-11/12), `.catch()` na łańcuchach `fetch`, ignorowanie przestarzałych
  odpowiedzi (znacznik żądania), obrona przed `NaN`, nagłówki
  `Cache-Control: no-cache` dla plików statycznych; przebudowa obrazu
  i weryfikacja.
