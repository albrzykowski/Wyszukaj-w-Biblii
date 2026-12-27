# CHANGE-REQUESTS — zgłoszenia zmian (CR)

Wszystkie zgłoszenia zmian (ang. Change Request, CR) do obu specyfikacji
(`SPEC-LOAD.md`, `SPEC-SEARCH.md`) trzymamy w tym jednym pliku: jedna
sekcja na jedno zgłoszenie, nowe dodajemy na końcu (dodaje je użytkownik).
Specyfikacje odwołują się do zgłoszeń przez identyfikator (np. „CR-1");
ten plik jest częścią źródła prawdy (hierarchia: `AGENTS.md`).
Nagłówek i treść sekcji CR przenosimy bez zmian (słowo w słowo);
nad sekcją podajemy tylko metadane: plik źródłowy i stan wdrożenia.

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
