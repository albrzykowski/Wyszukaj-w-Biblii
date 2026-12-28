# CHANGE-REQUESTS — zgłoszenia zmian (CR)

Wszystkie zgłoszenia zmian (ang. Change Request, CR) do obu specyfikacji
(`SPEC-LOAD.md`, `SPEC-SEARCH.md`) trzymamy w tym jednym pliku: jedna
sekcja na jedno zgłoszenie, nowe dodajemy na końcu (dodaje je użytkownik).
**CR = propozycja zmiany specyfikacji lub nowej funkcji** — wdrażany po
akceptacji użytkownika; wsteczne CR (CR-4..CR-11) dokumentują zmiany już
wdrożone, których specyfikacja jeszcze nie opisuje (treść do wbudowania
w specyfikację przy jej następnej rewizji).
Specyfikacje odwołują się do zgłoszeń przez identyfikator (np. „CR-1");
ten plik jest częścią źródła prawdy (hierarchia: `AGENTS.md`).

*Plik źródłowy: `docs/SPEC-LOAD.md` (sekcja 8) · Stan: zaimplementowany (v0.6)*

### CR-1: Odporność na brak ogonków (pole `text_ascii`, indeks `bm25_ascii`)

- **Status:** przyjęty, do wbudowania w wersję 0.6.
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
- **Ryzyko:** kolizje po usunięciu ogonków („łaska"/„laska") - po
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

- **Status:** przyjęty, do wbudowania w wersję 0.7.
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

- **Status:** przyjęty i wdrożony — progu pilnują testy jednostkowe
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
