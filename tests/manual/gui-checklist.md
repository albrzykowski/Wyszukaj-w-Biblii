# CHECKLIST GUI — ręczne testy przed zakończeniem pracy nad interfejsem

Przejdź całą listę przed każdą zmianą w `app/search/static/`. Serwer:
`python -m app.search` (host) albo `docker compose up search` (port 8080).
Na każdym kroku konsola przeglądarki (F12) ma być czysta — bez błędów.

## 1. Wyszukiwanie i tryby dopasowania (CR-21)

- [ ] Wyszukaj `światło` (tryb „dokładnie", domyślny) — lista wyników
      w dwóch kolumnach, po prawej rozdział pierwszego trafienia; pełne
      podkreślenia; odmiany („światła") NIE trafiają.
- [ ] Przełącz na „dokładnie bez ogonków" i wyszukaj `swiatlo` — te same
      trafienia co `światło` w tym trybie; wielkość liter nadal znacząca.
- [ ] Przełącz na „formy" i wyszukaj `światło` — odmiany („światła",
      „światłem") też trafiają; podkreślenia kreskowane z etykietą
      po najechaniu kursorem; legenda z dwoma stylami widoczna (CR-12).
- [ ] Przełącz na „formy bez ogonków" i wyszukaj `swiatlo` — odmiany
      trafiają; forma odmieniona bez ogonków może nie trafić (znane
      ograniczenie lematyzatora).
- [ ] Checkbox „bez rozróżniania wielkości liter" jest widoczny TYLKO przy
      trybach „dokładnie" i „dokładnie bez ogonków"; zaznaczony: `NA
      POCZĄTKU` trafia „Na początku". Zmiana trybu/opcji wysyła zapytanie
      od nowa i wraca do pierwszej strony.
- [ ] Plakietki trybów nie występują (CR-21); powód trafienia pokazują
      podkreślenia.

## 2. Klikanie wyników (regresja BUG-1)

- [ ] Klikaj wyniki z RÓŻNYCH ksiąg i rozdziałów (np. Rdz 1 → Wj 1 → Rdz 2
      → Wj 2) — po każdym kliku prawą kolumnę przeładowuje właściwy
      rozdział, werset jest podświetlony i widoczny.
- [ ] Kliknij dwa razy z rzędu w wyniki z dwóch różnych ksiąg — brak błędu
      `TypeError` w konsoli; rozdział zawsze odpowiada ostatniemu kliknięciu.
- [ ] Lista wyników nie znika i nie przewija się po kliku (Z-S-5).

## 3. Strony wyników

- [ ] Zapytanie z wieloma trafieniami (np. `Bóg` w trybie „dokładnie") —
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
