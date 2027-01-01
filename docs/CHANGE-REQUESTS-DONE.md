# CHANGE-REQUESTS-DONE — zrealizowane i cofnięte zgłoszenia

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
| CR-1 | Odporność na brak ogonków (pole `text_ascii`, indeks `bm25_ascii`) | wdrożony |
| CR-2 | Szybkie ładowanie i widoczny postęp (partie, równoległość, postęp) | wdrożony |
| CR-3 | Próg podobieństwa dla trafień gęstych (tryby `sens`/`oba`) | wdrożony |
| CR-4 | Walidacja parametrów żądania (mode, testament) | wdrożony wstecznie |
| CR-5 | Licznik wyników z polską odmianą | wdrożony wstecznie |
| CR-6 | Limit długości zapytania | wdrożony wstecznie |
| CR-7 | Ścisła walidacja numeru strony | wdrożony wstecznie |
| CR-8 | Ikona favikony w interfejsie | wdrożony wstecznie |
| CR-9 | Komunikat dla miejsca nieobecnego w indeksie | wdrożony wstecznie |
| CR-10 | Sukces czyści komunikat niepowodzenia | wdrożony wstecznie |
| CR-11 | Zmiana trybu przy pustym polu wyszukiwania | wdrożony wstecznie |
| CR-12 | Trzeci styl podkreślenia dla trafień lematycznych | wdrożony |
| CR-13 | Zapytanie bez znaków słownych → „no_matches" | wdrożony |
| CR-14 | Wektor gęsty z oryginalnego zapytania; próg decyduje o plakietkach | wdrożony |
| CR-15 | Usunięcie „szukaj w rozdziale" | wdrożony |
| CR-16 | Jedno zapytanie rankingowe zamiast limit/offset i osobnego zliczania | wdrożony wstecznie |
| CR-17 | Znak dolnego oszacowania liczników (próg głębokości 10 000) | wdrożony |
| CR-18 | Konwerter modułów MyBible (SQLite) na XML korpusu | wdrożony (2026-12-28) |
| CR-19 | Czasowe cofnięcie wyszukiwania sens/oba i embeddings (zostaje tryb słowa) | wdrożony (2026-12-28) |
| CR-20 | Jedna warstwa testów na zachowanie + redukcja boilerplate'u | wdrożony (`d68d654`) |
| CR-21 | Cztery tryby dopasowania twardego (parametr `match`), opcja wielkości liter, przebudowa kolekcji | wdrożony (2026-12-28) |
| CR-23 | Dwa tryby dopasowania: „dokładnie" i „formy"; „dokładnie" z dwiema opcjami | wdrożony (2026-12-28) |
| CR-25 | Przepisanie GUI na Picnic CSS | COFNIĘTY |
| CR-26 | Wyszukiwanie w wielu Bibliach (selektor przekładu) | wdrożony (`eb79bec`) |
| CR-27 | Widoczne, nieaktywne opcje w trybie „formy" | wdrożony (`ccea5b6`) |
| CR-28 | Etykieta trafności (względny %) przy każdym wersecie listy wyników | wdrożony (2027-01-01) |
| CR-29 | Usunięcie etykiety „wynik wybrany" z ramki zaznaczonego wersetu | wdrożony (2027-01-01) |
| CR-30 | Operatory boolowskie `AND` / `OR` / `NOT` i cudzysłowy jako literal | wdrożony (2027-01-01) |
| CR-31 | Udostępnialne URL-e: stan wyszukiwania i wybrany werset | wdrożony (2027-01-01) |
| CR-32 | Porównanie przekładów wers w wers (osobna strona) | wdrożony (2027-01-01) |
| CR-33 | Zmiana konwencji testów UI na czytelną, wykonywalną specyfikację zachowania | wdrożony (2027-01-01) |
| CR-34 | Ujednolicone podkreślenie trafień: pełne w każdym trybie; usunięcie objaśnień podkreśleń z interfejsu | wdrożony (2027-01-01) |
| CR-35 | Neutralne słownictwo w testach i dokumentacji (poza README) | wdrożony (2027-01-01) |
| CR-36 | Adresy stron bez rozszerzeń: /compare i / (bez tras *.html, bez przekierowań) | wdrożony (2027-01-01) |
| CR-37 | Dwie nowe strony: lista przekładów (z BIBLES.md) i instrukcja wyszukiwania, obie po angielsku | wdrożony (2027-01-01) |

### CR-1: Odporność na brak ogonków (pole `text_ascii`, indeks `bm25_ascii`)

- **Status:** wdrożony (v0.7).
- **Problem:** BM25 porównuje dokładne formy. Zapytanie bez polskich
  znaków („Krakow") nie trafia w „Kraków"; lematyzacja tego nie
  rozwiązuje, bo `text_lemma` powstaje z tekstu oryginalnego
  (z ogonkami).
- **Rozwiązanie:** przy ładowaniu budujemy dodatkowe pole
  `text_ascii`: kopia `text` z ogonkami zamienionymi na litery
  podstawowe (ang. ASCII folding). Na tym polu trzeci indeks
  słowny `bm25_ascii`. Normalizacja zapytania (asymetria: bez
  ogonków - wyniki szerokie, z ogonkami - dokładne) to zakres
  wyszukiwania (SPEC-SEARCH).
- **Wpływ na specyfikację (przy przejściu do v0.6):**
  - przepływ danych: nowy krok między 3 a 4:
    pole `text` -> uproszczenie ogonków -> pole `text_ascii`;
  - W-6: trzy indeksy zamiast dwóch: `bm25_raw`, `bm25_lemma`,
    `bm25_ascii`;
  - D-1: nowe pole danych opisowych (`text_ascii`) i nowy wektor
    rzadki (`bm25_ascii`);
  - słownik: nowa pozycja „Uproszczenie ASCII".
- **Uzasadnienie:** korpus jest zamknięty i polski; bez tego pola
  każdy użytkownik bez ogonków na klawiaturze dostaje gorsze wyniki,
  a dorobienie pola później wymaga pełnej przebudowy kolekcji.
- **Ryzyko:** kolizje po usunięciu ogonków („łąka"/„laka") - po
  uproszczeniu oba słowa mają tę samą postać, więc indeks ASCII
  nie rozróżnia ich na etapie ładowania. Akceptowane; rozróżnienie
  zapewnia wyszukiwanie, asymetrią normalizacji zapytania
  (przy pisaniu SPEC-SEARCH ująć jako wymaganie):
  - zapytanie bez ogonków -> system normalizuje zapytanie
    i pokazuje trafienia szeroko (dokładne z `bm25_raw`
    i `bm25_lemma` oraz z `bm25_ascii`): nie wiadomo, o które
    słowo chodziło użytkownikowi;
  - zapytanie z ogonkami -> pierwszeństwo mają trafienia dokładne;
    zapas z `bm25_ascii` tylko przy małej liczbie trafień: ogonek
    to sygnał precyzji od użytkownika.

*Plik źródłowy: `docs/SPEC-LOAD.md` (sekcja 8) · Stan: zaimplementowany (v0.7)*

### CR-2: Szybkie ładowanie i widoczny postęp (partie, równoległość, postęp)

- **Status:** wdrożony (v0.7).
- **Problem:** ładowanie pełnego korpusu trwa wiele godzin, bo każdy werset
  jest wektoryzowany osobno (pojedyncze wywołanie modelu na werset).
  Operator czeka bez żadnej informacji: ile wersetów już zapisano,
  ile zostało i ile to jeszcze potrwa.
- **Rozwiązanie:**
  1. Partie (ang. batching): wektoryzujemy w partiach wersetów
     (domyślnie 128 wersetów na jedno wywołanie modelu).
  2. Równoległość (ang. parallelism): używamy równoległości wbudowanej
     w fastembed (praca na kilku wątkach/rdzeniach; bez nowych bibliotek).
  3. Postęp: po każdej partii wypisujemy na ekranie
     „załadowano X z N (p%)" oraz czas pozostały (ang. ETA).
     Dziennik dostaje zdarzenie „progress" po każdej partii.
- **Wpływ na specyfikację:** W-5/W-6 tworzenie wektorów działa na partiach;
  W-8 rozszerzamy o zdarzenia „progress"; kolejność i wyniki bez zmian.
- **Uzasadnienie:** krótszy czas ładowania i kontrola przebiegu
  (patrz Z-5) zamiast wielogodzinnego oczekiwania bez informacji.
- **Ryzyko:** wyniki muszą być identyczne niezależnie od wielkości

### CR-3 | 2026-12-27 | Próg podobieństwa dla trafień gęstych (tryby `sens`/`oba`)

*(przyjęty i wdrożony 2026-12-27 (v0.7); znalezisko pentestu z 2026-12-27;
wartość progu: MIN_DENSE_SCORE = 0.4 (konfiguracja, D-S-10); do strojenia)*

- **Status:** wdrożony — progu pilnują testy jednostkowe
  (repozytorium) i akceptacyjne; filtr działa w repozytorium, więc
  licznik, fragmenty i „cd." liczone są z przefiltrowanej listy
  (spójność D-S-9 z definicji).
- **Problem:** kosinus podobieństwa BGE-M3 jest > 0 dla dowolnej pary
  polskich tekstów, więc w trybach `sens`/`oba` TRAFIA WSZYSTKO:
  bezsensowne zapytanie `zxqjvkw` dało 103/103 „trafienia" na bazie
  testowej; licznik pokazuje cały korpus (na pełnym: 31 102 trafienia /
  1245 stron). D-S-9 nie jest tu złamany (licznik i lista są spójne), ale
  licznik kłamie semantycznie — „trafienie" („werset pasujący do
  zapytania") traci znaczenie. Dodatkowo ryzyko wydajnościowe D-S-7
  (głębokie zapytanie rankingowe, wielostronicowe wyniki).
- **Proponowane rozwiązanie:** stała `MIN_DENSE_SCORE` w konfiguracji
  (D-S-10; domyślnie 0.4, do strojenia na bazie testowej). Trafienia,
  których JEDYNYM źródłem jest `dense` z oceną poniżej progu, są
  odrzucane; trafienia słowne (`bm25_*`) pozostają bez progu; plakietki
  i licznik liczone po odrzuceniu (jedna listy rankingowa — spójność
  D-S-9 zachowana).
- **Wpływ na specyfikację:** W-S-5 (filtr ocen), W-S-7 (liczniki),
  D-S-10 (nowa stała), D-S-9 (bez zmian semantyki).
- **Uzasadnienie:** bez progu wyszukiwanie po sensie zwraca całą Biblię
  uporządkowaną wg podobieństwa — licznik i stronicowanie przestają
  mieć sens dla użytkownika.
- **Ryzyko:** za wysoki próg utnie słabe, ale trafne wyniki po sensie;
  strojenie na bazie testowej; asymetria ASCII z CR-1 bez zmian.
- **Alternatywa odrzucona (wstępnie):** brak progu + tylko uporządkowanie
  (obecny stan) — odrzucona, bo licznik i pager wprowadzają w błąd.

### CR-4 | 2026-12-28 | Walidacja parametrów żądania (mode, testament)

*(wdrożony wstecznie 2026-12-27 (commit `268df30`); treść do wbudowania
w specyfikację przy jej następnej rewizji)*

- **Status:** wdrożony wstecznie — decyzja: normalizacja + HTTP 400
  (opcja c).
- **Problem:** nieznany `mode` cicho stawał się domyślnym `oba` (Z-S-6
  dotyczy braku trybu, nie wartości błędnej), a nieznany/małymi literami
  `testament` był cicho ignorowany — filtr odpadał; literówka dawała cicho
  inne wyniki.
- **Rozwiązanie (zaimplementowane):** `mode` i `testament` normalizowane
  (wielkość liter, ogonki: „SŁOWA", „nowy testament" działają); wartości
  nieznane → HTTP 400 z JSON `{status: "bad_request", message}`; stany
  aplikacyjne D-S-1 dalej HTTP 200. GUI pokazuje komunikat serwera
  z „spróbuj ponownie".
- **Wpływ na specyfikację:** D-S-1 (walidacja parametrów wejściowych),
  W-S-5 pkt 5 (filtry), W-S-10 (wartości filtrów).
- **Ryzyko:** brak (GUI wysyła wyłącznie poprawne wartości).

### CR-5 | 2026-12-28 | Licznik wyników z polską odmianą

*(wdrożony wstecznie 2026-12-27 (commit `22084a9`))*

- **Status:** wdrożony wstecznie.
- **Problem:** licznik zawsze pisał liczbę mnogą: „znaleziono: 1 wersetów
  w 1 fragmentach".
- **Rozwiązanie (zaimplementowane):** odmiana po stronie frontendu
  (`formatPlural`): „1 werset w 1 fragmencie" / „23 wersety w 2
  fragmentach" / „112 wersetów w 5 fragmentach" — zasady identyczne jak
  w etykietach fragmentów backendu.
- **Wpływ na specyfikację:** W-S-10 (treść licznika), W-S-13.
- **Ryzyko:** brak.

### CR-6 | 2026-12-28 | Limit długości zapytania

*(wdrożony wstecznie 2026-12-27 (commit `b68842d`))*

- **Status:** wdrożony wstecznie — decyzja: opcja (a) twardy limit.
- **Problem:** zapytanie 5000 znaków → ~23 s (embedding BGE-M3 na CPU);
  budżet D-S-7 (2 s) jest bezwzględny; długie zapytanie to prosty sposób
  przeciążenia serwera.
- **Rozwiązanie (zaimplementowane):** stała `MAX_QUERY_LENGTH = 500`
  (D-S-10: klucz `max_query_length`, wartość w `config/search.toml`);
  dłuższe zapytanie → HTTP 400 „Zapytanie jest zbyt długie (limit 500
  znaków)"; dokładnie 500 przechodzi.
- **Wpływ na specyfikację:** D-S-10 (nowa stała), D-S-1, W-S-3.
- **Ryzyko:** za mały limit ucina długie, ale sensowne zapytania —
  500 znaków wielokrotnie przekracza realne frazy.

### CR-7 | 2026-12-28 | Ścisła walidacja numeru strony

*(wdrożony wstecznie 2026-12-27 (commit `7703ee7`))*

- **Status:** wdrożony wstecznie — decyzja: opcja (b) HTTP 400 (spójnie
  z CR-4/CR-6).
- **Problem:** `page=0/-5/abc` cicho stawało się stroną 1; brak sygnału
  dla wywołującego.
- **Rozwiązanie (zaimplementowane):** `page` musi być dodatnią liczbą
  całkowitą, inaczej HTTP 400; brak parametru = strona 1; wielka, ale
  poprawna liczba pozostaje poprawna (wynik „no_matches").
- **Wpływ na specyfikację:** W-S-13, D-S-1.
- **Ryzyko:** brak (GUI zawsze wysyła poprawne numery stron).

### CR-8 | 2026-12-28 | Ikona favikony w interfejsie

*(wdrożony wstecznie 2026-12-27 (commit `879be7f`))*

- **Status:** wdrożony wstecznie — decyzja: opcja (a) inline data URI.
- **Problem:** przeglądarka żądała `/favicon.ico` przy każdym uruchomieniu
  strony → 404 (szum w konsoli i logach).
- **Rozwiązanie (zaimplementowane):** `link rel="icon"` z ikoną SVG jako
  data URI w `index.html` — zero dodatkowych żądań.
- **Wpływ na specyfikację:** D-S-6 (szablon interfejsu).
- **Ryzyko:** brak.

### CR-9 | 2026-12-28 | Komunikat dla miejsca nieobecnego w indeksie

*(wdrożony wstecznie 2026-12-27 (commit `990982b`))*

- **Status:** wdrożony wstecznie — decyzja: opcja (a) dedykowany komunikat.
- **Problem:** odniesienie poprawne wg tabeli ksiąg, ale nieobecne
  w indeksie (rozdział z 0 wersetami; np. „1 J 3,16" na bazie testowej)
  pokazywało mylące „w tym rozdziale nie ma takiego wersetu".
- **Rozwiązanie (zaimplementowane):** rozdział z 0 wersetami → nota
  „tego miejsca nie ma w indeksie"; rozdział obecny zachowuje komunikat
  o wersem poza zakresem; bez nowego stanu API (D-S-1: „chapter_view"
  z notą).
- **Wpływ na specyfikację:** W-S-2 krok 5, D-S-1.
- **Ryzyko:** artefakt znika z pełnym korpusem; komunikat zostaje
  poprawny także wtedy.

### CR-10 | 2026-12-28 | Sukces czyści komunikat niepowodzenia

*(wdrożony wstecznie 2026-12-27 (commit `9749fdd`))*

- **Status:** wdrożony wstecznie.
- **Problem:** po nieudanym wczytaniu rozdziału komunikat błędu zostawał
  na ekranie także po następnym UDANYM wczytaniu — interfejs wyglądał
  na zepsuty, choć działał.
- **Rozwiązanie (zaimplementowane):** stan „error"/„retry" jest
  unieważniany przez sukces (`hideStatusIfTransient`); legenda (W-S-8,
  BUG-5) i podpowiedzi zachowują swoje reguły.
- **Wpływ na specyfikację:** W-S-12, W-S-9.
- **Ryzyko:** brak.

### CR-11 | 2026-12-28 | Zmiana trybu przy pustym polu wyszukiwania

*(wdrożony wstecznie 2026-12-27 (commit `d354c01`))*

- **Status:** wdrożony wstecznie — decyzja: opcja (a) no-op.
- **Problem:** przy wynikach na ekranie i pustym polu klik w tryb
  aktywował przycisk i zmieniał stan BEZ wysłania zapytania — interfejs
  sugerował tryb, z którego wyniki nie pochodziły.
- **Rozwiązanie (zaimplementowane):** przy pustym polu i wyświetlonych
  wynikach zmiana trybu jest no-op (tryb, który dał wyniki, pozostaje
  aktywny); na świeżej stronie (bez zapytania) wyprzedzający wybór trybu
  działa.
- **Wpływ na specyfikację:** W-S-1, Z-S-5.
- **Ryzyko:** użytkownik musi wpisać zapytanie ponownie, by zmienić tryb
  (spójne z „tryb jest częścią zapytania").

### CR-12 | 2026-12-28 | Trzeci styl podkreślenia dla trafień lematycznych

*(przyjęty przez użytkownika 2026-12-28; WDROŻONY 2026-12-28 (v0.7); commit `5bb9f9b`; plan: `cr12-implementation.md`)*

- **Status:** wdrożony — kreskowane podkreślenia trafień lematycznych
  (payload `text_lemma` + lematyzowane zapytanie), trzeci przykład
  w legendzie i tooltip.
- **Problem:** trafienia pasujące TYLKO przez lemat (np. zapytanie „co"
  trafia „czego"/„czym": lemat „co") mają plakietkę „słowa", ale PUSTE
  podkreślenia — W-S-8 zna tylko style: pełne (dokładne) i kropkowane
  (ASCII); powód trafienia jest niewidoczny (duch Z-S-3: „każdy wynik
  pokazuje powód trafienia").
- **Proponowane rozwiązanie:** trzeci styl podkreślenia (np. kreskowany)
  dla trafień lematycznych + rozszerzenie legendy i tooltipów; backend
  (`shaping`) paruje lematy zapytania z formami powierzchniowymi wersetu
  (payload `text_lemma`, D-1) i podkreśla odmienione słowo.
- **Wpływ na specyfikację:** W-S-8, Z-S-3, D-S-1 (pole `underlines`).
- **Ryzyko:** dołożenie porównania lematów do `shaping` (koszt pomijalny);
  legenda rośnie do trzech przykładów.

### CR-13 | 2026-12-28 | Zapytanie bez znaków słownych → „no_matches"

*(przyjęty przez użytkownika 2026-12-28; WDROŻONY 2026-12-28 (v0.7); commit `1f959bc`; plan: `cr13-implementation.md`)*

- **Status:** wdrożony — zapytanie bez znaku `\w` daje od razu
  `no_matches`, bez wywołań modeli i bazy (W-S-3, W-S-11).
- **Problem:** zapytanie złożone wyłącznie z interpunkcji („  ,,  ")
  przechodzi przez cały proces (normalizacja daje niepusty tekst) i realny
  BGE-M3 daje kosinus ≥ progu (CR-3) dla kilkunastu wersetów — użytkownik
  dostaje trafienia „sens" bez ani jednego słowa; inne ciągi („---",
  „???") dają poprawnie „no_matches" (niespójnie).
- **Proponowane rozwiązanie:** zapytanie bez żadnego znaku słownego
  (`\w`) → od razu „no_matches" (spójne z traktowaniem samych białych
  znaków, W-S-11).
- **Wpływ na specyfikację:** W-S-3 (normalizacja), W-S-11.
- **Ryzyko:** brak — zapytanie bez liter/cyfr nie ma czego wyszukiwać.

### CR-14 | 2026-12-28 | Wektor gęsty z oryginalnego zapytania; próg decyduje o plakietkach

*(przyjęty przez użytkownika 2026-12-28 (próg 0.45); WDROŻONY 2026-12-28 (v0.7);
commity: `3bb4e16`, `93d85d3`, wartość w tym commicie)*

- **Status:** wdrożony — próg `MIN_DENSE_SCORE = 0.45` (D-S-10); wektor gęsty
  z oryginalnego tekstu zapytania; atrybucja źródeł pod progiem (plakietki
  spójne między trybami).
- **Problem (zmierzone, realny BGE-M3, korpus testowy):**
  1. W-S-3/W-S-4 każe liczyć wektor gęsty ze ZNORMALIZOWANEGO zapytania
     (małe litery): „Bóg" → „bóg". Model jest wrażliwy na wielkość liter
     i wielka litera (nazwa własna, jak w korpusie) daje znacznie mocniejsze
     dopasowanie: kosinus „Bóg" = 0.558, „bóg" = **0.349**. Po normalizacji
     sygnał semantyczny się rozpada.
  2. Próg CR-3 (0.4) wybrano na podstawie pomiarów na atrapach testowych;
     na realnych danych najwyższy kosinus znormalizowanego zapytania
     „bóg" (0.349) jest PONIŻEJ progu → tryb „sens" zwraca 0 wyników dla
     słowa obecnego w tekście — wyszukiwanie po sensie jest martwe.
  3. Rozkłady zachodzą na siebie odwróconie: ściernisko „zxqjvkw" (0.401)
     ocenia się WYŻEJ niż „bóg" (0.349) — sam próg nie rozdzieli trafienia
     od ścierniska, dopóki zapytanie jest lowercowane.
  4. Plakietki kłamią: w trybie „oba" każdy traf leksykalny z dowolnym
     dodatnim gęstym prefetchem dostaje „oba" — tryb „sens" mówi wtedy
     „nic nie pasuje po sensie", a „oba" twierdzi „trafiono i sensem"
     (W-S-8 nie definiuje progu dla atrybucji źródeł — luka).
- **Proponowane rozwiązanie (trzy zmiany):**
  1. W-S-3/W-S-4: wektor gęsty liczony z ORYGINALNEGO tekstu zapytania
     (bez lowercase; zapytanie nie jest odmieniane). BM25 bez zmian —
     tokenizator fastembed sam zapisuje małymi literami (ADR-11), więc
     lowercowanie po stronie zapytania jest dla indeksów słownych
     zbędne.
  2. W-S-8/CR-3: próg `MIN_DENSE_SCORE` decyduje także o ATRYBUCJI
     ŹRÓDEŁ — „dense" liczy się do plakietki (i do scalania RRF jako
     pełnoprawne źródło) tylko, gdy gęsta ocena ≥ progu; trafienie
     wyłącznie gęste poniżej progu odrzucane (bez zmiany względem CR-3).
     Efekt spójności: „sens" puste ⇒ „oba" nie twierdzi „trafiono
     sensem".
  3. CR-3 — korekta wartości: próg do przestrojenia na realnych
     pomiarach po zmianie 1 (kandydat: 0.45; rozkład: realne słowa
     0.42–0.58, ściernisko 0.33–0.40, „,," 0.48 — patrz CR-13 dla
     bezsłownych zapytań).
- **Wpływ na specyfikację:** W-S-3 (normalizacja: małe litery tylko dla
  indeksów słownych), W-S-4 (wektor gęsty z oryginalnego tekstu), W-S-8
  (atrybucja źródeł pod progiem), CR-3 (korekta wartości).
- **Uzasadnienie:** wyszukiwanie po sensie musi znajdować słowa obecne
  w tekście; plakietki muszą być spójne między trybami („oba" nie może
  twierdzić trafienia sensem, którego „sens" nie potwierdza).
- **Ryzyko:** większa różnorodność wektorów zapytania (oryginalna
  wielkość liter) — wymaga ponownych pomiarów progu na pełnym korpusie;
  ściernisko z literami („zxqjvkw") pozostaje blisko progu — akceptowane
  (deterministyczne, strojenie na pełnym korpusie).
- **Alternatywa odrzucona:** samo obniżenie progu do 0.3 (sens działa,
  ale ścierniska przeciekają masowo: 0.401 > 0.349 — odwrócony rozkład
  zostaje); usunięcie progu (powrót do „trafia wszystko").

### CR-15 | 2026-12-28 | Usunięcie „szukaj w rozdziale"

*(przyjęty przez użytkownika 2026-12-28; WDROŻONY 2026-12-28 (v0.7); commit `6c1179d`;
plan: `cr15-remove-find-in-chapter.md`)*

- **Status:** wdrożony — funkcja usunięta z implementacji i z kontenera.
- **Problem:** „szukaj w rozdziale" (W-S-9) daje mało wartości (dubluje
  możliwości listy wyników), a komplikuje system — sprowadził dwa błędy
  (BUG-6: korupcja tekstu wersetu przy czyszczeniu podkreśleń; klasa
  renderująca z BUG-1). Zasada Occama: funkcja do usunięcia.
- **Rozwiązanie:** usunięcie funkcji całkowicie:
  - `index.html`: przycisk `#find-toggle`, pasek `#find-bar` (input +
    licznik);
  - `app.js`: `setVerseText`, `clearFindMarks`, `runFind`,
    `jumpToNextFind`, `state.findState`, bindowania find-*, ponawianie
    szukania w `renderChapter`, atrybut `dataset.text` (używany tylko
    przez find);
  - `styles.css`: `.find-bar`, `.find-bar input`, `.find-info`,
    `mark.find-hit`;
  - testy: usunięcie testu regresyjnego BUG-6 (funkcja znika);
  - `tests/manual/gui-checklist.md`: sekcja 4;
  - `docs/BUGS.md`: BUG-6 → „naprawiony przez usunięcie funkcji (CR-15)".
- **Wpływ na specyfikację:** W-S-9 (akapit „Szukaj w rozdziale" znika;
  reszta W-S-9 bez zmian: klik → podświetlenie wersetu, widok
  jednokolumnowy), D-S-6 (szablon: przycisk w nagłówku rozdziału).
- **Uzasadnienie:** mniej kodu, mniej stanu, mniej błędów; wartość
  wyszukiwania w rozdziale pokrywa lista wyników.
- **Ryzyko:** użytkownik traci możliwość wyszukiwania w otwartym
  rozdziale — akceptowane (decyzja użytkownika).

### CR-16 | 2026-12-28 | Jedno zapytanie rankingowe zamiast limit/offset i osobnego zliczania

*(wdrożony wstecznie 2026-12-27 (commit `a382319`, S8); rejestracja powstawała
z zaległości — zmiana tekstu D-S-9 wymagała CR wg modelu dwóch obiektów;
decyzje: ADR-14)*

- **Status:** wdrożony wstecznie — treść do wbudowania w specyfikację.
- **Problem:** stronicowanie limit/offset osobnymi zapytaniami o RÓŻNYCH
  limitach odtwarzało tego samego wersetu na dwóch stronach i gubiło inne
  (kolejność RRF w Qdrant nie jest stabilna między limitami — zmierzone:
  37 trafień, duplikaty na granicach stron); zapytanie `count` nie umie
  zastosować zapytania (liczyłoby wszystkie wersety w zakresie filtrów,
  nie trafienia — licznik kłamałby wobec listy).
- **Rozwiązanie (zaimplementowane):** DOKŁADNIE JEDNO zapytanie fused
  (głębokość 10 000, projekcja pól potrzebnych interfejsowi) — jedyna
  lista rankingowa; strony = wycinki tej listy; licznik wersetów i
  fragmentów z tej samej listy; dopisek „cd." z przedostatniego elementu.
  Metoda `search` repozytorium (limit/offset) usunięta.
- **Wpływ na specyfikację:** D-S-9 (zamiast limit/offset i osobnego
  zliczania), W-S-13, D-S-7 (równoległość count+search zastąpiona jednym
  zapytaniem), W-S-7 (relaksacja zdania „licznik wersetów jest zawsze
  pełny" — licznik wersetów dzieli głębokość 10 000 listy rankingowej;
  liczba fragmentów pozostaje zgodna).
- **Uzasadnienie:** licznik i lista opisują ten sam zbiór z definicji;
  strony nie mogą się dublować ani gubić.
- **Ryzyko:** pełna lista z polami przy wielotysiącowych wynikach
  (~MB) — akceptowane; projekcja pól ogranicza rozmiar.

### CR-17 | 2026-12-28 | Znak dolnego oszacowania liczników (próg głębokości 10 000)

*(przyjęty przez użytkownika 2026-12-28; WDROŻONY 2026-12-28 (v0.7); commit `60cf2bc`; plan: `cr17-implementation.md`)*

- **Status:** wdrożony — API dodaje `counts_capped: true` przy osiągnięciu
  głębokości 10 000; GUI pokazuje znak `+` przy licznikach i pagerze
  („10 000+ wersetów", „400+ stron").
- **Problem:** przy zapytaniu z >10 000 trafień (pełny korpus) OBA liczniki
  (wersety i fragmenty) są dolnym oszacowaniem pokazywanym jak dokładne:
  counts.verses = 10 000, pager = 400 stron, strony 401+ → „no_matches".
  W-S-13 („liczba WSZYSTKICH trafień") jest wtedy naruszona; specyfikacja
  jest tu wewnętrznie sprzeczna (W-S-7 każe ograniczyć ranking do 10 000;
  „zawsze pełny" licznik wersetów opierał się na count-API nieumiejącym
  zastosować zapytania — CR-16).
- **Rozwiązanie:** uczciwy znak dolnego oszacowania: (1) API — gdy ranking
  sięgnął głębokości, odpowiedź dodaje `counts_capped: true`; (2) GUI —
  „znaleziono: 10 000+ wersetów…" i „400+ stron"; (3) W-S-13 zyskuje
  klauzulę dolnego oszacowania.
- **Wpływ na specyfikację:** W-S-13, W-S-1 (licznik), D-S-1 (pole
  `counts_capped`), W-S-7 (limit bez zmian).
- **Uzasadnienie:** dolne oszacowanie z jawnym znakiem to prawda; dolne
  oszacowanie bez znaku to kłamstwo.
- **Ryzyko:** brak (jedno porównanie); determinizm zachowany.
- **Alternatywy odrzucone:** nieograniczona lista rankingowa dla licznika
  (pełny ranking 31k wersetów na każde żądanie); osobne nieograniczone
  zliczanie (niemożliwe — count-API nie stosuje zapytania, CR-16).

### CR-18 | 2026-12-28 | Konwerter modułów MyBible (SQLite) na XML korpusu

*(zgłoszone przez użytkownika 2026-12-28 po analizie pliku BG1875;
strukturę modułu zweryfikowano w dwóch niezależnych implementacjach
czytnika MyBible (BibleMultiConverter, mybible-js) oraz na źródle OSIS
projektu BG1875; od 2026-12-28 plik `data/BG1875.bbl.mybible` jest
dostępny do wglądu i zweryfikowany bezpośrednio — patrz pkt „Ustalenie
z weryfikacji"; zakres na wyraźne polecenie użytkownika: TYLKO konwerter,
bez zmian w architekturze bazy)*

- **Status:** wdrożony 2026-12-28 (`6e2b6ea`; rozszerzenie z testów
  BW/BWP/NBG: `c51a055`; plan: `cr18-implementation.md`).
- **Ustalenie z weryfikacji (2026-12-28):** `data/BG1875.bbl.mybible`,
  mimo rozszerzenia `.mybible`, jest modułem **MySword** (tabele
  `Bible(Book, Chapter, Verse, Scripture)` i `Details`; numery ksiąg
  1–66, 31 171 wersetów; znaczniki `<RF q=…>…<Rf>` — 8 458 stóp
  przypisów, `<TS>…<Ts>` — 88 nagłówków, `<br/>`, `b`, `i`, `span`).
  Na wyraźną decyzję użytkownika konwerter obsługuje **oba formaty**
  (MyBible i MySword) z automatyczną detekcją po tabelach; znaczniki
  `<RF>` i `<TS>` są usuwane z zawartością i zliczane w raporcie
  (ich treść to odsyłacze i nagłówki, nie tekst biblijny).
- **Problem:** nasz loader czyta wyłącznie XML w formacie Beblia
  (hierarchia `bible > testament > book > chapter > verse`; W-2
  w SPEC-LOAD). Moduły MyBible (rozszerzenie `.mybible`, w tym
  `BG1875.bbl.mybible` -znajduje się w folderze data/ -  rozdawany przez mysword.com.pl) to binarne
  bazy SQLite, których loader nie wczyta. Bez konwertera żaden
  przekład z tych źródeł nie wejdzie do bazy. Struktura modułu
  MyBible (zweryfikowana w czytnikach): tabele `info` (metadane), `books` (numeracja
  PalmBible+: Rdz = 10, Obj = 730; nazwy ksiąg), `verses`
  (book_number, chapter, verse, text; tekst zawiera HTML),
  `stories` i `introductions` (podtytuły i wstępy; dla konwersji
  nieistotne).
- **Rozwiązanie (nowe narzędzie, bez zmian w istniejącym kodzie):**
  1. Polecenie konsolowe w repo:
     `python -m app.convert --input=<modul.mybible> --output=<plik.xml>`
     Wyłącznie biblioteka standardowa (`sqlite3`, `argparse`, `re`,
     `xml.sax.saxutils` lub równoważne escapowanie), zero nowych
     zależności (zgodnie z ADR-11 i AGENTS.md). Kod po angielsku.
  2. Walidacja wejścia: plik jest bazą SQLite i zawiera tabele
     `info`, `books`, `verses`; brak którejś → kod wyjścia 1
     z komunikatem.
  3. Mapowanie ksiąg: numer PalmBible+ → nasza numeracja 1-66
     przez dopasowanie nazw (`short_name`/`long_name` z tabeli
     `books` modułu do `book_name`/`book_abbr` z
     `app/load/books.py`), po normalizacji (wielkość liter, białe
     znaki). Nazwa nierozpoznana → przerwanie z listą
     nierozpoznanych (jawna tabela wyjątków w kodzie konwertera,
     jeśli potrzebna). Księga poza tabelą 66 (deuterokanon,
     np. w Biblii Tysiąclecia) → odrzucona, z listą w raporcie
     (decyzja: nie rozszerzamy tabeli ksiąg). Testament: numer
     1-39 → `name="Old"`, 40-66 → `name="New"`.
  4. Czyszczenie tekstu wersetu (pole `text`):
     - tagi formatujące (`b`, `i`, `u`, `sup`, `span`, `br`)
       rozpoznane → usunięte, treść zostaje;
     - encje HTML (`&amp;`, `&lt;`, `&gt;`, `&quot;`, `&nbsp;`)
       → zamienione na znaki;
     - znacznik nierozpoznany → PRZERWANIE z próbką wersetu
       (lista dozwolonych tagów jest jawna w kodzie; ciche
       przepuszczenie nieznanego znacznika zanieczyszczałoby
       tekst i wyszukiwanie);
     - białe znaki: zamiana na pojedyncze spacje, bez znaków
       nowej linii w treści, trim.
  5. Walidacja numeracji: liczba rozdziałów księgi przeciw
     `chapter_count` z `books.py`; niezgodność → przerwanie
     z raportem. Wersy: duplikaty niemożliwe (indeks unikalny
     w module); luka w numeracji albo werset pusty po
     wyczyszczeniu → ostrzeżenie w raporcie, konwersja trwa;
     werset o numerze 0 → przerwanie (prawie na pewno tytuł
     wpleciony w numerację; wymaga wglądu człowieka).
  6. Zapis wyjścia: dokładnie format pliku źródłowego korpusu
     (BOM UTF-8, końce linii CRLF, wcięcia tabulatorem, escapowanie
     XML). Atrybuty elementu `bible`: `language` = opis z `info`
     (pole `description`), `status` = "Konwersja z modułu MyBible:
     <nazwa pliku>, suma SHA-256: <hash modułu>", `link` = puste
     (ślad pochodzenia w duchu Z-3; bez znaczników czasu, więc
     wynik jest powtarzalny).
  7. Determinizm (w duchu Z-4): ten sam moduł i wersja kodu dają
     bajt po bajcie identyczny plik wynikowy; pilnuje test.
  8. Podsumowanie na ekranie: liczba ksiąg, rozdziałów, wersetów,
     odrzucone księgi, wszystkie ostrzeżenia; kod wyjścia 0
     (sukces) / 1 (błąd).
- **Kroki wdrożenia (dla agenta implementującego):**
  1. `app/convert` z CLI i walidacją wejścia;
  2. czyszczenie tekstu (pkt 4) z jawną listą dozwolonych tagów;
  3. mapowanie ksiąg i walidacja numeracji (pkt 3, 5);
  4. zapis XML w formacie Beblia (pkt 6);
  5. testy jednostkowe: czyszczenie (tagi, encje, białe znaki),
     mapowanie nazw, testament, determinant wyjścia (na atrapach
     SQLite budowanych w samym teście; prawdziwy moduł BG1875
     jest gitignored w `data/`, jak korpus SNP);
  6. test akceptacyjny: mała, deterministyczna atrapa modułu →
     konwersja → porównanie z oczekiwanym plikiem XML bajt po
     bajcie;
  7. pełny cykl: implementacja → statyczna analiza + testy →
     przegląd dialektyczny → refaktoryzacja → statyczna analiza
     + testy; osobny commit z ID (`feat(cr-18): ...`).
- **Zakres (czego NIE dotyczy):** ładowania wyniku do Qdrant
  (zwykłe `python -m app.load` na pliku wyjściowym); architektury
  wielu przekładów w bazie (osobne kolekcje; osobne CR); rozszerzenia
  `ascii_fold` o literę é (osobne CR; do czasu jego przyjęcia
  zapytanie bez ogonków "potem" nie trafi w "Potém" przez
  `bm25_ascii`, znane i udokumentowane); formatu OSIS (kolejny CR,
  gdy potrzebne); natywny MySword jest objęty zakresem zgodnie
  z „Ustaleniem z weryfikacji"; zmian w SPEC-LOAD
  i SPEC-SEARCH (konwerter działa PRZED loaderem i niczego
  w nich nie dotyka).
- **Wpływ na specyfikację:** brak zmian w SPEC-LOAD i SPEC-SEARCH
  (zamrożone). Przy następnej rewizji do rozważenia: osobny
  dokument SPEC-CONVERT spisany z tego CR (decyzja użytkownika;
  do tego czasu CR jest samodzielnym źródłem wymagań konwertera).
- **Uzasadnienie:** droga do bazy wiedzie przez plik XML, więc
  konwerter to jedyny brakujący element; format modułu
  zweryfikowany (schemat, numeracja PalmBible+, HTML w tekście),
  a biblioteka `sqlite3` jest w bibliotece standardowej, więc
  konwerter nie narusza ADR-11; zasada "przerywaj głośno"
  (nierozpoznany tag, niezgodna liczba rozdziałów, werset 0)
  zamiast cichego zanieczyszczenia tekstu jest spójna z W-9
  i zasadą jawnej korekty.
- **Ryzyko:** zestaw tagów w BG1875 został potwierdzony 2026-12-28
  (patrz „Ustalenie z weryfikacji"; kontrola ręczna pierwszej
  konwersji: porównanie Rdz 1 ze źródłem OSIS projektu); inne moduły
  mogą zawierać nieznany tag → przerwanie z próbką wersetu
  (dopisanie tagu do listy = nowe zgłoszenie CR); nazwy ksiąg w modułach mogą odbiegać od
  `books.py` (mapowanie po nazwach z tabelą wyjątków zamiast
  ślepego mapowania numerów); przekłady z inną wersyfikacją
  przerwią konwersję na warunku liczby rozdziałów (celowe:
  dane niezgodne z tabelą ksiąg nie mogą wejść do bazy cicho).
- **Rozszerzenie z testów na modułach BW / BWP / NBG (2026-12-28,
  decyzja użytkownika: zaktualizować CR-18 i zaimplementować ponownie):**
  testy na pięciu nowych modułach MySword ujawniły trzy przypadki
  brzegowe; zasady ich obsługi (deterministyczne, wpisane do CR):
  1. *Znaczniki układu* `<CM>` (koniec akapitu), `<CL>` (łamanie
     wiersza), `<CI>` (separator) — zgodnie ze specyfikacją MySword
     to znaczniki układu, nie treść: usuwane, treść zostaje,
     `<CI>` daje spację; zliczane w raporcie jako „odcinek
     znaczników" (inna kategoria niż bloki usuwane z treścią).
  2. *Zdublowany tekst przy `<CM>`* (BW): moduł BW 1975 zawiera
     714 wersetów, w których tekst przed `<CM>` jest dokładnym
     powtórzeniem (A + spacja + A); to wada danych modułu, nie
     reguła przekładu. Reguła: jeżeli werset zawierał znacznik
     układu, a tekst po oczyszczeniu jest dokładnym podwojeniem
     (A + opcjonalna spacja + A), zapad się do A; zliczone w
     raporcie („zdublowane wersety"). Wersety bez podwojenia
     zostają bez zmian; puste po oczyszczeniu → ostrzeżenie
     (istniejąca reguła).
  3. *Literały w nawiasach ostrokątnych* (BWP, Ap 16,15): ciąg
     `<...>` jest traktowany jak znacznik tylko, gdy po sparsowaniu
     ma poprawną budowę znacznika (nazwa ASCII + opcjonalne
     atrybuty `atrybut=wartość`); w przeciwnym razie jest tekstem
     dosłownym (zapisany z escapowaniem `&lt;`/`&gt;`). Samotny `<`
     bez zamykającego `>` nadal przerywa konwersję (świadomość
     uszkodzonych danych); nieznany, ale poprawny znacznik nadal
     przerywa (strażnik z CR pkt 4 bez zmian).
  4. *Wersyfikacja* (NBG: Jl ma 4 rozdziały, Ml — 3, zgodnie
     z wersyfikacją hebrajską): luka w numeracji rozdziałów
     w środku księgi → nadal PRZERWANIE (uszkodzenie danych);
     różnica samej liczby rozdziałów względem `books.py` (bez luk)
     → OSTRZEŻENIE, konwersja trwa ( zmiana względem pkt 5:
     różna wersyfikacja jest cechą przekładu, nie błędem
     konwersji; ostrzeżenie zachowuje widoczność).

### CR-19 | 2026-12-28 | Czasowe cofnięcie wyszukiwania sens/oba i embeddings (zostaje tryb słowa)

*(zgłoszone przez użytkownika 2026-12-28: „I want to remove the embedding
and sens/oba search functionality for the moment. It is complicated and I
need to rethink it." Decyzje użytkownika z dyskusji planu: parametr `mode`
usunięty całkowicie — każde żądanie z `mode=` → HTTP 400; kod usunięty
całkowicie z drzewa roboczego, powrót po przemyśleniu przez odtworzenie
z historii gita.)*

- **Status:** wdrożony 2026-12-28 (`801acaa`; plan: `cr19-remove-sens-oba.md`);
  pełny rebuild korpusu na nowej schemie — do wykonania (na razie
  przeładowana próbka 103 wersetów).
- **Problem:** ścieżka semantyczna (BGE-M3 + reranker cross-encoder +
  progi dense) jest złożona, wolna na CPU (reranker 20-38 s na stronę,
  deployment ma go wyłączonego) i wymaga przemyślenia. Utrzymywanie jej
  „na pół gwizdka" utrudnia prace nad wyszukiwarką.
- **Rozwiązanie (cofnięcie funkcji, bez zmian w pozostałych elementach):**
  1. **Zostaje** wyszukiwanie leksykalne: BM25 raw/lemma/ascii + fuzja RRF
     (3 wektory sparse), zapas ASCII (CR-1), zapytania bez znaków słownych
     (CR-13), kreskowane podkreślenia lematów (CR-12 — to nadal BM25),
     `counts_capped` (CR-17), rozpoznawanie odniesień, widok rozdziału,
     filtry, paginacja; konwerter (CR-18) nietknięty.
  2. **Znika** z load: wektor `dense` ze schematu kolekcji (tylko 3 sparse
     z IDF), model BGE-M3 i custom-rejestracja fastembed (zostaje
     `Qdrant/bm25` i spaCy); side search: usunięcie `app/search/rerank.py`,
     gałęzi `sens`, prefetch dense, progów dense, plakietek `sens`/`oba`
     oraz przełącznika trybów w GUI.
  3. **API:** parametr `mode` usunięty całkowicie — każde żądanie
     z `mode=` → HTTP 400 z komunikatem (brak cichego mapowania;
     spójne z ISSUE-1).
  4. **Config:** usunięcie `reranker_enabled` i `min_dense_score` z kodu
     i z `config/search.toml` **w tym samym commicie** (nieznany klucz
     = błąd startu serwera).
  5. **Testy:** usunięcie `tests/unit/test_search_rerank.py`; przycięcie
     testów jednostkowych (embedding/store/service/repository/config/api/
     shaping) i `test_embeddings.py` (bez BGE-M3); `fakes.py` bez dense
     i rerankera; testy akceptacyjne i GUI bez trybów; checklist manualny.
  6. **Dokumentacja:** `README.md`, `AGENTS.md`, wersja 0.8.0 (SemVer);
     w SPEC-SEARCH reguły W-S-x dotyczące dense/sens/oba oznaczone jako
     czasowo cofnięte (CR-19) — zmiana w docs wymaga osobnej zgody
     użytkownika.
  7. **Przebudowa indeksu (jednorazowa):** zmiana schemy wymaga
     `python -m app.load --force` (teraz minuty — bez BGE-M3)
     i ręcznego smoke testu.
- **Kroki wdrożenia (dla agenta implementującego):** load → search →
  GUI → testy → docs/wersja → bramki (ruff + unit + acceptance) →
  przegląd dialektyczny → refaktoryzacja → bramki → `--force` rebuild →
  commity `feat(cr-19): ...`.
- **Zakres (czego NIE dotyczy):** konwertera CR-18, loadera poza schemą
  i embeddings, CR-1/12/13/17 w częściach leksykalnych; formatu API poza
  parametrem `mode`.
- **Ryzyko:** powrót funkcji wymaga przebudowy indeksu z dense
  (pełny load z BGE-M3, godziny na CPU); stare linki z `mode=oba`
  dostaną HTTP 400 (celowe, jawne); dotychczasowe wyniki z plakietkami
  sens/oba w GUI przestaną występować.
- **Wpływ na specyfikację:** SPEC-SEARCH czasowo okrojony (CR-19 ponad
  W-S-x dotyczących dense/sens); przy powrocie funkcji — nowy CR.

### CR-20 | 2026-12-28 | Jedna warstwa testów na zachowanie + redukcja boilerplate'u

*(zaakceptowane przez użytkownika 2026-12-28 — „Yes" na propozycję Tier 1
z analizy redukcji kodu; konwerter zostaje w repo)*

- **Status:** wdrożony (`d68d654`).
- **Zakres:** usunięcie duplikacji testowej między warstwami (jednostkowe
  z atrapami vs akceptacyjne na realnych wejściach pokrywają te same
  zachowania), zlanie mikro-modułów w konsumujące je pliki, skrócenie
  komentarzy w testach. BEZ zmian zachowania (Z-x/W-x nietknięte),
  bez cięcia funkcji (CR-12/17/18 zostają).
- **Zasada:** akceptacja (realne wejścia: CLI, HTTP, Qdrant, jsdom)
  jest bramką specyfikacji; testy jednostkowe zostają wyłącznie dla
  czystej logiki, której akceptacja nie widzi (parsowanie odniesień,
  czyszczenie tekstu, walidacje brzegowe).
- **Wynik:** repo bez utraty pokrycia zewnętrznego, mniejszy koszt
  utrzymania testów.

### CR-21 | 2026-12-28 | Cztery tryby dopasowania twardego (parametr `match`), opcja wielkości liter, przebudowa kolekcji

*(zgłoszone przez użytkownika 2026-12-28 po rozmowie projektowej; semantyka
trybów, mechanizm dwustopniowy i opcja wielkości liter ustalone i potwierdzone
przez użytkownika punkt po punkcie; etykiety GUI oraz reguły podkreśleń są
propozycją do zatwierdzenia przy akceptacji tego CR)*

- **Status:** wdrożony 2026-12-28 (`c9f57ce`); **zastąpiony częściowo
  przez CR-23** (macierz 4 trybów → 2 tryby + 2 opcje; `exact_ascii` →
  opcja `ignore_diacritics`; `forms_ascii` usunięty; `text_lemma_ascii`
  usunięte; Tabela 1 i przypadek wzorcowy 8 uaktualnione przy rewizji
  v0.10.0).
- **Opcja B (2026-12-28, decyzja użytkownika):** ranking złożonych trybów
  (`exact_ascii`/`forms_ascii`) idzie przez scoring indeksu tekstowego
  (`TextQuery`, `scoring: true`) zamiast wektorów rzadkich. Powód:
  zapytanie bez ogonków ma ZEROWE pokrycie indeksów tokenów
  w `bm25_raw`/`bm25_lemma` (fastembed nie składa ogonków — sprawdzone
  indeksami 1105547243 vs 815502065), więc fuzja RRF z CR pkt (c)
  zwracała 0 punktów mimo niepustego przypomnienia (dowód empiryczny
  w wątku implementacji). Indeksy złożonych pól dostają
  `ascii_folding: true` (symetria ogonków w OBIE strony) + `scoring: true`;
  usunięcie `bm25_ascii` z pkt „Usunięcia" pozostaje w mocy.
  RRF (`bm25_raw` + `bm25_lemma`) obowiązuje dla `exact`/`forms`.

- **Problem:** po CR-19 wyszukiwanie ma jeden tryb: miękkie BM25 z fuzją RRF
  (`bm25_raw`/`bm25_lemma`/`bm25_ascii`) i zapasem ASCII (CR-1). Ten tryb nie
  daje żadnej gwarancji dopasowania: słowa zapytania mogą stać w wersecie
  w dowolnym miejscu i kolejności (miękka suma), wielkość liter i interpunkcja
  są ignorowane, a licznik opisuje listę rankingową, nie dokładny zbiór
  trafień. Użytkownik nie ma możliwości: (1) wyszukania dosłownego fragmentu
  znak po znaku (z przecinkami, wielkością liter, granicami słów), (2)
  dopasowania odpornego na brak ogonków w obie strony, (3) dopasowania po
  formach podstawowych (odmiany słów) z gwarancją kompletności. Cel:
  maksymalna konfigurowalność wyszukiwania słownego przy twardych gwarancjach
  (komplet z definicji, dokładny licznik, jedna stabilna lista).

- **Rozwiązanie:**

  **1. Parametr `match`: cztery tryby, bez wartości domyślnej w API.**
  Punkt `search` dostaje parametr `match` (obowiązkowy) o wartościach
  `exact`, `exact_ascii`, `forms`, `forms_ascii`. Brak parametru, pusta
  wartość albo wartość nieznana (w tym dawne `words`) to HTTP 400
  (spójnie z CR-4/6/7/19; żadnych cichych wartości domyślnych).
  W GUI: przełącznik czteropozycyjny, domyślnie zaznaczone „dokładnie".

  **Tabela 1. Semantyka trybów (co trafia).**

  | Cecha | `exact` | `exact_ascii` | `forms` | `forms_ascii` |
  |---|---|---|---|---|
  | Etykieta w GUI (propozycja) | „dokładnie" (domyślna) | „dokładnie bez ogonków" | „formy" | „formy bez ogonków" |
  | Reguła trafienia | dosłowny, ciąły podciąg zapytania w tekście wersetu, ograniczony granicami słów | jak `exact`, ale obie strony po złożeniu ogonków jedną funkcją fold | sekwencja lematów zapytania występuje w warstwie lematów wersetu koło siebie, w tej samej kolejności | jak `forms`, ale obie strony po złożeniu ogonków |
  | Wielkość liter | znacząca; opcja `ignore_case` ją wyłącza | znacząca; opcja `ignore_case` ją wyłącza | bez znaczenia (zawsze) | bez znaczenia (zawsze) |
  | Ogony (ą, ć, ę, ł, ń, ó, ś, ź, ż) | znaczące | ignorowane, symetrycznie w obie strony | znaczące | ignorowane, symetrycznie w obie strony |
  | Interpunkcja między słowami | łamie frazę: „Ziemia, jałowa" NIE trafia dla zapytania „Ziemia jałowa" | łamie frazę | nie łamie frazy: „Ziemia, jałowa" TRAFIA | nie łamie frazy |
  | Interpunkcja w zapytaniu | dosłowna: „Żubra!" szuka z wykrzyknikiem; cudzysłowy przy słowie nie przeszkadzają („«Żubra»" trafia) | dosłowna (po fold) | nieistotna | nieistotna |
  | Białe znaki | dosłowne: podwójna spacja to podwójna spacja | dosłowne | nieistotne | nieistotne |
  | Kolejność słów | zachowana (sąsiedztwo) | zachowana | zachowana | zachowana |
  | Degradacja uczciwa | nie dotyczy | nie dotyczy | słowo niezmienione przez lematyzator (literówka, archaizm) jest szukane takie, jakie jest; brak trafień = brak trafień | forma odmieniona bez ogonków („ziemia") może nie trafić w „ziemię", bo lematyzator nie zna form bez ogonków; forma podstawowa („ziemia") trafia; ograniczenie znane, udokumentowane |

  Granica słowa (tryby dosłowne): fragment zaczyna się po znaku niebędącym
  literą ani cyfrą (albo na początku tekstu) i kończy przed takim znakiem
  (albo na końcu tekstu). Wewnątrz fragmentu wszystko jest dosłowne,
  włącznie z interpunkcją i białymi znakami.

  **Tabela 2. Mechanizm dwustopniowy (jak to liczy system).**

  | Krok | `exact` | `exact_ascii` | `forms` | `forms_ascii` |
  |---|---|---|---|---|
  | Przekształcenie zapytania | brak (ciąg dosłowny) | fold(q) | lematyzacja q (spaCy `pl_core_news_lg`, ten sam model co loader, W-4) | fold(lematyzacja(q)) |
  | Pole dopasowania (payload) | `text` | `text_ascii` | `text_lemma` | `text_lemma_ascii` (nowe) |
  | Krok 1, przypomnienie: warunek `match_text` (AND wszystkich słów przekształconego zapytania) na polu dopasowania; indeks pełnotekstowy payload z `lowercase: true` | na `text` | na `text_ascii` | na `text_lemma` | na `text_lemma_ascii` |
  | Krok 2, weryfikacja w back-endzie (Python): reguła z Tabeli 1; to ona rozstrzyga ostatecznie | dosłowny podciąg z granicami słów na `text`; przy `ignore_case` obie strony przez `.lower()` | to samo na `text_ascii` (fold zachowuje długość ciągu, offsety przeliczają się jeden do jednego na `text`) | sąsiedztwo sekwencji lematów na `text_lemma`, porównanie bez rozróżniania wielkości liter | to samo na `text_lemma_ascii` |

  **Reguły wspólne dla wszystkich czterech trybów:**

  - (a) Przypomnienie jest zawsze szersze niż ostateczny zbiór trafień
    (ang. superset): jeśli w wersecie istnieje dopasowanie wg reguły trybu,
    to wszystkie słowa zapytania są w wersecie obecne, więc po złożeniu
    do małych liter filtr `match_text` ich nie przegapi. Dlatego jeden
    indeks z `lowercase: true` obsługuje oba stany `ignore_case` bez
    dodatkowych pól; o wielkości liter rozstrzyga weryfikacja. Koszt:
    przy zapytaniach z wielką literą przypomnienie zwraca też fałszywych
    kandydatów (odrzucanych w weryfikacji); głębokość 10 000 i „N+"
    (CR-16/CR-17) bez zmian.
  - (b) Weryfikacja w back-endzie daje ostateczny zbiór trafień: komplet
    z definicji (to filtr, nie ranking).
  - (c) Ranking i liczniki (bez zmian wobec ADR-14/CR-16/CR-17):
    DOKŁADNIE JEDNO zapytanie rankingowe (fuzja RRF `bm25_raw` +
    `bm25_lemma`, głębokość 10 000, projekcja `HIT_PAYLOAD_FIELDS`)
    z doklejonym filtrem przypomnienia z Tabeli 2; wyniki rankingowe
    przechodzą weryfikację; weryfikowany zbiór to jedna lista rankingowa;
    strony to wycinki tej listy; liczniki wersetów i fragmentów pochodzą
    z weryfikowanego zbioru; gdy lista rankingowa osiągnęła głębokość
    10 000, odpowiedź ustawia `counts_capped: true` (GUI pokazuje znak
    „N+", CR-17).
  - (d) Parametr `ignore_case` (typ logiczny, domyślnie false):
    dozwolony wyłącznie z `match=exact` lub `match=exact_ascii`.
    HTTP 400 dla: `ignore_case` przy `match=forms`/`forms_ascii`;
    wartość inna niż `true`/`false` (po normalizacji wielkości liter,
    jak CR-4). Walidacja parametrów odbywa się przed obsługą zapytania;
    rozpoznanie odniesień (W-S-2) i reguła zapytań bez znaków słownych
    (CR-13) bez zmian.
  - (e) GUI: przełącznik czteropozycyjny (etykiety z Tabeli 1), domyślnie
    „dokładnie"; pole wyboru „bez rozróżniania wielkości liter" widoczne
    tylko przy „dokładnie" i „dokładnie bez ogonków", domyślnie
    niezaznaczone; zmiana trybu lub opcji wysyła zapytanie od nowa
    i wraca do pierwszej strony (jak W-S-1); zachowanie stanu Z-S-5
    bez zmian.

  **Usunięcia:**

  - Tryb „dowolne słowa" (miękki) znika całkowicie z API, GUI i kodu.
    Fuzja RRF pozostaje wyłącznie do rankingu trafień (punkt c). Jedyne
    zachowanie „słowa w dowolnej kolejności" znika świadomie (decyzja
    użytkownika); potrzeba sum i iloczynów wróci z operatorami
    boolowskimi w osobnym CR (furtka z W-S-3 zostaje).
  - Asymetria CR-1 znika w całości: zapas ASCII, próg
    `ASCII_FALLBACK_THRESHOLD` (D-S-10) i podkreślenia kropkowane. Jej
    zadanie przejmuje tryb `exact_ascii` z twardą gwarancją. Usunięcie
    klucza z kodu i `config/search.toml` w tym samym commicie (nieznany
    klucz = błąd startu serwera, jak CR-19).
  - Indeks rzadki `bm25_ascii` usuwamy ze schemy kolekcji, z loadera
    i z kodu wyszukiwania (ranking zostaje na `bm25_raw` + `bm25_lemma`).
  - Plakietki trybów trafień usuwamy (po CR-19 i tym CR nie ma już typów
    trafień do odróżnienia); powód trafienia pokazują podkreślenia
    (duch Z-S-3).

  **Podkreślenia (propozycja do zatwierdzenia przy akceptacji):**

  - `exact`, `exact_ascii`: styl pełny; zakresy = wszystkie wystąpienia
    dopasowanego fragmentu w tekście wersetu (offsety poznajemy
    w weryfikacji; offsety z `text_ascii` przeliczają się na `text`
    jeden do jednego, bo fold zachowuje długość).
  - `forms`, `forms_ascii`: styl kreskowany (machinery CR-12): parowanie
    lematów zapytania z formami powierzchniowymi wersetu.
  - Legenda kontekstowa: dwa przykłady (pełne, kreskowane) i etykieta
    po najechaniu kursorem; styl kropkowany znika razem z asymetrią CR-1.
  - Inne zakresy i style (np. podkreślanie pojedynczych słów zamiast
    fragmentu): poza zakresem, osobne CR w razie potrzeby.

  **Kolekcja: JEDNA przebudowa, łącznie z zaległą po CR-19:**

  - nowe pole payload: `text_lemma_ascii` = fold(`text_lemma`)
    (krok po W-4 w loaderze; ta sama funkcja fold co dla `text_ascii`,
    ADR-10/D-S-5, jedna funkcja w kodzie);
  - indeksy pełnotekstowe payload na czterech polach: `text`,
    `text_ascii`, `text_lemma`, `text_lemma_ascii`, wszystkie
    z `lowercase: true`;
  - usunięcie `bm25_ascii`; zostają `bm25_raw` i `bm25_lemma`;
  - przypięcie wersji obrazu Qdrant w `docker-compose.yml` (tag `latest`
    pływa; Z-4; wersję dobrać przy implementacji na bieżącym wydaniu
    stabilnym);
  - przebudowa: `python -m app.load --force` (minuty po CR-19, bez
    BGE-M3) + ręczny smoke test.

  Natywne dopasowanie frazowe Qdranta (`phrase_matching`, wymaga 1.15)
  NIE jest używane: działa na tokenach, a tokenizator wyrzuca
  interpunkcję, więc „Ziemia, jałowa" byłoby dla bazy nierozróżnialne od
  „Ziemia jałowa". Dlatego dokładna reguła żyje w weryfikacji
  w back-endzie, a baza daje tylko przypomnienie.

- **Wpływ na specyfikację (przy przejściu do v0.9.0):**
  - SPEC-SEARCH: W-S-1 (przełącznik czteropozycyjny, pole wyboru
    wielkości liter), W-S-3 (asymetria CR-1 znika w całości; nowe
    rozdziały trybów twardych; furtka operatorowa zostaje), W-S-5
    (dobór pól i mechanizm dwustopniowy wg Tabel 1 i 2), W-S-7/W-S-13
    (liczniki z weryfikowanego zbioru; ADR-14 bez zmian), W-S-8
    (plakietki znikają; style podkreśleń: pełne i kreskowane), Z-S-3
    (powód trafienia realizują podkreślenia), Z-S-6 (brak domyślnego
    trybu w API; w GUI domyślnie „dokładnie"), D-S-1 (parametry `match`,
    `ignore_case`; walidacja HTTP 400), D-S-5 (fold bez zmian, jedno
    źródło prawdy), D-S-9/D-S-10 (usunięcie `ASCII_FALLBACK_THRESHOLD`).
  - SPEC-LOAD: W-3/D-1 (nowe pole `text_lemma_ascii`), W-4 (fold po
    lematyzacji), W-6 (dwa indeksy słowne: `bm25_raw`, `bm25_lemma`;
    `bm25_ascii` usunięty), D-1 (indeksy pełnotekstowe payload na
    czterech polach tekstowych).
  - Wersja: 0.9.0 (SemVer: nowa funkcja).

- **Uzasadnienie:** teza: cztery tryby twarde w macierzy 2x2 (dosłowny
  czy formy × ogonki znaczące czy ignorowane) dają pełną kontrolę nad
  dopasowaniem słownym przy gwarancjach: komplet, dokładny licznik,
  jedna lista. Antyteza 1: może wystarczy jeden tryb z opcjami albo
  natywne dopasowanie frazowe bazy. Odpowiedź: natywne phrase_matching
  pracuje na tokenach i nie odróżnia „Ziemia, jałowa" od „Ziemia jałowa",
  więc reguła dosłowna jest niewyrażalna w bazie; opcje doklejane
  zamiast osobnych trybów mnożąż ukryte stany, a przełącznik czterech
  jawnych wartości jest czytelny dla użytkownika i dla API. Antyteza 2:
  czy usuwać tryb miękki? Odpowiedź: jego cicha suma łamie obietnicę
  kompletności i dokładnego licznika (licznik opisywał listę
  rankingową, nie zbiór), a po wprowadzeniu trybów twardych nie ma
  uzasadnienia; decyzja użytkownika. Wybór `lowercase: true` we wszystkich
  indeksach: przypomnienie jest szersze niż weryfikacja w obu stanach
  `ignore_case`, więc jeden indeks na pole wystarcza (KISS, żadnych
  dodatkowych pól dla opcji wielkości liter). Wybór fold po lematyzacji
  w `forms_ascii`: warstwa wersetu to fold(`text_lemma`), więc symetria
  wymaga tej samej kolejności przekształceń po stronie zapytania. Ranking
  BM25 trafionych pozostaje, bo użytkownik chce listy uporządkowanej,
  nie zbioru bez kolejności.

- **Ryzyko:**
  - Lematyzator nie zna form bez ogonków: w `forms_ascii` odmienione
    zapytanie bez ogonków może nie trafić (Tabela 1, ostatni wiersz).
    Ograniczenie nieuniknione bez rozbudowy słownikowej, udokumentowane.
  - Zachowanie `text_lemma` (kolejność słów, interpunkcja) jest
    założeniem do sprawdzenia przy implementacji (przyjęte: kolejność
    zachowana, interpunkcja nieistotna w trybach „formy"); niespójność
    wymaga dostosowania weryfikacji w ramach tego samego CR, to detal
    wykonania, nie zmiana semantyki.
  - Fold musi zachowywać długość ciągu (mapowanie offsetów podkreśleń);
    test na całym korpusie; naruszenie przerywa ładowowanie (głośno,
    jak W-9).
  - Łącznik w tokenizatorze („Swiatlo-cien"): przypomnienie może
    nie zwrócić wersetu, gdyby tokenizator sklejał; do sprawdzenia
    testem; ewentualne doprecyzowanie w ramach tego CR.
  - Więksi kandydaci przy `lowercase: true` (odrzucani w weryfikacji):
    głębokość 10 000 i „N+" bez zmian; budżet wydajnościowy D-S-7
    (500 ms / 2 s) bez zmian, czasy per-etapowe w testach.
  - Usunięcie trybu miękkiego zmienia zachowanie API: żądania bez
    `match` dostaną HTTP 400 (celowe, jawne; GUI zawsze wysyła `match`).
  - Czy Qdrant z `lowercase: true` składa do małych liter także stronę
    zapytania `match_text`: przyjęte, potwierdzone dokumentacją, do
    sprawdzenia testem trzech wariantów wielkości liter na początku
    wdrożenia (gdyby nie: doprecyzowanie przekształcenia zapytania
    w ramach tego CR).

- **Zakres (czego NIE dotyczy):** operatorów boolowskich (furtka z W-S-3
  zostaje; osobne CR, przebudowane pod tryby twarde); rozszerzenia fold
  o literę é (osobne zgłoszenie; do czasu jego przyjęcia zapytanie
  „Potem" nie trafi w „Potém" z BG1875, znane i udokumentowane przy
  CR-18); powrotu wyszukiwania sens/oba (CR-19); architektury wielu
  przekładów; konwertera CR-18; braku treści Jl 3,6-21 (BUG-8, wada
  danych); zmian w zamrożonych specyfikacjach (wbudowanie przy rewizji
  do v0.9.0).

- **Przypadki wzorcowe (baza testowa Rdz 1-2, Wj 1-2; listy oczekiwane
  agent buduje skryptem pomocniczym na pliku XML bazy testowej i wkleja
  do testów akceptacyjnych):**

  1. `match=exact`, zapytanie „ziemia": trafione dokładnie wersety
     zawierające „ziemia" jako pełne słowo (wg przypadku wzorcowego
     SPEC-SEARCH); wersety z odmianą „ziemi" NIE trafione.
  2. `match=exact`, zapytanie „Ziemia jałowa" przy wersecie
     „Ziemia, jałowa" (sztuczny, deterministyczny korpus w testach,
     w duchu atrap z CR-18): brak trafienia (przecinek łamie frazę).
  3. `match=exact`, zapytanie „Żubra!": trafia tylko wersety
     z dosłownym podciągiem „Żubra!".
  4. `match=exact`, zapytanie „Żywa ziemia": trafia wersety z tą frazą
     dosłownie (wielka litera znacząca).
  5. `match=exact` + `ignore_case=true`, zapytanie „ŻYWA ZIEMIA":
     te same trafienia co w pkt 4.
  6. `match=exact_ascii`, zapytanie „Ziemie": trafia „ziemię";
     odwrotnie „ziemię" trafia „ziemie" (symetria); wielkość liter
     nadal znacząca.
  7. `match=forms`, zapytanie „ziemi": trafia wszystkie odmiany
     lematu „ziemia" (w tym „ziemię"); wielkość liter
     bez znaczenia.
  8. `match=forms_ascii`, zapytanie „swiatlosc": trafia wszystkie
     odmiany „ziemia"; zapytanie „ziemie" (forma odmieniona bez
     ogonków) NIE trafia: test znanygo ograniczenia.
  9. Walidacja: brak `match`, pusty `match`, `match=words`,
     `match=abc`, `ignore_case=true` przy `match=forms`,
     `ignore_case=moze`: wszystkie HTTP 400 z JSON; poprawne żądania
     HTTP 200.
  10. Strony: zapytanie o wielu trafieniach: strona 1 i 2 bez powtórzeń
      i luk (kryterium 7 SPEC-SEARCH); licznik zgodny z weryfikowanym
      zbiorem; przy głębokości 10 000 `counts_capped: true`.

- **Kroki wdrożenia (dla agenta implementującego):**
  1. Loader: pole `text_lemma_ascii = fold(text_lemma)`; usunięcie
     `bm25_ascii`; cztery indeksy pełnotekstowe payload
     (`lowercase: true`). Sprawdzenie: test jednostkowy przekształceń
     na atrapach; test długości fold (cały korpus, naruszenie =
     przerwanie); test akceptacyjny pełnego ładowania bazy testowej:
     każdy wpis ma cztery pola tekstowe, kolekcja ma cztery indeksy
     pełnotekstowe i dwa wektory rzadkie; determinizm Z-4 (drugi
     odczyt bez `--force` = pominięcie).
  2. Przekształcenia zapytania (czysta logika, testy jednostkowe wg
     CR-20): tabela 2, krok „przekształcenie zapytania"; lematyzacja
     tym samym modelem co loader. Sprawdzenie: przypadki z Tabeli 1.
  3. Weryfikacja (czysta logika, testy jednostkowe): dosłowny podciąg
     z granicami słów (definicja granicy w tym CR), `ignore_case`,
     sąsiedztwo lematów, mapowanie offsetów fold jeden do jednego.
     Sprawdzenie: przypadki brzegowe z Tabeli 1 i przypadków
     wzorcowych 2, 3, 8.
  4. Przypomnienie i ranking (repository/service): filtr `match_text`
     wg Tabeli 2 + jedno zapytanie RRF (`bm25_raw` + `bm25_lemma`,
     głębokość 10 000, projekcja `HIT_PAYLOAD_FIELDS`) z doklejonym
     filtrem (ADR-14). Sprawdzenie: test akceptacyjny HTTP na prawdziwym
     Qdrancie: kompletność zbioru dla przypadków wzorcowych (porównanie
     z listami oczekiwanymi), strony bez luk i powtórzeń,
     `counts_capped`.
  5. API: walidacja `match` i `ignore_case` (przypadek wzorcowy 9);
     odpowiedź `search` z parametrami trybu w projekcji bez zmian poza
     `underlines` i usunięciem plakietek.
  6. GUI: przełącznik czteropozycyjny (domyślnie „dokładnie"), pole
     wyboru widoczne tylko w trybach dosłownych, legenda dwóch stylów.
     Sprawdzenie: testy GUI (jsdom) i checklist manualny: zmiana trybu
     wysyła zapytanie od nowa i wraca do pierwszej strony; stan Z-S-5
     zachowany.
  7. Dokumentacja: `README.md`, `AGENTS.md`, wersja 0.9.0; usunięcie
     `ASCII_FALLBACK_THRESHOLD` z `config/search.toml` (nieznany klucz
     = błąd startu serwera); przypięcie wersji Qdrant
     w `docker-compose.yml`.
  8. Pełny cykl (RULES/AGENTS): implementacja → statyczna analiza
     + testy → przegląd dialektyczny → refaktoryzacja → statyczna
     analiza + testy; osobne commity z ID: `feat(cr-21): ...`.
  9. Przebudowa kolekcji: `python -m app.load --force` (załatwia też
     zaległą przebudowę po CR-19) + ręczny smoke test na pełnym
     korpusie: przypadki wzorcowe 1, 6, 7, 8.

### CR-23 | 2026-12-28 | Dwa tryby dopasowania: „dokładnie" i „formy"; „dokładnie" z dwiema opcjami

*(zgłoszone przez użytkownika 2026-12-28; decyzje z dyskusji: brak zachowania
kompatybilności wstecz — „We don't care for back compatibility. The system
is under heavy development phase now."; zastępuje fragmenty projektu CR-21
macierz 4 trybów oraz szkic usunięcia samego forms_ascii)*

- **Status:** wdrożony 2026-12-28 (`a4fc5db`; plan: `cr23-two-match-modes.md`).

- **Semantyka (macierz 2×2 pod trybem „dokładnie"):**

  | Tryb | Opcje | Pole payload | Reguła trafienia | Wielkość liter | Ogony |
  |---|---|---|---|---|---|
  | dokładnie (domyślny) | — | `text` | dosłowny podciąg z granicami słów | znacząca | znaczące |
  | dokładnie | + bez rozróżniania wielkości liter | `text` | j.w. | ignorowana | znaczące |
  | dokładnie | + bez ogonków | `text_ascii` | j.w. po fold obu stron | znacząca | ignorowane symetrycznie |
  | dokładnie | + obie opcje | `text_ascii` | fold + lower | ignorowana | ignorowane |
  | formy | (bez opcji) | `text_lemma` | sąsiedztwo lematów w kolejności | zawsze bez znaczenia | znaczące |

  - Opcje widoczne/dozwolone WYŁĄCZNIE przy „dokładnie"; „formy" zawsze
    porównuje `.lower()` (bez zmian wobec CR-21); interpunkcja i białe
    znaki: jak w CR-21 (dosłowne w „dokładnie", nieistotne w „formy").
  - **`forms_ascii` znika**: lematyzator nie zna form odmienionych bez
    ogonków („powiedzial" → no_matches; zgłoszenie 2026-12-28), tryb
    wprowadzał w błąd. Pole payload `text_lemma_ascii` i jego indeks
    usuwane; indeksy pełnotekstowe payload 4 → 3.
  - Wskazówka dla użytkownika (zamiast forms_ascii): odmieniona forma bez
    ogonków → „dokładnie bez ogonków"; forma z ogonkami → „formy".

- **API:**
  - `match` ∈ {`exact`, `forms`} — obowiązkowy; brak/pusty/nieznane
    (w tym `exact_ascii`, `forms_ascii`, `words`) → HTTP 400. Bez
    zachowania kompatybilności wstecz (decyzja użytkownika).
  - `ignore_case` ∈ {true,false} — tylko z `exact`; wartość inna → 400.
  - `ignore_diacritics` ∈ {true,false} — **nowy parametr**, tylko z
    `exact` (zastępuje wartość trybu `exact_ascii`); wartość inna → 400.
  - Walidacja przed obsługą zapytania; W-S-2 (odniesienia) i CR-13
    (wordless) bez zmian.

- **Mechanizm (bez zmian koncepcyjnych wobec CR-21):** przypomnienie
  (`match_text`, MatchText per słowo, AND, obniżone) jako superset na
  polu `text`/`text_ascii`/`text_lemma`; weryfikacja w back-endzie daje
  komplet z definicji + zakresy podkreśleń (pełny/kreskowany); ranking:
  DOKŁADNIE JEDNO zapytanie (ADR-14) — RRF (`bm25_raw`+`bm25_lemma`) dla
  „dokładnie" bez „bez ogonków" i dla „formy"; `TextQuery` na
  `text_ascii` (`ascii_folding`+`scoring`, Opcja B) dla „dokładnie"
  z „bez ogonków". `counts_capped` (CR-17) bez zmian.

- **GUI:** przełącznik 2-pozycyjny: „dokładnie" (domyślny) | „formy";
  dwa pola wyboru widoczne tylko przy „dokładnie": „bez rozróżniania
  wielkości liter", „bez ogonków"; zmiana trybu/opcji → zapytanie od
  nowa, strona 1 (W-S-1); stan Z-S-5 bez zmian.

- **Przebudowa kolekcji:** `python -m app.load --force` — jedna
  przebudowa: schema CR-23 + zaległy pełny rebuild korpusu SNP
  (31 150 wersetów, ~25 min); smoke na pełnym korpusie; restart
  kontenera `search`.

- **Wpływ na specyfikację:** CR-21 (Tabela 1, przypadek wzorcowy 8,
  walidacja) uaktualnione tym CR przy rewizji v0.10.0; wersja 0.10.0.

- **Uzasadnienie (antytezy):** 2 tryby + 2 opcje vs 4 tryby — mniej
  ukrytych stanów, czytelniejsze API i GUI (decyzja użytkownika);
  `ignore_diacritics` jako parametr vs wartość trybu `exact_ascii` —
  jawny przełącznik symetryczny do `ignore_case`, brak back-compat
  zaakceptowany; `forms_ascii` usunięty, bo milcząca degradacja (lematyzator
  nie zna form bez ogonków) łamie obietnicę trybu — uczciwość interfejsu.

### CR-25 | 2026-12-28 | Przepisanie GUI na Picnic CSS

*(zgłoszone przez użytkownika 2026-12-28 wskazaniem
`https://github.com/franciscop/picnic`; decyzja: BSD → NIE; Picnic jest
MIT — wchodzi)*

- **Status:** COFNIĘTY (2026-12-29; revert `dd51760`, `f53bd30`,
  `13115a1` — GUI wraca do własnego CSS sprzed Picnic). Powód: problemy
  integracji (5 zgłoszonych wad: kolizja styli, brak siatki wg
  dokumentacji, przycisk wewnątrz pola, niewidoczne checkboxy,
  szerokości selectów); wariant „dokumentacyjne HTML Picnic" (`fcf1335`)
  również cofnięty — decyzja użytkownika: nie używać. Numer NIE do
  ponownego użycia.
- **Fakty (zweryfikowane):** `picnic@7.1.1` (npm, grudzień 2026),
  licencja **MIT** (na dozwolonej liście; normalize.css w środku = MIT),
  `< 10 KB` gzip (~27 KB raw), czysty CSS bez JS (spójnie z Z-x/D-S-6),
  filozofia „inwazyjna": styluje elementy PO TAGU — HTML semantyczny
  bez plakietek klas; ładne `<select>`, responsywna siatka; pułapka:
  drop-in do istniejącego projektu trudny → realna przepisanka.
- **Zakres:** vendored `app/search/static/picnic.min.css` (atrybucja MIT);
  `index.html` — link przed naszą skórką, markup na klasach wtyczki grid
  i `nav`; `app.js` — render bez klas tam, gdzie styluje tag, „Szukaj" →
  `button.primary`, logika bez zmian (D-S-1); `styles.css` — zostaje
  paleta, podkreślenia, legenda, stany; znika baza przycisków/form/menu
  i siatka własna (~−200 linii).
- **Testy:** jsdom (klasy zaktualizowane; regresje BUG-1/5/6/10
  behawioralne bez zmian); checklist manualny (weryfikacja wizualna
  — invasive).
- **Wersja:** 0.11.0 (po CR-23/24 na 0.10.0); commit `feat(cr-25): ...`.
- **Antytezy:** invasive → nasze style PO Picnic (pełna przepisanka);
  Picnic vs czysty CSS (decyzja użytkownika); siatka — hack
  responsywności zostaje, jeśli wtyczka go potrzebuje.
- **Ryzyka:** weryfikacja wizualna przez checklist (jsdom nie widzi
  pikseli — BUG-7); wersja przypięta.


### CR-26 | 2026-12-30 | Wyszukiwanie w wielu Bibliach (selektor przekładu)

*(zgłoszone przez użytkownika 2026-12-29/30: „I want to be able to search
in multiple Bibles, so that should be additional 'filter' to select Bible.
It probably implies to use different collections for each Bible";
decyzje z dyskusji: parametr wymagany, wyłącznie jedna Biblia na
zapytanie, rejestr SNP 2018 + BG1875, pole `bible` w payload)*

- **Status:** wdrożony (commit `eb79bec`, 2027-01-01).
- **Zakres:** użytkownik wybiera przekład („Biblia") jako dodatkowy filtr
  w GUI i API. **Osobna kolekcja Qdranta na każdy przekład**: `bible_snp`
  (istniejąca, bez zmiany nazwy), `bible_bg1875` (nowa). Rejestr Biblii
  w `app/load/bibles.py` (wzorzec `books.py`, SPEC-LOAD D-4):
  `id → {collection, nazwa}`; na start `snp` (SNP 2018) i `bg1875`
  (BG1875, skonwertowany przez CR-18).
- **API:** `GET /api/bibles` (lista `{id, name}` dla GUI, wzorzec
  `/api/books`); parametr `bible` **wymagany** na `GET /api/search`
  i `GET /api/chapter` — brak lub nieznana wartość → HTTP 400
  (konsekwentnie z `match`, CR-23; brak back-compat i wartości
  domyślnej). `SearchRepository` działa na kolekcji wybranej Biblii.
- **Load:** `python -m app.load --source-file=... --bible=<id>` ładuje
  do kolekcji przypisanej do id; każdy punkt dostaje w payload pole
  `bible` (id przekładu) obok `doc_hash`/`verse_hash` (SPEC-LOAD D-1)
  — proweniencja i przygotowanie pod przyszłe scalanie (wymaga
  przebudowy korpusów przy wdrożeniu). Niezmienniki Z-x bez zmian:
  `doc_hash` → skip/rebuild **per przekład**, all-or-nothing,
  niezależne statystyki IDF/BM25.
- **GUI:** trzeci select „Biblia" (pierwszy z lewej, przed Testamentem
  i Księgą), opcje z `/api/bibles`; zgodnie z CR-24 zmiana wyboru
  aktualizuje tylko stan, wyszukiwanie dopiero po „Szukaj"/Enter;
  żądania `search`/`chapter` zawsze przesyłają `bible=`. Bez nowych
  zależności (D-S-6, vanilla JS).
- **Zakres wyników:** wyłącznie **jedna Biblia na zapytanie** (filtr
  zawęża też liczniki, fragmenty, paginację i rozdział). Scalanie
  wyników z wielu przekładów nie jest w tym CR (osobny CR w przyszłości).
- **Testy:** unit (rejestr, walidacja 400, `/api/bibles`, wybór kolekcji,
  pole `bible` w payload), acceptance (dwie kolekcje, load/skip/rebuild
  per przekład, izolacja wyników, determinizm), jsdom (selektor,
  CR-24, brak auto-search) + checklist manualny.
- **Wersja:** 0.12.0 (po CR-25 wycofanym; bieżąca 0.11.0 → 0.12.0);
  commit `feat(cr-26): ...`.
- **Uzasadnienie (antytezy):** jedna kolekcja + pole `translation`
  vs kolekcja na przekład — ta pierwsza łamie niezmiennik `doc_hash`
  → skip (różne pliki źródłowe, różne hashe w jednej kolekcji) i
  miesza IDF między tłumaczeniami → **odrzucona**; domyślne `bible=snp`
  vs parametr wymagany → jawność i spójność z CR-23 (decyzja
  użytkownika); tryb „wszystkie Biblie" od razu → **odrzucony**
  (mieszanie rankingów z różnych przestrzeni IDF to osobny CR).
- **Uwaga:** BUG-8 (brak Jl 3,6-21 w pliku SNP 2018) pozostaje wadą
  danych źródłowych; wybór BG1875 (pełny Jl 3) pozwala obejść brak.

### CR-27 | 2026-12-30 | Widoczne, nieaktywne opcje w trybie „formy"

*(zgłoszone przez użytkownika 2026-12-30: „When I switch to 'formy'
mode I want to see this options but first should be checked and second
uncheck and also both should be inactive - unavailable for chenge";
kolejność: po CR-26)*

- **Status:** wdrożony (commit `ccea5b6`, 2027-01-01).
- **Zakres (wyłącznie GUI, bez zmian w API i backendzie):** w trybie
  „formy" oba checkboxy opcji pozostają **widoczne, lecz zablokowane**
  (`disabled`):
  - „bez rozróżniania wielkości liter" — **zaznaczona**,
  - „bez ogonków" — **odznaczona**.
  W trybie „dokładnie" oba pola są aktywne i zachowują wybór
  użytkownika (przejście `dokładnie → formy → dokładnie` nie gubi
  jego stanu). Zmiana trybu nadal nie odpala wyszukiwania (CR-24);
  opcje pozostają wyłączne dla `exact` w API (CR-23).
- **Uzasadnienie:** stany te są faktyczną, sztywną semantyką trybu
  „formy" (lematyzacja ignoruje wielkość liter; `text_lemma` nie ma
  składania ogonków, `forms_ascii` usunięty w CR-23). Zamiast ukrywać
  checkboxy, GUI pokazuje ich niezmienność wprost — uczciwość
  interfejsu bez zmiany zachowania wyszukiwania.
- **Pliki:** `app.js` (synchronizacja stanu przy zmianie trybu,
  zapamiętanie stanu dla „dokładnie"), `styles.css` (wyszarzenie
  `input:disabled` + etykiety, `cursor: not-allowed`); `index.html`
  bez zmian; testy jsdom + punkt w checklist manualnym.
- **Wersja:** 0.12.1 (po CR-26 na 0.12.0); commit `feat(cr-27): ...`.
- **Antyteza:** ukrywanie opcji w „formy" (status quo z CR-23) —
  odrzucona przez użytkownika; zablokowane pole komunikuje regułę
  bez konieczności sięgania do specyfikacji. Ryzyko próby kliknięcia
  w nieaktywne pole mitygowane wyszarzeniem.

### CR-28 | 2026-12-30 | Etykieta trafności (względny %) przy każdym wersecie listy wyników

*(zgłoszone przez użytkownika 2026-12-30: „I want to have a label with
relevance score for each result that is presented in left column";
decyzje z dyskusji: względny %, per werset, wyłącznie lewa kolumna)*

- **Status:** wdrożony (2027-01-01, wersja 0.13.0).
- **Zakres:** każdy werset w listach fragmentów (lewa kolumna) dostaje
  etykietę **względnej trafności w procentach**
  `round(100 * score / max_score)`, gdzie `max_score` to najwyższy
  wynik w pełnym rankingu zapytania (deterministycznie, ADR-14;
  przy progu `counts_capped` z CR-17 — maksimum z pobranej głębokości).
  Najlepsze trafienie = `100`; ten sam werset ma identyczny %
  niezależnie od strony (normalizacja nie zależy od wycinka strony).
  Etykieta opcjonalnie z podpowiedzią (`title`) wyjaśniającą sens
  wartości. Widok rozdziału (prawa kolumna) i pozostałe pola
  kontraktu `results` bez zmian, poza nowym polem w wersecie.
- **Uzasadnienie formatu (antyteza):** surowy `score` nie nadaje się do
  prezentacji — zależy od ścieżki rankingu (RRF ≈ 0.03 dla `exact`/
  `forms`, nieograniczony BM25 przy `ignore_diacritics` i fallbacku
  BUG-11), więc byłby nieporównywalny między trybami i nieczytelny.
  Względny % jest zrozumiały i stabilny w obrębie zapytania (nie jest
  jednak miarą trafności bezwzględnej — stąd podpowiedź).
- **Antytezy (odrzucone):** etykieta na poziomie fragmentu (rozdziału)
  i etykieta w widoku rozdziału — użytkownik wybrał per werset i tylko
  lewa kolumna; powrót do usuniętych w CR-21 badge'ów parametrów
  dopasowania to odrębna funkcja (nie ta zmiana).
- **Pliki:** `shaping.py` (`ShapedVerse.relevance`, `max_score` w
  `shape_page`), `service.py` (`max_score` z rankingu), `app.js` +
  `styles.css` (render małej etykiety % przy referencji wersu,
  tooltip, bez zmian w `renderChapter`); testy unit, jsdom,
  acceptance (spójność % między stronami) + checklist manualny.
- **Kolejność / wersja:** po CR-26 (0.12.0) i CR-27 (0.12.1); CR-28
  zmienia kontrakt API → **0.13.0**; commit `feat(cr-28): ...`.

### CR-29 | 2026-12-30 | Usunięcie etykiety „wynik wybrany" z ramki zaznaczonego wersetu

*(zgłoszone przez użytkownika 2026-12-30 jako „New Bug": „Remove label
'wynik wybrany' in the frame that highlits selected result in right
column. Frame is enught. This label sometimes covers the verset text
that is below." Klasyfikacja: **CR, nie BUG** — etykieta pochodzi
ze szablonu D-S-6, więc implementacja jest zgodna ze specyfikacją;
zmiana wzorca GUI = zmiana specyfikacji)*

- **Status:** wdrożony (2027-01-01, wersja 0.13.1).
- **Diagnoza:** etykieta jest generowana pseudoelementem
  `.verse--selected::after { content: "wynik wybrany"; position:
  absolute; top: 6px; right: 8px; … }` w `app/search/static/styles.css`
  (linia 124), skopiowanym ze szablonu D-S-6
  (`docs/szablon-gui-wyszukiwarki-html.html`, linia 126). Spec
  W-S-9 używa pojęcia „podświetlenie «wynik wybrany»" dla stanu
  zaznaczenia (ramka + tło), nie nakładki tekstowej. Ponieważ
  etykieta jest pozycjonowana absolutnie nad wersem o paddingu
  `3px 8px`, nachodzi na tekst i czasem zasłania werset poniżej.
- **Zakres:** usunięcie reguły `.verse--selected::after` w
  `styles.css`; sam styl ramki i tła `.verse--selected` oraz
  logika zaznaczania/kliku/przewijania (`app.js`) zostają bez zmian.
  Szablon D-S-6 w `docs/` jest read-only dla agenta — CR odnotowuje
  celowe odstępstwo implementacji od szablonu do uwzględnienia
  przy kolejnej rewizji specyfikacji.
- **Testy / weryfikacja:** strażniczy test w
  `tests/unit/test_css_rules.py` (brak `content: "wynik wybrany"`
  w `styles.css`, analogicznie do strażnika `[hidden]` z BUG-7),
  punkt w checklist manualnym (ramka bez etykiety, tekst nie
  zasłonięty), ruff + unit + jsdom + acceptance, rebuild i
  weryfikacja wizualna w przeglądarce.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0)
  → **0.13.1** (zmiana wizualna, bez zmiany API); commit
  `feat(cr-29): ...`.
- **Antyteza:** etykieta pomagała zlokalizować zaznaczony werset po
  przewinięciu rozdziału — odrzucona przez użytkownika: ramka + tło
  wystarczają, a zasłanianie tekstu jest gorsze.

### CR-30 | 2026-12-30 | Operatory boolowskie `AND` / `OR` / `NOT` i cudzysłowy jako literal

*(zgłoszone przez użytkownika 2026-12-30: „Do we have CR to handle
boolean operators in user search phrase?", doprecyzowane w dyskusji:
składnia `slowo AND NOT slowo` / `slowo OR NOT slowo` zamiast
minuslisty, inkluzywny OR, AND > OR, bez nawiasów w v1, operatory
wyłącznie WIELKIMI literami, cudzysłowy jako escape, parser przed
normalizacją. Spec `SPEC-SEARCH.md` odrzucała operatory z furtką CR;
zmiana specyfikacji = ten CR)*

- **Status:** wdrożony (2027-01-01, wersja 0.14.0).
- **Gramatyka:**
  `zapytanie : term (OP term)*`, `OP = AND | OR`;
  `term : [NOT] element`; `element : słowo | fraza | "literal"`
  (fraza = słowa rozdzielone spacjami).
  - Operatory **wyłącznie WIELKIMI literami** (`AND`, `OR`, `NOT`);
    małe `and`/`or`/`not`, „i", „nie" to zwykłe słowa zapytania.
  - `NOT` **tylko** jako modyfikator termu po operatorze:
    `a AND NOT b` / `a OR NOT b`. Samotne `NOT` (`a NOT b`, `NOT a`)
    → **HTTP 400** (konwencja walidacji CR-23).
  - Priorytet **AND > OR**: `a AND b OR c` = `(a AND b) OR c`.
    **Nawiasy nie są obsługiwane w v1** (YAGNI; osobny CR w przyszłości).
  - `OR` jest **inkluzywny** (logiczne ∨), **nie XOR**:
    `p OR NOT q` ≡ p ∨ ¬q (odrzucenie tylko gdy ¬p ∧ q); w wersecie
    zawierającym oba słowa trafia. XOR nie istnieje w języku.
  - **Cudzysłowy** `"…"` oznaczają element literalny — wyłączają
    rozpoznawanie operatora (`"AND"` = szukanie słowa „AND"); poza
    operatorami są neutralne (`"On"` ≡ `On`, zwraca te same wyniki
    co `On`); niedomknięty cudzysłów → **HTTP 400**. Naprawiają
    dzisiejszą niespójność (`exact` szukał dosłownych znaków `"`,
    `forms` wycinał je przez tokenizację).
  - **Parser działa na surowym zapytaniu, przed wszelką normalizacją**:
    `ignore_case`, `ignore_diacritics` i lematyzacja dotyczą WYŁĄCZNIE
    termów, nigdy tokenów gramatyki (gdyby `AND` zlowerpowano do
    `and`, zapytanie cicho zmieniłoby sens na frazę — pułapka,
    przed którą ostrzega spec).
  - Zapytania **bez operatorów** działają dokładnie jak dziś (fraza
    sąsiednia, CR-23 / BUG-11 bez zmian). Puste wyniki (w tym gdy
    `NOT` wykluczy wszystko) → standardowy `no_matches` (W-S-4), bez
    sekcji „co usunięto".
- **Przykłady:** `ziemia AND cień`; `ziemia AND NOT cień`;
  `syn OR córka`; `syn OR NOT córka`; `ziemia sucha AND deszcz`;
  `"AND" OR ziemia`; `"On"` ≡ `On`; błędy 400:
  `ziemia NOT cień`, `NOT ziemia`, `"On`.
- **Mechanizm:** nowy parser (`app/search/query_lang.py`) → drzewo
  boolowskie; recall w `repository.py` odwzorowuje drzewo 1:1 na filtr
  Qdranta (`AND` → `must`, `OR` → `should`, `NOT` → `must_not`
  MatchText na polu trybu) jako nadzbiór weryfikacji; `verify.py`
  ewaluuje drzewo per werset (fraza = sąsiednia sekwencja, `AND` =
  obecność niezależna, `NOT` = nieobecność) i wyznacza zakresy
  podkreśleń dodatnich elementów (styl wg trybu). Ranking, liczniki
  i paginacja bez zmian — jedna zweryfikowana lista (ADR-14), więc
  spójność licznika z listą (D-S-9 w furtce specu) jest automatyczna.
- **Tryby:** `exact` (word-bounded literal, z opcjami wielkości
  liter/ogonków stosowanymi do termów) i `forms` (po lemacie).
- **GUI / zależności:** brak zmian w v1; brak nowych bibliotek
  (D-S-6, Z-S-x bez zmian).
- **Testy:** unit (parser: gramatyka, priorytet AND>OR, cudzysłowy,
  WIELKIE vs małe, błędy składni → 400, parser przed normalizacją;
  verify: AND/OR/NOT w obu trybach i `p OR NOT q`; repository:
  `must`/`should`/`must_not`), acceptance (zapytania mieszane,
  determinizm, spójność liczników/paginacji, `no_matches`),
  bramki ruff + unit + acceptance + rebuild i smoke live.
- **Kolejność / wersja:** po CR-26 (0.12.0), CR-27 (0.12.1),
  CR-28 (0.13.0), CR-29 (0.13.1) → **0.14.0**; commit `feat(cr-30): ...`.
- **Antytezy:** minuslista `-słowo` → odrzucona (słowny `NOT`);
  samotny `a NOT b` → odrzucony (wymagany operator); nawiasy w v1 →
  odrzucone (YAGNI); operatory niewrażliwe na wielkość liter →
  odrzucone (kolizje słów, normalizacja musi iść po parserze); XOR →
  nieobsługiwany; pominięcie cudzysłowów → odrzucone przez użytkownika
  (luka literalnego `AND` i niespójność `exact` vs `forms`).

### CR-35 | 2027-01-01 | Neutralne słownictwo w testach i dokumentacji (poza README)

*(zgłoszone przez użytkownika 2027-01-01: „I want to remove from tests and
markdown documents (Except README.md!) all words that are deeply connected
with Bible […] use only words that are not connected with Bible. This rule
should be added also to AGENTS.md"; decyzje z dyskusji: korpus rzeczywisty
zostaje, słowa testowe na neutralne występujące w korpusie; ocena
neutralności semantyczna, bez zamkniętej listy; struktura biblijna —
księgi, testamenty, adresy — zostaje jako model danych produktu; uwaga:
ID CR-33/CR-34 są już zarezerwowane dla zgłoszeń bezpieczeństwa — stąd
CR-35)*

- **Status:** wdrożony (2027-01-01, wersja 0.14.1).
- **Zasada (nowa reguła w AGENTS.md):** w testach i dokumentacji
  (wszystkie pliki `.md` poza `README.md`) nie używamy słów silnie
  związanych z Biblią/wiarą (np. Bóg, Jezus, Mojżesz, Baranek Boży,
  łaska, grzech, pokuta, miłość, modlitwa, kościół, anioł, Ewangelia).
  Ocena neutralności słowa jest semantyczna (dokonywana przy pracy nad
  zadaniem), nie zamkniętą listą słów. Wyjątek — struktura biblijna jako
  model danych produktu: numery i nazwy ksiąg, skróty (Rdz, Ap),
  testamenty, adresy wersetów (Rdz 1,1), nazwy kolekcji.
- **Zakres:** testy jednostkowe i akceptacyjne (słowa-zapytania i dane na
  neutralne słowa obecne w korpusie testowym, np. dzień, ziemia, woda,
  syn, zwierzęta; listy oczekiwane przegenerowane
  `tests/acceptance/generate_expected.py`); fixture
  `tests/fixtures/bible_small.xml` (treść wersetów neutralnymi zdaniami,
  struktura bez zmian); `tests/ui/*.js`; `fakes.py` (mapy lematów na
  neutralne pary nieregularne, np. dnia→dzień); dokumenty:
  `docs/SPEC-LOAD.md`, `docs/SPEC-SEARCH.md`,
  `tests/manual/gui-checklist.md`, `DECISIONS.md` oraz przykłady w
  treściach sekcji CR (wyłącznie zamiana słów, bez zmiany sensu —
  użytkownik zezwolił 2027-01-01).
- **Nie zmieniamy:** `data/Polish2018Bible*.xml` (rzeczywista treść
  produktu), `README.md` (wyłączony decyzją użytkownika), semantyki
  reguł W-x/W-S-x (te same reguły, inne słowa przykładowe), API,
  struktury ksiąg/testamentów.
- **Testy:** pełny zestaw (ruff + unit + jsdom + acceptance) na zielono;
  zmiana dotyczy danych testowych i dokumentacji — żadnych nowych
  zachowań; złote przypadki W-x zachowują sens po wymianie słów.
- **Wersja:** 0.14.1 (bez zmian w API); commit `feat(cr-35): ...`.

### CR-31 | 2026-12-30 | Udostępnialne URL-e: stan wyszukiwania i wybrany werset

*(zgłoszone przez użytkownika 2026-12-30: „When I hit search butto, the
URL in browser doesnt change. That means that I cant share search
results with somebody (send somebody the link). How to fix this?";
doprecyzowane: historia pushState + popstate oraz link do dokładnie
wskazanego fragmentu/wersetu)*

- **Status:** wdrożony (2027-01-01, wersja 0.15.0).
- **Zakres (wyłącznie GUI, bez zmian w API i backendzie):** stan
  potwierdzonego wyszukiwania i wybrany werset synchronizowane z URL
  przez vanilla History API (D-S-6):
  `/?q=…&match=…&ignore_case=…&ignore_diacritics=…&testament=…&book=…&page=…&sel=<book>,<chapter>,<verse>`
  - Pomijamy parametry domyślne (`match=exact`, wyłączone opcje,
    `page=1`, brak filtrów, brak `sel`); `URLSearchParams` koduje
    polskie znaki. `sel` to stabilny identyfikator
    `(book_number, chapter, verse)` determinujący otwarty rozdział
    i podświetlony werset.
  - **„Szukaj"/Enter i paginacja → `history.pushState`** (Wstecz/Dalej
    przechodzi między wyszukiwaniami i stronami; `popstate` odtwarza
    pełny stan: formularz, wyniki, stronę, rozdział, werset).
  - **Klik w wynik (wybór wersetu) → `history.replaceState`** —
    aktualizuje `sel` w bieżącym wpisie historii bez jej zaśmiecania;
    skopiowany link zawsze prowadzi do aktualnie wybranego wersetu.
  - **Zmiana trybu/filtrów/checkboxów bez „Szukaj" nie zmienia URL**
    (spójnie z CR-24; URL = stan potwierdzony).
  - **Otwarcie linka z parametrami** → wypełnienie formularza,
    automatyczne wykonanie wyszukiwania i (jeśli `sel`) otwarcie
    rozdziału + przewinięcie/podświetlenie wersetu. URL bez
    parametrów → strona startowa bez auto-search.
  - Walidacja liczbowych parametrów (`page`, `sel`, `book`) z obroną
    przed `NaN`; nieznane parametry ignorowane. Reguły GUI
    (BUG-1/5/6/7/10) bez zmian.
  - **Przycisk „Kopiuj link" obok „Szukaj"** (rozszerzenie zatwierdzone
    2026-12-30): kopiuje do schowka **aktualny stan** tą samą funkcją
    serializacji co URL-sync (z `sel`, gdy werset wybrany; przed
    pierwszym wyszukiwaniem nieaktywny lub kopiuje URL bazowy —
    decyzja implementacyjna). `navigator.clipboard.writeText(...)` +
    krótki komunikat potwierdzający; przy błędzie lub braku Clipboard
    API (HTTP poza `localhost` = nieSecure context) **fallback bez
    cichej porażki**: pole z URL-em do ręcznego skopiowania (próba
    `document.execCommand('copy')`, w ostateczności zaznaczenie
    tekstu). Bez zmian w API; vanilla JS (D-S-6).
- **Uwaga integracyjna:** po wdrożeniu CR-26 serializacja/deserializacja
  obejmuje też parametr `bible` (wymagany w API od CR-26).
- **Testy:** jsdom (serializacja, push/replace, odtwarzanie z URL-a
  wraz z `sel`, `popstate`, CR-24, błędne parametry, „Kopiuj link"
  z fake `navigator.clipboard`: sukces → komunikat, odrzucenie/brak
  API → fallback bez wyjątku), checklist manualny (skopiuj link →
  nowa karta → ten sam wynik/strona/werset; Wstecz/Dalej; przypadek
  HTTP-LAN z fallbackiem), ruff + unit + acceptance, rebuild i smoke live.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0),
  CR-29 (0.13.1), CR-30 (0.14.0) → **0.15.0**; commit `feat(cr-31): ...`.
- **Antytezy:** samo `replaceState` (odrzucone — użytkownik chce
  historii Wstecz/Dalej); `pushState` przy każdym kliku w werset
  (zalewa historię); osobne parametry rozdziału i wersetu (zbędne,
  `sel` wyznacza oba); zmiana URL przy niepotwierdzonych zmianach
  filtrów (sprzeczna z CR-24).

### CR-32 | 2026-12-30 | Porównanie przekładów wers w wers (osobna strona)

*(zgłoszone przez użytkownika 2026-12-30: „I want to store multiple Bibles
editions (available in data/) in a way that will easly allow me to make
a comparions of them. So in example I can select compare Edition1 and
Edition2, than i must select Book and chapter and I see verse to verse
comparition in table"; decyzje z dyskusji: 8 przekładów jako podzbiory
Rdz/Wj 1-2, dokładnie 2 przekłady, tabela bez znaczników różnic,
fizyczny podział na dwie strony z nawigacją, Qdrant jako jedyne
źródło danych)*

- **Status:** wdrożony (2027-01-01, wersja 0.16.0).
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

### CR-33 | 2027-01-01 | Zmiana konwencji testów UI na czytelną, wykonywalną specyfikację zachowania

- **Status:** wdrożony (2027-01-01). Decyzja narzędziowa:
  **na razie wariant zapasowy node:test + jsdom** (2027-01-01) — Playwright
  (Apache-2.0) pozostaje celem docelowym, ale jego przeglądarki nie działają
  na tym systemie (NixOS blokuje dynamicznie linkowane binarki; wymaga
  włączenia nix-ld przez użytkownika). Konsekwencja wg CR-33: test
  rzeczywistego schowka jest niemożliwy w jsdom — zastąpiony testem
  kontraktu wywołania (atrapa), z zapisem w macierzy pokrycia.
  Wdrożenie: 47 testów e2e w `tests/e2e/{search,compare}/`
  (happy-path/alternative-path); stary zestaw `tests/ui/` usunięty
  za wyraźną zgodą użytkownika po zakończeniu migracji; macierz pokrycia:
  `tests/e2e/migration-matrix.md`.
- **Problem:** Obecne testy UI łączą sprawdzanie zachowania aplikacji ze szczegółami implementacji. Wywołują wewnętrzne funkcje, odczytują globalny stan, ręcznie wywołują zdarzenia i używają ustalonych uśpień. Część sprawdzeń dotyczy mechanizmów wewnętrznych zamiast rezultatów widocznych dla użytkownika. Obszerne testy łączą kilka reguł, a moduły pomocnicze zawierają dane i oczekiwania trudne do odczytania bez analizy ich definicji. Zielony test nie zawsze potwierdza zabezpieczenie wymaganego zachowania. Brakuje również formalnego warunku bezpiecznego zastąpienia obecnego zestawu nowym.
- **Rozwiązanie:** Wprowadzić nową konwencję testów UI jako czytelnej, wykonywalnej specyfikacji zachowania aplikacji. Testy mają opisywać zachowanie z perspektywy użytkownika oraz kontraktu HTTP i być zrozumiałe bez znajomości implementacji interfejsu użytkownika (ang. frontend). Zmiana obejmuje granicę testu, strukturę scenariusza, nazewnictwo, dane testowe i sposób weryfikacji, a nie tylko zamianę biblioteki lub składni.

  Nowy zestaw powstaje **równolegle z istniejącym zestawem**. Stare testy pozostają bez zmian i nadal są uruchamiane. Ich usunięcie jest dozwolone dopiero po wykazaniu równoważnego pokrycia zachowań, wspólnym przeglądzie i wyraźnej akceptacji.

  Rekomendowanym narzędziem jest Playwright Test z prawdziwą przeglądarką, prawdziwym interfejsem użytkownika i atrapą odpowiedzi HTTP na granicy sieci. Decyzja o dodaniu nowej zależności jest odrębna od akceptacji konwencji i wymaga osobnego zatwierdzenia. Językiem testów jest JavaScript; TypeScript wymaga osobnej akceptacji (dodatkowy łańcuch budowania). Jeżeli zależność zostanie odrzucona, wariantem zapasowym jest obecny `node:test` z `jsdom` i tym samym kontraktem testowym. Nie należy prowadzić dwóch docelowych architektur równocześnie.

- **Zakres:**
  - **Obejmuje:**
    - nową konwencję pisania i nazywania testów UI;
    - granicę czarnej skrzynki (ang. black box) dla testów UI;
    - strukturę Given/When/Then;
    - deterministyczną atrapę HTTP, konstruktory danych testowych i oczekiwane komunikaty należące do testów;
    - równoległe napisanie nowego zestawu oraz macierz pokrycia starego zestawu;
    - warunki potwierdzenia równoważności i późniejszego usunięcia starych testów;
    - dokumentację uruchamiania obu zestawów w okresie przejściowym.
  - **Nie obejmuje:**
    - zmiany zachowania aplikacji, API ani wyglądu interfejsu użytkownika;
    - zmiany treści SPEC-LOAD i SPEC-SEARCH;
    - przepisywania serwerowych testów `pytest`, które pozostają osobną warstwą;
    - przenoszenia logiki wyszukiwania lub grupowania do testów UI;
    - dodania nowej zależności bez osobnej akceptacji;
    - usuwania starych testów przed spełnieniem warunków migracji;
    - commitów i wypychania zmian bez wyraźnego pozwolenia.

- **Wymagania dotyczące czytelności testów:**
  1. **Jeden test sprawdza jedną regułę zachowania.** Niezależne reguły nie mogą być ukrywane w jednym obszernym scenariuszu. Duże testy CR-23 i CR-31 należy podzielić.
  2. **Nazwa testu opisuje wyłącznie obserwowalne zachowanie.** Nie umieszcza się w niej prefiksu z identyfikatorem. Znany identyfikator W/Z/D/UC, CR, BUG albo dotychczasowej nazwy regresji można zachować w komentarzu bezpośrednio nad testem. Nie wolno wymyślać nowych identyfikatorów. Nazwy testów i komentarze pozostają po angielsku.
  3. **Test ma trzy oznaczone części: przygotowanie (ang. Given), działanie (ang. When) i oczekiwany skutek (ang. Then).**
     - `Given` zawiera dane, atrapę HTTP, otwarcie strony i osiągnięcie stanu początkowego. Sprawdzenia w tej części potwierdzają wyłącznie warunek wstępny.
     - `When` zawiera jedną czynność użytkownika, której dotyczy test.
     - `Then` zawiera skutki obserwowalne w interfejsie, adresie URL, żądaniach HTTP lub schowku.
     - Potrzeba drugiego niezależnego `When` jest sygnałem do podziału testu.
     - Nie wprowadza się Cucumbera, Gherkina ani funkcji `given()`, `when()` i `then()` wyłącznie dla uzyskania składni.
     - `test.step` stosuje się tylko w długim scenariuszu, gdy poprawia raport lub czytelność. Krok opisuje czynność użytkownika, nie wewnętrzną funkcję aplikacji.
  4. **Dane testowe mają nazwane pola.** Nie stosuje się nieopisanych argumentów pozycyjnych ani końcowych wartości logicznych, których znaczenia nie da się odczytać bez definicji funkcji.
  5. **Konstruktory danych i oczekiwane komunikaty należą do testów.** Test nie importuje produkcyjnych stałych ani produkcyjnych konstruktorów odpowiedzi jako własnych oczekiwań, ponieważ potwierdzałby wtedy samego siebie.
  6. **Każdy test otrzymuje świeże dane.** Konstruktor zwraca nowy obiekt. Test nie usuwa pól ze współdzielonego obiektu ani nie zależy od mutacji wykonanych przez inny test.
  7. **Asercje wyrażają znaczenie**, na przykład `toBeVisible`, `toHaveText`, `toHaveCount`, `toBeDisabled`, zamiast porównywania pośrednich wartości logicznych.
  8. **Dokładny tekst jest sprawdzany tam, gdzie tekst jest wymaganiem.** Dotyczy to zwłaszcza polskiej odmiany liczników, komunikatów i podpowiedzi (ang. tooltip).
  9. **Lokalizatory opierają się na roli i dostępnej nazwie**, jeśli obecny HTML na to pozwala. Selektory CSS pozostają w warstwie `App`, a nie są rozproszone po testach. Test nie zawiera `getElementById` ani długich selektorów. Jeżeli dostępna nazwa lub rola wymaga doprecyzowania, dozwolone są dodatki atrybutów dostępności (ARIA/role) w HTML — bez zmiany zachowania, wyglądu i API.
  10. **Pliki grupuje się według funkcjonalności i klasy scenariusza**
      (happy-path / alternative-path) w ramach katalogu funkcjonalności
      (`search/`, `compare/`); w obrębie pliku testy porządkuje się według
      reguł ze specyfikacji. Granica klas: happy-path = przebieg zgodny
      z intencją użytkownika; alternative-path = odchylenia od tego
      przebiegu: stany puste (no_matches, pusty rozdział), błędne wejścia
      (400, invalid_ref), awarie i ponowienia, odpowiedzi opóźnione lub
      poza kolejnością, fallbacki (schowek). Identyfikatory CR i BUG
      mogą pozostać w komentarzach jako ślad historyczny.
  11. **Przypadki tablicowe mają nazwane wiersze.** Stosuje się je między innymi dla odmiany liczników, aby każdy przypadek był czytelny w raporcie.
  12. **Odrębne warunki brzegowe mają odrębne testy.** Przykładowo odrzucenie zapisu do schowka i brak Clipboard API nie mogą być ukryte w jednym scenariuszu.
  13. **Duplikatów nie scala się automatycznie.** BUG-3 z CR-12 oraz BUG-5 z CR-12 można połączyć dopiero po potwierdzeniu, że opisują tę samą regułę ze specyfikacją. Wspólny test zachowuje oba identyfikatory w komentarzu.
  14. **Nie stosuje się migawek całego DOM.** Migawka jest dopuszczalna tylko w osobnym teście układu graficznego. Klasy CSS sprawdza się wyłącznie wtedy, gdy są jawnym kontraktem stylu lub stanu.
  15. Kod, identyfikatory, komentarze i nazwy testów pozostają po angielsku. Oczekiwane teksty widoczne w interfejsie pozostają po polsku.
  16. Dane testowe i teksty pomocnicze przestrzegają CR-35 (słownictwo neutralne, bez słów związanych z Biblią/wiarą).

- **Wymagania dotyczące granicy czarnej skrzynki:**
  1. Test wykonuje czynności dostępne dla użytkownika: otwiera stronę lub adres, wypełnia pola, klika kontrolki, przechodzi między stronami i korzysta z przycisków Wstecz oraz Dalej.
  2. Test może obserwować wyłącznie:
     - widoczny interfejs użytkownika;
     - adres URL i rzeczywiste działanie historii przeglądarki;
     - żądania HTTP oraz ich parametry;
     - schowek systemowy, gdy test dotyczy kopiowania.
  3. Test nie może:
     - importować ani wywoływać kodu produkcyjnego;
     - wywoływać funkcji globalnych, takich jak `renderChapter`, `handleSearchResponse`, `ensureChapter` lub `showStatus`;
     - czytać `window.state`, prywatnych pól, liczników wywołań lub `gui.calls`;
     - zmieniać przez JavaScript kontrolek oznaczonych jako `disabled`, skoro użytkownik nie może ich zmienić;
     - wstrzykiwać sztucznego DOM, jeżeli taki stan nie może powstać przez interfejs lub odpowiedź API;
     - używać ustalonego `setTimeout` do synchronizacji;
     - sprawdzać `history.length` zamiast rzeczywistego zachowania przycisku Wstecz;
     - sprawdzać szczegółów implementacji, które nie są wymaganiem specyfikacji.
  4. Parametry HTTP porównuje się jako sparsowany obiekt, na przykład przez `URL.searchParams`, a nie przez `url.includes(...)`. Porównanie nie może zależeć od kolejności parametrów ani kodowania spacji.
  5. Odpowiedzi opóźnione i przychodzące poza kolejnością są jawnie sterowane przez atrapę HTTP. Nie buduje się własnego systemu czekania ani nie przenosi uśpień do testów.
  6. Nieobsłużone żądanie API przerywa test podczas sprzątania przystawki (ang. fixture). Test „nic nie zostało wysłane” nie może opierać się na zgadywaniu czasu oczekiwania. Jeżeli aplikacja wprowadzi odkładanie wywołania (ang. debounce), atrapa musi otrzymać jawne okno obserwacji.
  7. Przed migracją należy potwierdzić w repozytorium rzeczywiste punkty końcowe (ang. endpoints) i schematy odpowiedzi, w tym endpoint listy przekładów. Nie wolno bez sprawdzenia przenosić założeń ze starych modułów pomocniczych.

- **Wymagania dotyczące warstwy wsparcia:**
  1. Warstwa wsparcia ma być mała i mieć rozdzielone odpowiedzialności:
     - `App`: czynności użytkownika i obserwowalne lokalizatory;
     - `ApiStub`: trasy HTTP, dziennik żądań i odpowiedzi opóźnione;
     - `Clipboard`: dostęp do schowka oraz jego awarie;
     - konstruktory danych: deterministyczne odpowiedzi API;
     - oczekiwane komunikaty: teksty należące do testów.
  2. Nie tworzy się uniwersalnego obiektu typu `gui`, który robi wszystko, ani drugiego wszechobecnego modułu pomocniczego.
  3. Nie tworzy się własnych asercji dla każdej drobnostki ani własnego frameworka czekania.
  4. `ApiStub` udostępnia kolejne odpowiedzi, odpowiedzi wyliczane z bieżącego żądania, dziennik żądań, jawne wstrzymywanie odpowiedzi i czekanie na zdarzenia sieciowe.
  5. `openResult(2)` oznacza drugi wynik widoczny dla użytkownika, nie drugi element wewnętrznej tablicy.
  6. Wspólne konstruktory rozdziałów i fragmentów mogą skracać przygotowanie, ale nie mogą ukrywać danych istotnych dla sprawdzanej reguły.

- **Przykład testu w nowej konwencji:** Poniższy wzorzec zakłada docelowe przystawki `app` i `api` oraz konstruktory danych należące do testów. Ilustruje konwencję i nie przesądza wyboru narzędzia. Zakłada również, że `result--selected` jest jawnym kontraktem stanu zaznaczenia. Jeżeli interfejs udostępnia semantyczny atrybut zaznaczenia, należy użyć go zamiast klasy CSS.

  ```ts
  import { test, expect } from "../support/test";
  import { ok } from "../support/http-api";
  import {
    exodusChapter,
    exodusFragment,
    genesisChapter,
    genesisFragment,
    searchResponse,
  } from "../support/data";

  // Spec: UC-S-1 / Z-S-5
  test(
    "result click moves selection and preserves the list",
    async ({ app, api }) => {
      // Given two search results and the first chapter open
      api.onSearch(
        ok(
          searchResponse({
            fragments: [genesisFragment(), exodusFragment()],
          })
        )
      );
      api.onChapter((request) =>
        ok(request.query.book === "1" ? genesisChapter() : exodusChapter())
      );

      await app.open();
      await app.searchFor("deszcz");

      await expect(app.results).toHaveCount(2);
      await expect(app.result(1)).toHaveClass(/result--selected/);
      await expect(app.chapterTitle).toContainText("Rodzaju");

      // When the user opens the second result
      await app.openResult(2);

      // Then the second chapter opens, selection moves and the list remains
      await expect(app.chapterTitle).toContainText("Wyjścia");
      await expect(app.result(2)).toHaveClass(/result--selected/);
      await expect(app.result(1)).not.toHaveClass(/result--selected/);
      await expect(app.results).toHaveCount(2);
    }
  );
  ```

  W tym przykładzie `Given` przygotowuje odpowiedzi HTTP i potwierdza stan początkowy. `When` zawiera wyłącznie kliknięcie drugiego wyniku przez `app.openResult(2)`. `Then` sprawdza skutki widoczne dla użytkownika. Test nie importuje kodu produkcyjnego, nie odczytuje `window.state` i nie używa uśpień. Identyfikatory reguł znajdują się w komentarzu nad testem, a nazwa testu opisuje wyłącznie zachowanie.

- **Równoległa migracja i warunek usunięcia starych testów:**
  1. Przed przepisywaniem sporządza się spis wszystkich obecnych przypadków testowych.
  2. Dla każdego przypadku prowadzi się macierz pokrycia zawierającą co najmniej:
     - identyfikator reguły albo dotychczasową nazwę regresji;
     - nazwę starego testu;
     - nazwę nowego testu lub testów;
     - obserwowalne zachowanie i odpowiadające mu sprawdzenia;
     - status: do przepisania, w trakcie, pokryte, potwierdzone albo świadomie wyłączone z uzasadnieniem.
  3. Struktura katalogów: `tests/e2e/search/` oraz `tests/e2e/compare/`;
      w każdym pliki `happy-path.test.js` i `alternative-path.test.js`
      (maksymalnie 3 pliki na funkcjonalność; trzeci powstaje tylko, gdy
      któryś przekroczy ~600 linii). Wspólna warstwa wsparcia w
      `tests/e2e/support/`.
  4. Najpierw pionowy wycinek: w `search/happy-path.test.js` scenariusz
      „wyszukaj → wyniki → klik → rozdział", w
      `search/alternative-path.test.js` awaria z ponowieniem i odpowiedź
      poza kolejnością. Dalsze testy dołączają do tych plików według
      macierzy pokrycia.
  5. W okresie przejściowym oba zestawy mają oddzielne komendy uruchamiania i są uruchamiane równolegle. Stary zestaw nie jest osłabiany ani wyłączany.
  6. Nowy test jest gotowy tylko wtedy, gdy spełnia wymagania czytelności, jest izolowany i został sprawdzony przez celowe zepsucie zachowania. Test musi wtedy faktycznie upaść, a zmiana celowo wprowadzona do kodu musi zostać później cofnięta.
  7. Scenariusze asynchroniczne uruchamia się wielokrotnie, na przykład przez 20 powtórzeń, aby wykryć wyścigi (ang. race conditions).
  8. Każde zachowanie ze starego zestawu musi mieć wskazany nowy test. Sprawdzenie dotyczące wyłącznie szczegółu implementacji może zostać pominięte tylko po jawnym uzasadnieniu i osobnej akceptacji. Nie wolno cicho porzucać przypadków.
  9. Zielone wyniki obu zestawów ani procent pokrycia kodu nie wystarczają do potwierdzenia równoważności.
  10. Dopiero po kompletnej macierzy, wspólnym przeglądzie i wyraźnej akceptacji wolno usunąć stare testy. Usunięcie stanowi osobny krok, a po nim usuwa się wyłącznie nieużywane elementy starych modułów pomocniczych.

- **Szczególne zasady dla obecnych przypadków:**
  - BUG-1 i kliknięcie wyniku wykonuje się przez rzeczywiste kliknięcia. Ponawianie porównuje pełny adres żądania błędnego i ponowionego.
  - Test odpowiedzi opóźnionej używa trzech różnych rozdziałów, aby jednoznacznie pokazać, że nowsza odpowiedź została wyświetlona przed starszą. Jeżeli interfejs blokuje kolejne kliknięcie, nowsze żądanie wywołuje się przez nowe wyszukiwanie, a nie przez funkcję wewnętrzną.
  - `no_matches` i `invalid_ref` pochodzą z atrapy HTTP. Dla `chapter_view` zachowuje się podświetlenie; klasę układu przenosi się do osobnego testu wizualnego albo pomija, jeżeli układ nie jest kontraktem.
  - Przypadek uszkodzonych danych przepisuje się na uszkodzoną odpowiedź API. Jeżeli taki stan nie może powstać przez API lub interfejs, migrację tego przypadku zatrzymuje się do osobnej decyzji. Nie wstrzykuje się sztucznego DOM.
  - CR-17 pozostaje osobnym testem. Zamiast `window.state.totalPages` sprawdza się tekst stronicowania i parametry kolejnego żądania.
  - ISSUE-2 otrzymuje nazwane przypadki tablicowe. ISSUE-8 pozostaje osobną regułą: sukces usuwa stary błąd.
  - BUG-10 sprawdza tylko wyświetlanie grup. Grupowanie po stronie serwera należy do testów serwerowych.
  - CR-23 dzieli się na tryb domyślny, przełączenie, widoczność opcji i potwierdzone żądanie. CR-31 dzieli się na adres wyszukiwania, stronicowanie, zastępowanie zaznaczenia, otwarcie odnośnika, błędne parametry, `popstate`, kopiowanie i niepotwierdzone zmiany.
  - Historię sprawdza się rzeczywistym przyciskiem Wstecz. Niepotwierdzone zmiany sprawdza się przez adres URL oraz liczbę żądań przed potwierdzeniem i po nim.
  - Sukces kopiowania używa rzeczywistego schowka z uprawnieniem przeglądarki. Odrzucenie zapisu i brak Clipboard API pozostają osobnymi testami.

- **Wpływ na specyfikację (propozycja docelowa v0.9.0):**
  - SPEC-LOAD i SPEC-SEARCH pozostają bez zmian.
  - Wersja aplikacji bez zmian (zmiana wyłącznie deweloperska; nowe zależności wyłącznie dev).
  - Zmianie ulega sposób pisania, organizowania i uruchamiania testów UI oraz dokumentacja tego procesu.
  - Nie zmienia się publiczne API ani zachowanie aplikacji.
  - Jeżeli podczas migracji okaże się, że wymagane zachowanie nie da się wyrazić jako czarną skrzynkę, powstaje osobne zgłoszenie BUG albo CR. Niniejszy CR nie służy do cichej zmiany wymagań lub kodu produkcyjnego.

- **Uzasadnienie:** Obecna konwencja łączy sprawdzanie zachowania ze szczegółami implementacji, co utrudnia czytanie testów i bezpieczne zmiany kodu. Przeniesienie punktu obserwacji na interfejs użytkownika i HTTP pozwala testom opisywać wymagania niezależnie od implementacji. Równoległa migracja z macierzą pokrycia ogranicza ryzyko utraty zabezpieczeń. Sprawdzenie przez celowe zepsucie zachowania weryfikuje, czy test rzeczywiście wykrywa regresję. Przeniesienie identyfikatorów do komentarzy skraca nazwy testów bez utraty powiązania ze specyfikacją.

- **Ryzyko:**
  - Playwright jest wolniejszy od `jsdom` i wymaga nowej zależności. Ryzyko ogranicza osobna decyzja narzędziowa oraz wariant zapasowy.
  - Warstwa wsparcia może rozrosnąć się do kolejnego frameworka. Ograniczają to małe kontrakty, rozdzielone odpowiedzialności i zakaz budowania własnego systemu czekania.
  - Nowe testy mogą wyglądać poprawnie, ale przeoczyć część starych sprawdzeń. Ograniczają to macierz pokrycia, celowe zepsucie zachowania i obowiązkowa akceptacja przed usunięciem starego zestawu.
  - Utrzymywanie dwóch zestawów zwiększa koszt okresu przejściowego. Ogranicza go migracja małymi grupami, bez jednoczesnego przepisywania całości.
  - Scalanie duplikatów może usunąć ślad historyczny albo połączyć różne reguły. Wymagane jest potwierdzenie wspólnej reguły i zachowanie wszystkich identyfikatorów w komentarzu.
  - Usunięcie identyfikatorów z nazw testów może utrudnić wyszukiwanie powiązań ze specyfikacją. Ograniczają to jednolity komentarz nad testem oraz macierz pokrycia.
  - Niektóre obecne przypadki mogą być niemożliwe do odtworzenia jako czarna skrzynka. Wymagają jawnej decyzji, a nie obejścia przez sztuczny DOM lub dostęp do stanu wewnętrznego.

- **Kryteria akceptacji:**
  - Decyzja narzędziowa jest odnotowana, a nowa zależność nie jest dodana bez osobnej akceptacji.
  - Nowy zestaw działa równolegle ze starym, a stary zestaw pozostaje niezmieniony i uruchamiany.
  - Macierz pokrycia obejmuje wszystkie stare przypadki i nie zawiera przypadków bez statusu lub uzasadnienia.
  - Nazwy nowych testów opisują zachowanie bez prefiksów identyfikatorów, a powiązania ze specyfikacją są zachowane w komentarzach lub macierzy pokrycia.
  - Wszystkie nowe testy spełniają wymagania czytelności, granicy czarnej skrzynki, izolacji i determinizmu.
  - Każdy nowy test przechodzi sprawdzenie przez celowe zepsucie zachowania, a scenariusze asynchroniczne przechodzą wielokrotne uruchomienie.
  - Przed usunięciem starych testów wspólny przegląd potwierdza pokrycie wszystkich wymaganych zachowań i kończy się wyraźną akceptacją.
  - Stare testy i nieużywane moduły pomocnicze są usuwane dopiero po tej akceptacji, jako osobny krok.
  - Testy serwerowe `pytest` oraz zachowanie aplikacji pozostają bez zmian.

### CR-34 | 2027-01-01 | Ujednolicone podkreślenie trafień: pełne w każdym trybie; usunięcie objaśnień podkreśleń z interfejsu

*(zmiana CR-34 przez użytkownika 2027-01-01 przed wdrożeniem — uproszczenie:
„I don't want to have different styles of underline. Regardless of search
mode I want to have solid underline. Also remove explanation of underlines
from GUI"; poprzednia koncepcja stylu per słowo — ODRZUCONA)*

- **Status:** wdrożony (2027-01-01).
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

### CR-36 | 2027-01-01 | Adresy stron bez rozszerzeń: /compare i / (bez tras *.html, bez przekierowań)

*(zgłoszone przez użytkownika 2027-01-01 jako „second issue" do uproszczeń
CR-34: „I don't want to have *.html extensions in URL address";
doprecyzowanie: „I don't want any 308 redirections — development phase,
no SEO or backward compatibility"; obejmuje /index.html z naprawy BUG-13)*

- **Status:** wdrożony (2027-01-01).
- **Problem:** adresy stron zawierają rozszerzenia: `/compare.html` (CR-32) i `/index.html` (obronna trasa z BUG-13). Kanoniczne adresy: `/` (wyszukiwanie) i `/compare` (porównanie) — bez rozszerzeń.
- **Zachowanie docelowe:**
  - `GET /compare` — serwuje stronę porównania (pełny kontrakt jak dotychczas: statyki `no-cache`);
  - trasy `/compare.html` i `/index.html` **USUNIĘTE** — odwołania dają 404 (faza rozwoju: bez przekierowań, bez kompatybilności wstecz, decyzja użytkownika);
  - frontend: wszystkie odnośniki i wpisy historii na `/compare` (nawigacja w `index.html` i `compare.html`, `pushState`/`replaceState` w `compare.js`; link „Szukaj" bez zmian: `/`);
  - adres porównania (CR-32/31): `/compare?bible1=...&bible2=...`.
- **Mechanizm:** `api.py` — trasa `/compare`; usunięcie tras `/compare.html` i `/index.html`; pliki pozostają na dysku (`index.html`, `compare.html` — konwencja statyków bez zmian); testy: unit API (`/compare` → 200 + no-cache; `/compare.html` → 404; `/index.html` → 404 — test BUG-13 przepisany na negację), e2e compare (adresy `/compare`), README (adresy), checklist manualny (sekcja 9).
- **Nie zmieniamy:** zachowania stron, kontraktu API JSON, pozostałych adresów (`/`, `/static/*`).
- **Wersja:** 0.17.1 (po CR-34: 0.17.0); commit `feat(cr-36): ...`.
- **Uzasadnienie (antytezy):** przekierowania 308 z tras z rozszerzeniem — odrzucone przez użytkownika (faza rozwoju: bez SEO i kompatybilności wstecz); serwowanie obu wariantów równolegle — odrzucone (duplikaty adresów); zachowanie trasy `/index.html` „na obronę" — odrzucone (sprzeczne z zasadą bez rozszerzeń; BUG-13 naprawiony u źródła: linki na `/`).

### CR-37 | 2027-01-01 | Dwie nowe strony: lista przekładów (z BIBLES.md) i instrukcja wyszukiwania, obie po angielsku

*(zgłoszone przez użytkownika 2027-01-01: "I want two additional sites:
1) contains the list of Bibles as described in BIBLES.md; 2) the page
that explains how to search for a non-technical user. Both in English.
The search-help link should be visible only on the search page, not on
the compare page". Doprecyzowane przez użytkownika: adresy /bibles
i /help; link do listy przekładów widoczny na obu stronach; cała treść
BIBLES.md po angielsku)*

- **Status:** wdrożony (2027-01-01).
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
