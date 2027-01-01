# CHECKLIST GUI — ręczne testy przed zakończeniem pracy nad interfejsem

Przejdź całą listę przed każdą zmianą w `app/search/static/`. Serwer:
`python -m app.search` (host) albo `docker compose up search` (port 8080).
Na każdym kroku konsola przeglądarki (F12) ma być czysta — bez błędów.

## 1. Wyszukiwanie i tryby dopasowania (CR-23/CR-24)

- [ ] CR-24: zmiana trybu/opcji/filtra NIE wysyła zapytania — tylko
      aktualizuje stan; wyniki odświeża wyłącznie przycisk „Szukaj"
      (albo Enter w polu zapytania); lista pokazuje wyniki ostatniego
      potwierdzonego zapytania; paginacja bez zmian.
- [ ] Wyszukaj `ziemia` (tryb „dokładnie", domyślny) — lista wyników
      w dwóch kolumnach, po prawej rozdział pierwszego trafienia; pełne
      podkreślenia; odmiany („ziemi", „ziemię") NIE trafiają.
- [ ] Zaznacz „bez rozróżniania wielkości liter" i potwierdź — `ZIEMIA`
      trafia „ziemia".
- [ ] Zaznacz „bez ogonków" i potwierdź — `ziemie` trafia „ziemię"
      (symetrycznie); wielkość liter nadal znacząca.
- [ ] Przełącz na „formy" i potwierdź — odmiany („ziemi", „ziemię")
      też trafiają; podkreślenia jednolite (pełne) w obu trybach,
      bez legendy i bez dymków (CR-34).
- [ ] CR-27: w trybie „formy" oba pola wyboru zostają WIDOCNE, lecz
      zablokowane (wyszarzone, kursor „zabroniony"): „bez rozróżniania
      wielkości liter" zaznaczone, „bez ogonków" odznaczone.
- [ ] CR-27: zaznacz opcje w trybie „dokładnie", przejdź „formy" i z powrotem
      — oba pola są aktywne i zachowują wybór użytkownika; wyszukiwanie w
      trybie „formy" nie wysyła parametrów opcji (w Network brak
      `ignore_case`/`ignore_diacritics`).
- [ ] CR-28: każdy werset listy wyników ma etykietę procentową trafności
      (najlepszy wynik zapytania = 100 %) z podpowiedzią po najechaniu;
      widok rozdziału (prawa kolumna) etykiet nie ma; ten sam werset ma
      ten sam procent na każdej stronie wyników.

## 2. Klikanie wyników (regresja BUG-1)

- [ ] Klikaj wyniki z RÓŻNYCH ksiąg i rozdziałów (np. Rdz 1 → Wj 1 → Rdz 2
      → Wj 2) — po każdym kliku prawą kolumnę przeładowuje właściwy
      rozdział, werset jest podświetlony i widoczny.
- [ ] Kliknij dwa razy z rzędu w wyniki z dwóch różnych ksiąg — brak błędu
      `TypeError` w konsoli; rozdział zawsze odpowiada ostatniemu kliknięciu.
- [ ] CR-29: zaznaczony werset ma tylko ramkę i tło — brak nakładki
      „wynik wybrany"; tekst wersetu i sąsiadów nie jest zasłonięty.
- [ ] Lista wyników nie znika i nie przewija się po kliku (Z-S-5).

## 3. Strony wyników

- [ ] Zapytanie z wieloma trafieniami (np. `ziemi` w trybie „dokładnie") —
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

## 6. Wybór Biblii (CR-26)

- [ ] Selekt „Biblia" (pierwszy z lewej, przed Testamentem i Księgą) jest
      wypełniony z `/api/bibles` (SNP 2018, BG1875); po otwarciu strony
      wybrany jest pierwszy przekład.
- [ ] Zmiana wyboru Biblii NIE wysyła zapytania (CR-24) — tylko stan;
      wyniki odświeża wyłącznie „Szukaj"/Enter.
- [ ] Wyszukaj w SNP 2018, przełącz na BG1875 i potwierdź — wyniki, liczniki
      i rozdział pochodzą z wybranego przekładu.
- [ ] W narzędziach deweloperskich (F12 → Network) żądania `/api/search`
      i `/api/chapter` zawsze zawierają parametr `bible=`.

## 7. Operatory boolowskie (CR-30)

- [ ] `ziemi AND drzewa` — tylko wersety z oboma słowami; oba podkreślone.
- [ ] `ziemi AND NOT drzewa` — wersety z „ziemi" bez „drzewa"; podkreślona
      tylko „ziemi".
- [ ] `syn OR córka` — suma wyników (włącznie: wersety z oboma
      słowami też trafiają).
- [ ] `ziemi OR NOT drzewa` — wszystko poza wersetami z „drzewa"
      bez „ziemi"; trafienia z samego `NOT` bez podkreśleń.
- [ ] `"AND" OR ziemia` — szuka słowa „AND", nie operatora; `"ziemia"`
      daje to samo co `ziemia`.
- [ ] Małe litery nie są operatorami: `ziemia and woda` to fraza
      sąsiednia (tu: brak wyników).
- [ ] Błędy składni (`NOT ziemia`, `ziemia NOT drzewa`, `"On`,
      `ziemia AND`) → komunikat błędu (HTTP 400) w obszarze statusu.

## 8. Udostępnialne URL-e (CR-31)

- [ ] Po wyszukaniu adres w pasku zawiera `q=` (i pozostałe parametry
      stanu); domyślne wartości (`match=exact`, `page=1`, brak filtrów)
      nie trafiają do adresu.
- [ ] Zmiana strony dopisuje `page=` jako NOWY wpis historii: Wstecz
      wraca do poprzedniej strony/wyszukiwania i odtwarza wyniki.
- [ ] Klik w wynik dopisuje `sel=` do bieżącego adresu bez nowego wpisu
      historii; skopiowany link prowadzi do zaznaczonego wersetu.
- [ ] Otwórz skopiowany link w nowej karcie — formularz wypełniony,
      wyszukiwanie wykonane automatycznie, rozdział i werset otwarte.
- [ ] Link z błędnymi parametrami (`page=abc`, `sel=x,y`) nie psuje
      strony — wyszukiwanie startuje od strony 1.
- [ ] „Kopiuj link" kopiuje adres (komunikat potwierdzenia); po HTTPS
      poza localhost (brak Clipboard API) pojawia się pole z adresem
      do ręcznego skopiowania — brak cichej porażki.
- [ ] Przed pierwszym wyszukiwaniem „Kopiuj link" jest nieaktywne.

## 9. Porównanie przekładów (CR-32)

- [ ] Nawigacja „Szukaj | Porównaj" działa w obie strony; „Szukaj"
      wraca z zachowanym zapytaniem (wyniki odtworzone automatycznie).
- [ ] Wybór dwóch przekładów, księgi i rozdziału; „Pokaż" wyświetla
      tabelę `Wers | przekład 1 | przekład 2` (wers w wers).
- [ ] Werset obecny tylko w jednym przekładzie ma „— brak —" po drugiej
      stronie; brak znaczników różnic.
- [ ] Zmiana wyboru NIE odświeża tabeli (CR-24) — dopiero „Pokaż".
- [ ] BUG-9: zaraz po otwarciu strony lista rozdziałów jest wypełniona
      dla domyślnej księgi; „Pokaż" bez wyboru pokazuje komunikat
      („Wybierz księgę i rozdział."), nie milczy.
- [ ] Adres po „Pokaż" zawiera `bible1/bible2/book/chapter`; otwarcie
      go w nowej karcie odtwarza porównanie; Wstecz wraca.
- [ ] Zatrzymaj bazę i spróbuj porównania — komunikat błędu, tabela
      zostaje; po uruchomieniu bazy „Pokaż" działa.

## 10. Strony informacyjne (CR-37)

- [ ] Strona wyszukiwania ma odnośniki „Bibles" i „Help"; strona
      porównania — tylko „Bibles" (bez „Help").
- [ ] „Bibles" otwiera stronę `/bibles` po angielsku: tabela główna
      (9 przekładów), metadane modułów (Details), uwagi i przypisy.
- [ ] „Help" otwiera stronę `/help` po angielsku: tryby, operatory
      AND/OR/NOT, opcje, przeglądanie, stronicowanie, porównanie.
- [ ] Nawigacja działa w obie strony (Search/Porównaj z obu stron
      informacyjnych); adresy bez rozszerzeń (CR-36).
