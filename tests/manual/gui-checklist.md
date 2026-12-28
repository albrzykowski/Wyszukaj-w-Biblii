# CHECKLIST GUI — ręczne testy przed zakończeniem pracy nad interfejsem

Przejdź całą listę przed każdą zmianą w `app/search/static/`. Serwer:
`python -m app.search` (host) albo `docker compose up search` (port 8080).
Na każdym kroku konsola przeglądarki (F12) ma być czysta — bez błędów.

## 1. Wyszukiwanie i tryby

- [ ] Wyszukaj `światło` w trybie `oba` — lista wyników w dwóch kolumnach,
      po prawej rozdział pierwszego trafienia.
- [ ] Zmień tryb na `sens`, potem `słowa` — każda zmiana wysyła zapytanie
      od nowa i wraca do pierwszej strony.
- [ ] Wyszukaj bez polskich znaków (`swiatlo`) — trafienia z podkreśleniami
      kropkowanymi pokazują legendę nad listą; przy trafieniach dokładnych
      legenda znika.
- [ ] Wyszukaj `co` w trybie `słowa` — odmienione formy (np. `czego`, `czym`)
      mają podkreślenia kreskowane z etykietą po najechaniu kursorem;
      legenda z trzema stylami jest widoczna (CR-12).

## 2. Klikanie wyników (regresja BUG-1)

- [ ] Klikaj wyniki z RÓŻNYCH ksiąg i rozdziałów (np. Rdz 1 → Wj 1 → Rdz 2
      → Wj 2) — po każdym kliku prawą kolumnę przeładowuje właściwy
      rozdział, werset jest podświetlony i widoczny.
- [ ] Kliknij dwa razy z rzędu w wyniki z dwóch różnych ksiąg — brak błędu
      `TypeError` w konsoli; rozdział zawsze odpowiada ostatniemu kliknięciu.
- [ ] Lista wyników nie znika i nie przewija się po kliku (Z-S-5).

## 3. Strony wyników

- [ ] Zapytanie z wieloma trafieniami (np. `Bóg` w trybie `słowa`) —
      przejdź na następną stronę i wróć: wyniki, licznik i zaznaczenie
      są spójne (bez luk i powtórzeń).
- [ ] Przyciski „poprzednia/następna strona" wyłączają się na krańcach.
- [ ] Wyniki poniżej progu 10 000 nie mają znaku `+` przy licznikach;
      przy wynikach sięgających progu licznik i pager pokazują `+` (CR-17).

## 4. Odniesienia i stany specjalne

- [ ] `Rdz 1,3` — widok jednokolumnowy, werset 3 podświetlony.
- [ ] `Rdz 200,1` — komunikat o nieistniejącym miejscu z podpowiedzią.
- [ ] `Rdz 1,999` — rozdział otwarty, komunikat o braku wersetu.
- [ ] Puste zapytanie / samo `Enter` — nic się nie psuje.
- [ ] Zatrzymaj bazę (`docker compose stop qdrant`) i wyszukaj — komunikat
      błędu z przyciskiem „spróbuj ponownie"; poprzednie wyniki zostają;
      po uruchomieniu bazy „spróbuj ponownie" działa.

## 5. Filtry

- [ ] Filtr testamentu i księgi zawęża wyniki; zmiana filtra nie czyści
      zapytania; nowe zapytanie nie czyści filtrów (Z-S-5).
