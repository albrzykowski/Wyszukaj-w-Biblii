# ISSUES — drobne problemy, UX i obserwacje

Rejestr drobnych problemów znalezionych podczas testów (2026-12-27
pentest). Jeden wpis = jedna sekcja; status: otwarte / do decyzji /
naprawione (w commit X). To NIE jest lista zadań: awans wpisu na błąd
i naprawę = decyzja użytkownika + osobny plan.

## ISSUE-1 | 2026-12-27 | Ciche fallbacki API: mode i testament

- **Status:** naprawione (2026-12-27; decyzja: opcja (c) — normalizacja
  wielkości liter/ogonków dla `mode` i `testament`, nieznane wartości →
  HTTP 400 z komunikatem; GUI pokazuje komunikat i „spróbuj ponownie").
- **Klasa:** drobny / UX / spójność API.
- **Opis (przed naprawą):** nieznany `mode` (np. „słowo", „bogus") cicho
  stawał się `oba` (Z-S-6 dotyczy BRAKU trybu, nie wartości błędnej);
  nieznany albo zapisany małymi literami `testament` („nowy testament")
  był cicho IGNOROWANY — filtr odpadał (potwierdzone: 39 trafień zamiast
  „no_matches").
- **Skutek:** literówka daje cicho inne wyniki; użytkownik nie wie,
  że filtr nie zadziałał.
- **Opcje do decyzji:** (a) HTTP 400 dla nieznanych wartości, (b)
  ignorowanie z polem `warnings` w odpowiedzi, (c) normalizacja
  wielkości liter + błąd dla naprawdę nieznanych.
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-2 | 2026-12-27 | Licznik GUI zawsze w liczbie mnogiej

- **Status:** naprawione (2026-12-27; odmiana po stronie frontendu —
  `formatPlural` w `app.js`, zasady identyczne jak w etykietach
  fragmentów backendu; test jsdom).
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

- **Status:** naprawione (2026-12-27; decyzja: opcja (a) — limit
  `max_query_length = 500` w konfiguracji (D-S-10), dłuższe zapytanie →
  HTTP 400 z komunikatem „Zapytanie jest zbyt długie"; zapytanie o długości
  dokładnie 500 przechodzi).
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

- **Status:** naprawione (2026-12-27; decyzja: opcja (b) — ścisła
  walidacja: `page` musi być liczbą całkowitą ≥ 1, inaczej HTTP 400
  (spójnie z ISSUE-1/ISSUE-3); brak parametru = strona 1; wielka, ale
  poprawna liczba pozostaje poprawna → „no_matches").
- **Opis:** nieprawidłowy numer strony jest cicho normalizowany do 1
  (obronne `_positive_int`); brak sygnału dla wywołującego.
  Specyfikacja (W-S-13/D-S-1) nie definiuje błędnego numeru strony.
- **Opcje do decyzji:** (a) zachować normalizację i udokumentować,
  (b) HTTP 400.
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).

## ISSUE-5 | 2026-12-27 | `/favicon.ico` → 404 (szum w konsoli)

- **Status:** naprawione (2026-12-27; decyzja: opcja (a) — `link
  rel="icon"` z data URI (SVG) w `index.html`; przeglądarka nie żąda już
  `/favicon.ico`).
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

- **Status:** naprawione (2026-12-27; decyzja: opcja (a) — dedykowany
  komunikat „tego miejsca nie ma w indeksie", gdy rozdział ma 0 wersetów;
  bez nowego stanu API — „chapter_view" z notą, zgodnie z D-S-1).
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

- **Status:** naprawione (2026-12-27; decyzja: wyczyszczenie błędu po
  sukcesie — udane wczytanie rozdziału unieważnia komunikat o awarii
  (`hideStatusIfTransient`); legenda/podpowiedzi zachowują swoje reguły
  (BUG-5); test jsdom).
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

- **Status:** naprawione (2026-12-27; decyzja: opcja (a) — przy wynikach
  na ekranie i pustym polu zmiana trybu jest no-op (tryb, który dał
  wyniki, pozostaje aktywny); na świeżej stronie (bez zapytania)
  wyprzedzający wybór trybu działa; testy jsdom).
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

## ISSUE-10 | 2026-12-27 | Trafienie lematyczne bez podkreślenia (niewidoczny powód trafienia)

- **Status:** otwarte — do decyzji (naprawa wymaga zmiany W-S-8 → CR).
- **Klasa:** luka w specyfikacji / UX (sprzeczność z duchem Z-S-3).
- **Szczegółowy opis:** zapytanie `co` (tryb `słowa`) zwraca m.in.
  Wj 2,12 („Rozejrzał się więc dookoła… po czym zagrzebał go w piasku")
  i Rdz 2,3 („Pobłogosławił On siódmy dzień… czego dokonał w swoim
  twórczym działaniu") z plakietką „słowa" i PUSTYMI podkreśleniami
  (`underlines=[]`) — w tekście nie widać żadnego powodu trafienia.
  Większość innych trafień na „co" ma pełne podkreślenia (słowo „co"
  występuje tam dosłownie); problem dotyczy wyłącznie trafień, które
  pasują TYLKO przez lemat.
- **Dlaczego w ogóle pasują (to jest poprawne):** indeks `bm25_lemma`
  (W-S-4) jest budowany z lematów spaCy; dowód z pola `text_lemma`
  prawdziwego indeksu: Wj 2,12 „…po **co** zagrzebać on…" („czym" →
  lemat „co"); Rdz 2,3 „…po to , **co** dokonać…" („czego" → lemat
  „co"). Zapytanie „co" (lemat „co") trafia w nie przez odmienione
  formy — dokładnie jak obiecuje pojęcie „Lemat" w słowniku
  specyfikacji („zapytanie w `bm25_lemma` znajduje wszystkie odmiany
  słowa").
- **Dlaczego brak podkreślenia (to jest luka):** W-S-8 definiuje tylko
  dwa style: pełne (słowo dokładne) i kropkowane (po uproszczeniu
  ASCII). Trafienie lematyczne nie jest ani dokładne („czego" ≠ „co"),
  ani ascii-fold („czego" folduje się do „czego") → nie dostaje ŻADNEGO
  stylu. `shaping.underlines_for` zna tylko dokładność i fold.
- **Dlaczego to problem:** Z-S-3 — „Każdy wynik pokazuje powód
  trafienia: plakietka trybu i podkreślone słowa". Plakietka jest,
  powód niewidoczny; użytkownik pyta „dlaczego?" (zdarzyło się).
- **Opcje do decyzji:** (a) **CR-4** — trzeci styl podkreślenia dla
  trafień lematycznych (np. kreskowany), rozszerzenie legendy i
  tooltipów; backend: `shaping` sparuje lematy zapytania z formami
  powierzchniowymi wersetu (payload ma `text_lemma`, D-1) i podkreśli
  „czego"/„czym"; (b) zostawić wg litery W-S-8 (dwa style), (c)
  udokumentować ograniczenie w interfejsie.
- **Naprawa:** brak (oczekuje na decyzję; przy opcji (a) osobny plan
  CR-4 i osobny cykl wdrożenia).

## ISSUE-11 | 2026-12-28 | Zapytanie bez znaków słownych (tylko interpunkcja) zwraca trafienia gęste

- **Status:** otwarte — do decyzji.
- **Klasa:** drobny / UX / luka specyfikacji (W-S-3 nie definiuje zapytania
  bez znaków słownych).
- **Opis:** zapytanie `  ,,  ` (tylko przecinki, bez żadnego znaku słowa)
  przechodzi przez cały proces: normalizacja daje `,,` (niepuste), więc
  liczone są wektory i wykonywane zapytanie; realny BGE-M3 daje kosinus
  ≥ 0.4 (próg CR-3) dla 15 wersetów — użytkownik dostaje 15 trafień
  „sens" na zapytanie bez ani jednego słowa. Niespójnie: inne znaki
  interpunkcyjne (`---`, `...`, `???`) dają poprawnie „no_matches"
  (słaby kosinus po progu CR-3).
- **Zmierzono (pentest końcowy 2026-12-28):** `  ,,  ` → ok/results,
  counts = {verses: 15, fragments: 4}, plakietka „sens"; `---` →
  no_matches; `!!!` → ok, 2 trafienia.
- **Opcje do decyzji:** (a) zapytanie bez żadnego znaku słownego
  (`\w`) → od razu „no_matches" (spójne z traktowaniem białych znaków),
  (b) wyżej ustawić próg CR-3 (nie rozwiązuje przypadku w pełni),
  (c) zostawić (deterministyczne; licznik mówi prawdę).
- **Naprawa:** brak (oczekuje na decyzję; wtedy osobny plan).
