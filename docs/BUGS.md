# BUGS — zarejestrowane błędy

Rejestr błędów znalezionych podczas testowania. Jeden błąd = jedna sekcja;
status aktualizujemy w miejscu (nowe / w naprawie / naprawiony w commit X).

## BUG-1 | 2026-12-27 | Klik w wynik z innej księgi nie przeładowuje rozdziału

- **Status:** NAPRAWIONY (2026-12-27; przyczyna usunięta z kodu, wdwożona
  w kontenerze i potwierdzona przez użytkownika).
- **Objaw:** po wyszukiwaniu „Bóg" w trybie „słowa" lista wyników pokazuje
  fragmenty z kilku ksiąg (pierwszy: Rdz 1). Klik w wynik z Księgi Wyjścia
  (Wj) zaznacza wynik, ALE prawa kolumna dalej pokazuje poprzedni rozdział
  (Rdz 1) — treść rozdziału się nie przeładowuje.
- **Oczekiwanie:** klik na wynik ma pokazać rozdział ostatnio wybranego
  trafienia i podświetlić werset (SPEC-SEARCH W-S-9; Z-S-5).
- **Reprodukcja:** 1) wyszukaj „Bóg", tryb „słowa"; 2) poczekaj na render
  listy i rozdziału Rdz 1 po prawej; 3) kliknij wynik z Wj (np. Wj 1,20).
  W konsoli przeglądarki: `Uncaught (in promise) TypeError: can't access
  property "hidden", $(...) is null` w `renderChapter`.
- **Przyczyna (potwierdzona zgłoszeniem z konsoli):** element podpowiedzi
  `#chapter-hint` leżał WŚROD `#chapter-body`. Pierwsze wyrenderowanie
  rozdziału chowa podpowiedź, a następnie czyści `chapter-body`
  (`textContent = ""`) — czyli USUWA ją z dokumentu. Każde kolejne
  `renderChapter()` wywala się na `$("chapter-hint").hidden = true`
  (element już nie istnieje), zanim cokolwiek narysuje — rozdział zostaje
  stary, a błąd widać tylko w konsoli. Dlatego pierwszy rozdział (Rdz)
  działał, a każdy kolejny już nie.
- **Naprawa:**
  - `index.html`: podpowiedź przeniesiona POZA `#chapter-body`
    (renderowanie rozdziału nie niszczy już własnego wskazania);
  - `app.js`: obronna obsługa brakującego elementu (`if (hint)`), żeby
    stary HTML w cache przeglądarki nie wywoływał krytycznego błędu;
  - dodatkowo (utwardzenie tej samej klasy błędów): `fetchJson` nie odrzuca
    obietnicy (błędy sieci widoczne jako stan „error", W-S-12);
    `ensureChapter` pokazuje komunikaty błędów z przyciskiem „spróbuj
    ponownie" zamiast milczeć; ignorowanie przestarzałych odpowiedzi
    (znacznik żądania); obrona przed `NaN` z `dataset`;
    `Cache-Control: no-cache` na `/` i `/static/*` (stary `app.js` nigdy
    więcej nie zostanie w cache).
