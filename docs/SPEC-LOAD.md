# SPECYFIKACJA FUNKCJONALNOŚCI: ŁADOWANIE-XML (BUDOWA INDEKSU KORPUSU)

System: Wyszukiwarka Biblijna
Wersja: 0.5 (zakres: wyłącznie budowa indeksu; wyszukiwanie osobno)

## 1. CEL FUNKCJONALNOŚCI

Funkcjonalność wczytuje zamknięty korpus Biblii (SNP 2018, plik XML)
do bazy Qdrant. System analizuje strukturę pliku XML, sprowadza wyrazy
do form podstawowych, tworzy wektorowe opisy znaczenia tekstu oraz
indeksy słowne BM25 (dla oryginału i dla form podstawowych), a także
zapisuje pełne dane opisowe każdego wersetu. Proces jest automatyczny,
powtarzalny i działa według zasad z sekcji 3.

## 2. SŁOWNIK POJĘĆ

- **Korpus** - plik XML Biblii (źródło: Polish2018Bible.xml
  z repozytorium Beblia). Struktura korpusu:
  Testament -> Księga -> Rozdział -> Werset.
- **SNP** - Święte Pismo Starego i Nowego Przymierza (wydanie 2018).
- **Werset** - najmniejsza część tekstu Biblii (według słownika PWN).
- **Wpis** (ang. point) - jeden werset zapisany w bazie: tekst,
  dane opisowe i wektory.
- **Lemat** (ang. lemma) - forma podstawowa wyrazu,
  np. „pustyni" -> „pustynia".
- **Suma kontrolna pliku** (`doc_hash`) - SHA-256 całego pliku XML.
- **Suma kontrolna wersetu** (`verse_hash`) - SHA-256 odniesienia
  i tekstu wersetu.
- **Wektor gęsty** (ang. dense vector; nazwa pola: `dense`) - wektor
  liczb opisujący sens tekstu; pozwala porównywać teksty pod kątem
  sensu, a nie tylko słów.
- **Wektor rzadki** (ang. sparse vector) - wektor, w którym prawie
  wszystkie wartości to zera; opisuje obecność pojedynczych słów.
  Używa go indeks słowny BM25.
- **Indeks słowny BM25** - opisuje każdy werset jako zbiór słów
  z wagami. Waga słowa zależy od tego, jak często występuje ono
  w wersecie i jak rzadkie jest w całym korpusie (waga IDF).
  Pozwala szukać po słowach kluczowych.
- **Kolekcja** (ang. collection; nazwa: `bible_snp`) - zbiór wpisów
  w bazie Qdrant. Każdy wpis należy do dokładnie jednej kolekcji.
  Baza ma jedną kolekcję: `bible_snp`.
- **Dane opisowe** (ang. payload) - pola tekstowe i liczbowe zapisane
  przy wpisie.

## 3. ZASADY NADRZĘDNE

- **Z-1.** System tylko odczytuje plik źródłowy XML i nigdy go
  nie zmienia. Plik można poprawić; zmiana treści zmienia sumę
  kontrolną pliku i system traktuje go jako nowy dokument.
- **Z-2.** Bez `--force`: ta sama suma kontrolna pliku oznacza
  pominięcie całości bez użycia modeli i bez zmian w bazie.
- **Z-3.** Każdy wpis w bazie ma pełne dane opisowe i `verse_hash`
  (ślad pochodzenia, ang. provenance).
- **Z-4.** Powtarzalność: ten sam plik i ta sama wersja kodu dają
  ten sam indeks.
- **Z-5.** Przebieg zapisujemy w dzienniku (format JSON Lines,
  patrz D-3) oraz wypisujemy podsumowanie na ekranie.

## 4. WYMAGANIA

### 4.1. Budowa indeksu

Przepływ danych (krok po kroku):

1. Plik XML -> lista wersetów w pamięci programu (W-2).
   Element listy ma: testament, numer księgi, numer rozdziału,
   numer wersetu, tekst.
2. Element listy -> dane opisowe wpisu (W-3).
3. Pole `text` -> formy podstawowe -> pole `text_lemma` (W-4).
4. Pole `text` -> wektor gęsty -> pole `dense` (W-5).
5. Pola `text` i `text_lemma` -> indeksy słowne BM25 (W-6).
6. Wpis (tekst + dane opisowe + wektory) -> kolekcja `bible_snp` (W-7).
7. Przebieg -> dziennik + podsumowanie na ekranie (W-8).

---

**W-1. Polecenie konsolowe**

```text
python -m app.load --source-file=data/Polish2018Bible.xml [--force]
```

Kod wyjścia: 0 = sukces, inny niż 0 = błąd.

---

**W-2. Analiza struktury XML** (ang. parsing)

Hierarchia pliku: `bible > testament > book > chapter > verse`.

Daje listę wersetów w pamięci programu. Element listy ma:

- testament („Old" albo „New"),
- numer księgi,
- numer rozdziału,
- numer wersetu,
- tekst.

Lista zasila kroki W-3 do W-6.

---

**W-3. Zbudowanie danych opisowych wpisu z elementu listy**

- tekst wersetu -> pole `text`
- testament z elementu listy, przetłumaczony: „Old" -> „Stary
  Testament", „New" -> „Nowy Testament" -> pole `testament`
- numer księgi -> pole `book_number`, przyporządkowany do:
  - nazwy po polsku -> pole `book_name`,
  - skrótu -> pole `book_abbr`
- numer rozdziału -> pole `chapter`
- numer wersetu -> pole `verse`
- odniesienie -> pole `reference` (np. Rdz 1,1)
- suma kontrolna pliku -> pole `doc_hash`
- suma kontrolna wersetu -> pole `verse_hash`

Cel: czytelne odniesienia, filtrowanie wyników wyszukiwania,
ślad pochodzenia (Z-3).

---

**W-4. Sprowadzanie tekstu wersetu (pole `text`) do form podstawowych**
(ang. lemmatization; spaCy, model `pl_core_news_lg`)

Wynik zapisujemy w polu `text_lemma` (same lematy,
np. „ziemia być bezładny i pusty").

Cel: wyszukiwanie znajduje wszystkie odmiany słowa
(„pustyni" i „pustynię" przy zapytaniu „pustynia").

---

**W-5. Wektor gęsty z tekstu wersetu** (pole `text`; model BGE-M3)

Wynik zapisujemy w polu `dense`:

- 1024 wymiary,
- miara cosinusowa,
- indeks HNSW.

Cel: wyszukiwanie po sensie zdania, nie po słowach.

---

**W-6. Indeksy słowne BM25 na polach `text` i `text_lemma`**

Wynik zapisujemy jako wektory rzadkie:

- `bm25_raw` - z pola `text` (forma oryginalna),
- `bm25_lemma` - z pola `text_lemma` (forma podstawowa).

Wagi: IDF.

Cel: wyszukiwanie po słowach kluczowych.

---

**W-7. Zachowanie przy powtórnym uruchomieniu**

| Stan | Działanie |
|---|---|
| suma kontrolna pliku jest w kolekcji, bez `--force` | pominięcie całości; w dzienniku „pominięto" |
| suma kontrolna pliku jest w kolekcji, z `--force` | przebudowa kolekcji |
| suma kontrolna inna niż w kolekcji (plik zmieniony) | przebudowa kolekcji; wpisy starego pliku są nieaktualne |

---

**W-8. Dziennik i podsumowanie**

Zapis przebiegu w dzienniku (JSON Lines) i podsumowanie na ekranie:

- liczba wersetów,
- czas pracy,
- rozmiar kolekcji.

Cel: kontrola przebiegu i szukanie przyczyn błędów.

### 4.2. Błędy

**W-9. Plik nie istnieje, jest pusty albo nie jest XML**

Błąd, kod inny niż 0, baza bez zmian.

**W-10. Błąd modelu (repozytorium Hugging Face niedostępne)**

Błąd z komunikatem, baza bez zmian; albo pełny sukces, albo nic.

## 5. SCENARIUSZ UC-1: ŁADOWANIE

Aktor: operator. Warunek wstępny: plik XML w katalogu `data/`.

1. Operator uruchamia polecenie z W-1.
2. System analizuje strukturę pliku, sprowadza wyrazy do form
   podstawowych, tworzy wektory i indeksy słowne, zapisuje wszystko
   do Qdrant.
3. System wypisuje podsumowanie.

Scenariusze alternatywne:

1. Plik nie istnieje -> błąd (W-9).
2. Powtórka bez `--force` -> „pominięto" (W-7).
3. `--force` -> pełna przebudowa indeksu (W-7).

Kryteria akceptacji:

1. Po załadowaniu kolekcja ma tyle wpisów, ile wersetów ma plik XML
   (dokładną liczbę podamy po wczytaniu; około 31 100); każdy wpis ma
   wektory: `dense`, `bm25_raw` i `bm25_lemma`, oraz pełne dane
   opisowe.
2. Powtórka bez `--force`: 0 zmian, w dzienniku „pominięto".
3. `--force`: kolekcja zbudowana od nowa.
4. Każdy wpis ma `verse_hash` i odniesienie (np. Rdz 1,1); patrz Z-3.
5. Dziennik w formacie JSON Lines ze znacznikami czasu UTC;
   patrz Z-5.

## 6. DODATEK TECHNICZNY

- **D-1. Schemat kolekcji `bible_snp`:**
  - wektory: `dense` (gęsty, 1024 wymiary, miara cosinusowa, HNSW),
    `bm25_raw` i `bm25_lemma` (wektory rzadkie, wagi IDF - ang.
    inverse document frequency, odwrotna częstość w dokumentach);
  - dane opisowe: `testament`, `book_number`, `book_name`,
    `book_abbr`, `chapter`, `verse`, `reference` (odniesienie,
    np. Rdz 1,1), `text`, `text_lemma`, `doc_hash`, `verse_hash`.
- **D-2.** Polecenie konsolowe: moduł `app.load`; kod wyjścia 0 albo 1.
- **D-3.** Dziennik (ang. log): plik `logs/load-<znacznik czasu>.jsonl`;
  pola: znacznik czasu (ang. timestamp, UTC), typ zdarzenia, `doc_hash`,
  `verse_hash` lub `reference`, szczegóły.
- **D-4. Tabela przyporządkowania ksiąg:** tabela ma 66 wierszy;
  każdy wiersz: numer księgi -> nazwa po polsku -> skrót
  (np. 1 -> Księga Rodzaju -> Rdz; 66 -> Apokalipsa św. Jana -> Ap).
  Tabela jest wpisana na stałe w kodzie, bo kolejność ksiąg w Biblii
  jest stała. Korzysta z niej W-3 (pola `book_name` i `book_abbr`).
  Miejsce w kodzie: `app/load/books.py`.
- **D-5.** Formy podstawowe: spaCy 3.8 i model `pl_core_news_lg`
  (licencja MIT).
- **D-6.** Wektory gęste: model `BAAI/bge-m3` (licencja MIT),
  biblioteka `sentence-transformers` (licencja Apache 2.0); pamięć
  podręczna modeli (ang. cache) w wolumenie Dockera (ang. volume).
- **D-7.** Stos technologiczny: Python 3.12, `qdrant-client`,
  Docker Compose; testy pytest; wywołania modeli w testach symulowane
  (ang. mocked).

## 7. PRZYPADEK WZORCOWY (ang. golden case)

Wejście:

```text
python -m app.load --source-file=data/Polish2018Bible.xml
```

Oczekiwane: wszystkie wersety załadowane (pierwszy Rdz 1,1, ostatni
Ap 22,21); w dzienniku wpis „ładowanie zakończone".

Powtórka tego samego polecenia: „pominięto", 0 zmian.

## 8. ZGŁOSZENIA ZMIAN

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
  partii i liczby wątków (Z-4) — pilnuje tego test.