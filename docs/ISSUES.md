# ISSUES — drobne problemy, UX i obserwacje

Rejestr drobnych problemów znalezionych podczas testów (2026-12-27
pentest). Jeden wpis = jedna sekcja; status: otwarte / do decyzji /
naprawione (w commit X). To NIE jest lista zadań: awans wpisu na błąd
i naprawę = decyzja użytkownika + osobny plan.

## ISSUE-1 | 2026-12-27 | Ciche fallbacki API: mode i testament

- **Status:** otwarte — do decyzji.
- **Klasa:** drobny / UX / spójność API.
- **Opis:** nieznany `mode` (np. „słowo", „bogus") cicho staje się `oba`
  (Z-S-6 dotyczy BRAKU trybu, nie wartości błędnej); nieznany albo
  zapisany małymi literami `testament` („nowy testament") jest cicho
  IGNOROWANY — filtr odpada (potwierdzone: 39 trafień zamiast
  „no_matches").
- **Skutek:** literówka daje cicho inne wyniki; użytkownik nie wie,
  że filtr nie zadziałał.
- **Opcje do decyzji:** (a) HTTP 400 dla nieznanych wartości, (b)
  ignorowanie z polem `warnings` w odpowiedzi, (c) normalizacja
  wielkości liter + błąd dla naprawdę nieznanych.
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-2 | 2026-12-27 | Licznik GUI zawsze w liczbie mnogiej

- **Status:** otwarte — do decyzji.
- **Klasa:** drobny / UX / język interfejsu.
- **Opis:** górny licznik zawsze pisze „znaleziono: N wersetów w M
  fragmentach" — dla 1 trafienia: „znaleziono: 1 wersetów w 1
  fragmentach". Etykiety fragmentów mają poprawną polską odmianę
  (backend: „1 trafienie"), licznik nie.
- **Naprawa (propozycja):** odmiana po stronie frontendu (1 werset /
  2-4 wersety / w fragmencie / w fragmentach) albo gotowe pola z
  backendu (DRY jak w etykietach fragmentów).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-3 | 2026-12-27 | Długie zapytanie łamie budżet czasu D-S-7

- **Status:** otwarte — do decyzji.
- **Klasa:** wydajność / bezpieczeństwo użycia.
- **Opis:** zapytanie 5000 znaków → ~23 s odpowiedzi (embedding BGE-M3 na
  CPU); budżet D-S-7 (2 s) jest „bezwzględny, niezależny od
  konfiguracji". Ponadto długie zapytanie to prosty sposób na
  przeciążenie serwera.
- **Opcje do decyzji:** (a) limit długości zapytania (np. 500 znaków) po
  stronie API z jasnym komunikatem, (b) skrócenie z informacją,
  (c) brak działania (użycie lokalne, jeden użytkownik).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-4 | 2026-12-27 | `page=0/-5/abc` cicho staje się stroną 1

- **Status:** otwarte — do decyzji.
- **Klasa:** drobny / UX / spójność API.
- **Opis:** nieprawidłowy numer strony jest cicho normalizowany do 1
  (obronne `_positive_int`); brak sygnału dla wywołującego.
  Specyfikacja (W-S-13/D-S-1) nie definiuje błędnego numeru strony.
- **Opcje do decyzji:** (a) zachować normalizację i udokumentować,
  (b) HTTP 400.
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-5 | 2026-12-27 | `/favicon.ico` → 404 (szum w konsoli)

- **Status:** otwarte — do decyzji.
- **Klasa:** kosmetyka.
- **Opis:** przeglądarka żąda favicony przy każdym uruchomieniu strony;
  brak pliku → 404 w konsoli i w logach serwera.
- **Opcje do decyzji:** (a) `link rel="icon"` z data URI, (b) plik
  favicony w statycznych, (c) zignorować.
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-6 | 2026-12-27 | „Security Error: … may not load or link to file:///"

- **Status:** otwarte — obserwacja.
- **Klasa:** obserwacja środowiskowa.
- **Opis:** podczas testów ręcznych przeglądarka zgłosiła „Security
  Error: Content at http://localhost:8080/ may not load or link to
  file:///". Serwowany HTML/JS zawiera ZERO odwołań do `file:`
  (sprawdzone greppem i sumami kontrolnymi); błąd nie jest
  odtwarzalny z naszej strony.
- **Hipoteza:** stara karta przeglądarki / wcześniejsza sesja pliku
  lokalnego / rozszerzenie przeglądarki.
- **Działanie:** brak po naszej stronie; monitorować (jeśli wróci —
  prosić użytkownika o zrzut Network/Console).

## ISSUE-7 | 2026-12-27 | Widok rozdziału z 0 wersetami (księgi nie ma w indeksie)

- **Status:** otwarte — obserwacja / do decyzji.
- **Klasa:** obserwacja (artefakt bazy testowej) / UX.
- **Opis:** odniesienia do ksiąg nieobecnych w indeksie (`1 J 3,16`,
  `Rdz 50,26` na bazie testowej Rdz 1-2 + Wj 1-2) → status
  „chapter_view" z PUSTĄ listą wersetów i komunikatem „w tym rozdziale
  nie ma takiego wersetu" — komunikat mylący (brakuje całego rozdziału,
  nie wersetu). Spec (W-S-2 krok 5) definiuje tylko rozdział poza
  zakresem i werset poza zakresem; stan „księgi nie ma w indeksie" jest
  niezdefiniowany.
- **Opcje do decyzji:** (a) dedykowany komunikat, gdy rozdział ma 0
  wersetów (np. „tego miejsca nie ma w indeksie"), (b) zostawić (znika
  z pełnym korpusem). Wprowadzenie nowego stanu API dotykałoby D-S-1
  (zmiana specyfikacji → CR).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-8 | 2026-12-27 | Nieaktualny komunikat błędu po udanej operacji

- **Status:** otwarte — do decyzji.
- **Klasa:** UX (spec milczy: W-S-12 nie definiuje czyszczenia błędu po
  sukcesie — brak naruszenia litery specyfikacji).
- **Opis:** nieudane wczytanie rozdziału pokazuje „Baza danych jest
  niedostępna. Spróbuj ponownie." (poprawnie); po następnym UDANYM
  wczytaniu (klik „spróbuj ponownie" albo klik w inny wynik) komunikat
  błędu ZOSTAJE na ekranie obok poprawnie wyświetlonej treści.
- **Przyczyna:** `hideStatusIfTransient()` celowo zachowuje statusy
  z błędem/podpowiedziami — także po sukcesie, który je unieważnia.
  Potwierdzone testem jsdom.
- **Naprawa (propozycja):** po sukcesie `ensureChapter` czyści status,
  gdy aktualny status to błąd (sukces unieważnia komunikat o awarii);
  zachować legendę/podpowiedzi (BUG-5 pokrywa legendę).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-9 | 2026-12-27 | Zmiana trybu przy pustym polu wyszukiwania — niespójny stan

- **Status:** otwarte — do decyzji.
- **Klasa:** drobny / UX (duch Z-S-5: widoczny stan ma odpowiadać
  rzeczywistości).
- **Opis:** przy pustym polu wyszukiwania klik w tryb aktywuje przycisk
  i zmienia `state.mode`, ale NIE wysyła zapytania (submitSearch
  przerywa na pustym zapytaniu). Wyświetlone wyniki pochodzą ze STAREGO
  trybu — interfejs sugeruje nowy tryb bez przeładowania listy.
  Potwierdzone testem jsdom (0 zapytań /api/search).
- **Opcje do decyzji:** (a) przy pustym polu nie zmieniać trybu
  (przycisk wraca), (b) ponowić OSTATNIE zapytanie w nowym trybie,
  (c) zostawić (użytkownik i tak musi wpisać zapytanie).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).
