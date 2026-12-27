# DUMP — opis projektu i stanu prac

Ten plik to zbiorczy opis projektu w języku polskim: co powstaje,
jak to działa, co jest gotowe i jakie decyzje podjęliśmy. Stan na
dzień 2026-12-27. Szczegóły techniczne: `AGENTS.md` (dla agentów),
`DECISIONS.md` (decyzje), `docs/` (specyfikacje), `README.md` (jak
uruchomić).

## 1. Co to za projekt

Wyszukiwarka Biblijna dla przekładu SNP 2018 (Święte Pismo Starego
i Nowego Przymierza, wydanie 2018). Projekt pozwala znaleźć werset
na dwa sposoby: po sensie zdania (wektory) i po słowach (indeksy
słowne BM25), a także otworzyć miejsce w Biblii po odniesieniu
(np. „J 3,16"). Dane trzymamy w bazie wektorowej Qdrant.

## 2. Z czego się składa (trzy części)

1. **Ładowanie danych** (`app/load/`, gotowe) — program z linii
   poleceń: `python -m app.load --source-file=plik.xml [--force]`.
   Czyta plik XML Biblii, dzieli na wersety, liczy formy podstawowe
   (spaCy, model `pl_core_news_lg`), liczy wektory (fastembed, model
   `BAAI/bge-m3`, 1024 wymiary) i zapisuje wszystko do kolekcji
   `bible_snp` w Qdrancie. Powtórne uruchomienie z tym samym plikiem
   nic nie robi („pominięto"); z `--force` przebudowuje kolekcję.
2. **Wyszukiwanie** (`app/search/`, gotowe) — serwer `python -m
   app.search` (Bottle + `wsgiref`) z punktami `search`, `chapter`
   i `books` (JSON). Łączy wyniki z kilku indeksów metodą RRF,
   porządkuje je ponownie modelem BGE (tylko w trybach „sens"
   i „oba"), grupuje w fragmenty rozdziałów i oznacza powód
   trafienia (plakietki: „oba", „sens", „słowa"). Rozpoznaje też
   odniesienia (np. „J 3,16") i otwiera rozdział.
3. **Interfejs użytkownika** (`app/search/static/`, gotowe) —
   czysty JavaScript bez bibliotek, według wzorca
   `docs/szablon-gui-wyszukiwarki-html.html`. Dwie kolumny: wyniki
   z lewej, rozdział z prawej; klik podświetla werset, lista nie
   znika.

## 3. Jak przechowujemy dane

Jedna kolekcja Qdrant: `bible_snp`. Jeden werset = jeden wpis.

- **Wektory:** `dense` (1024 wymiary, miara cosinusowa),
  `bm25_raw` (oryginalne słowa), `bm25_lemma` (formy podstawowe),
  `bm25_ascii` (słowa bez ogonków, od CR-1). Wszystkie indeksy
  słowne mają wagi IDF.
- **Dane opisowe:** `testament`, `book_number`, `book_name`,
  `book_abbr`, `chapter`, `verse`, `reference` (np. „Rdz 1,1"),
  `text`, `text_lemma`, `text_ascii` (od CR-1), `doc_hash`
  (suma kontrolna pliku), `verse_hash` (suma kontrolna wersetu).
- **Ważne rozróżnienie:** pola tekstowe mają oryginalną wielkość
  liter (użytkownik czyta normalny tekst), ale tokeny w indeksach
  słownych są zawsze z małych liter (tokenizer zamienia sam —
  sprawdzone; patrz ADR-11).

## 4. Co już zrobiliśmy

| Element | Stan |
|---|---|
| Specyfikacja ładowania (SPEC-LOAD) | gotowa i zaimplementowana |
| CR-1: pole `text_ascii`, indeks `bm25_ascii` | zaimplementowane |
| CR-2: partie, równoległość, postęp ładowania | zaimplementowane |
| CR-3: małe litery w indeksach | rozwiązane badaniem: tokenizer już to robi; test zabezpieczający wg planu |
| Specyfikacja wyszukiwania (SPEC-SEARCH v0.4) | gotowa i zaimplementowana |
| Interfejs użytkownika | zaimplementowany (czysty JS, wg wzorca) |

Kolejne wersje programu: 0.7.0 (stan obecny: ładowanie + wyszukiwanie
z interfejsem).

## 5. Najważniejsze zasady (nie do złamania)

- Ten sam plik i ta sama wersja kodu dają ten sam indeks
  (powtarzalność). Wyniki wyszukiwania też są powtarzalne.
- Każdy wpis ma pełne dane opisowe i sumy kontrolne (ślad
  pochodzenia).
- Ładowanie kończy się albo pełnym sukcesem, albo niczym nie
  zmienia w bazie.
- Wyszukiwanie tylko czyta bazę.
- Zapytanie i wektory zapytania liczymy tym samym modelem co
  korpus; inny model psuje wyszukiwanie po sensie.
- Słowa z ogonkami i bez ogonków: trafienia dokładne mają
  pierwszeństwo; indeks ASCII włącza się jako zapas, gdy trafień
  jest mniej niż 10.

## 6. Najważniejsze decyzje (pełna lista: `DECISIONS.md`)

- Wektory liczymy biblioteką `fastembed` (silnik ONNX), a nie
  biblioteką zapisaną w pierwszej wersji specyfikacji — projekt
  nie używa torch.
- Model `BAAI/bge-m3` sami rejestrujemy w fastembed, bo katalog
  tej biblioteki go nie zawiera; bez tego pojawia się błąd
  wczytywania pliku modelu.
- Identyfikator wpisu w bazie wynika z sumy kontrolnej wersetu,
  więc powtórne ładowanie nie tworzy duplikatów.
- Wszystkie decyzje zapisujemy w pliku `DECISIONS.md`; nowe dopisujemy
  na końcu, starych nie zmieniamy.

## 7. Testy

- Testy jednostkowe: baza i modele są udawane (mockowane); uruchamiamy
  je w środowisku nix.
- Testy akceptacyjne: prawdziwe polecenia aplikacji (ładowanie
  `python -m app.load`, wyszukiwanie przez prawdziwy serwer HTTP),
  prawdziwy Qdrant (z Docker Compose), atrapy modeli. Do wyszukiwania
  służy mała baza testowa: Rdz 1-2 i Wj 1-2 (plik
  `data/Polish2018Bible-book1-2-ch1-2.xml`, 103 wersety).
- Wszystkie testy i sprawdzanie kodu (ruff) muszą przechodzić przed
  zakończeniem pracy.

## 8. Ciekawostki o korpusie (SNP 2018, plik Beblia)

- Pełny korpus: 66 ksiąg, 1189 rozdziałów, 31 150 wersetów.
- Najkrótszy rozdział: Psalm 117 (2 wersety, 147 znaków).
- Najkrótsza książka: 2. List św. Jana (13 wersetów).
- Ciekawostka w danych: rozdział Malachiasza 4 istnieje w pliku,
  ale jest pusty (0 wersetów) — plik źródłowy taki jest; nasz
  program to toleruje.
- Pełne ładowanie na procesorze trwa wiele godzin (model BGE-M3
  liczy około sekundę na werset); dlatego mamy pliki próbek
  w katalogu `data/` (103 i 3122 wersety) do szybkich prób.
- Surowy JSON z Qdranta pokazuje polskie znaki jako kody
  (np. `\u0142` = `ł`) — to normalny zapis JSON, nie uszkodzenie
  danych.

## 9. Jak pracujemy (zasady dla ludzi i agentów)

- Pracę planujemy małymi krokami; każdy krok ma swoje kryteria
  zakończenia.
- Nowe wymagania wchodzą jako zgłoszenia zmian (CR) na końcu pliku
  specyfikacji; każdy CR planujemy i wdrażamy osobno.
- Kod po angielsku, dokumentacja po polsku; kod komentujemy tylko
  wtedy, gdy to potrzebne.
- Przed zakończeniem: sprawdzanie kodu (ruff) i testy, przegląd
  decyzji w formie teza — antyteza — synteza.
- Zatwierdzamy zmiany (commity) tylko za zgodą; opisy commitów
  według konwencji Conventional Commits, wersje według SemVer.

## 10. Co dalej (plan)

1. Wczytać pełny korpus (`data/Polish2018Bible.xml`) i sprawdzić
   wyszukiwanie na pełnych danych (także opcjonalne testy
   `real_e2e` z prawdziwymi modelami).
2. Przejść ręczną listę kontrolną interfejsu w przeglądarce
   (klikanie wyników, „szukaj w rozdziale", strony wyników).
3. Zmierzyć czasy odpowiedzi na pełnym korpusie względem celu
   500 ms i budżetu 2 s (D-S-7); w razie potrzeby strojenie
   (np. wyłączenie rerankera w konfiguracji).

---

# DODATEK: CR-3 — dlaczego nie trzeba go implementować
*(wyjaśnienie z badania z 2026-12-23; decyzja: opcja A + C — test zabezpieczający + wpis do DECISIONS.md, bez zmian w kodzie)*

## 1. Czego obawiał się CR-3

CR-3 opisuje taki scenariusz: wyszukiwanie (SPEC-SEARCH, W-S-3) zamienia
zapytanie użytkownika na małe litery. Jeśli przy BUDOWANIU indeksów
słownych tokeny powstawałyby z oryginalną wielkością liter, to słowa
pisane wielką literą — „Światłość" na początku zdania, „Bóg", „Jeruzalem"
— trafiałyby do indeksu jako „Światłość", „Bóg", „Jeruzalem". Zapytanie
„bóg" (małą literą) nie dopasowałoby wtedy żadnego wystąpienia „Bóg" —
a imion i nazw własnych w Biblii jest bardzo dużo. To byłby poważny błąd
wyszukiwania.

## 2. Co sprawdziliśmy (dowód)

Sprawdziliśmy dokładny kod biblioteki fastembed w wersji 0.10 (wersja
zainstalowana w projekcie) i przeprowadziliśmy test na prawdziwym modelu.

**Dowód z kodu.** Model `Qdrant/bm25` (ten używamy do wszystkich trzech
indeksów: `bm25_raw`, `bm25_lemma`, `bm25_ascii`) dzieli tekst na tokeny
funkcją `SimpleTokenizer.tokenize`. Jej całe działanie to jedno polecenie:

```python
re.findall(r"\w+", text.lower())
```

Czyli: najpierw `text.lower()` (zamiana na małe litery), potem wybranie
grup liter i cyfr. Każdy token wychodzi z małej litery — zawsze, dla
każdego tekstu. Dodatkowo druga funkcja tej biblioteki (`_token_to_id`,
czyli zamiana tokenu na numer w słowniku) również stosuje `token.lower()`
— podwójne zabezpieczenie.

**Dowód z działania (test na prawdziwym modelu).** Wczytaliśmy model
i sprawdziliśmy, jakie tokeny powstają z tekstu mieszanego:

```text
tekst:     "Światłość wobec Jeruzalem i Bóg Betlejem"
tokeny:    ['światłość', 'wobec', 'jeruzalem', 'i', 'bóg', 'betlejem']
```

Wszystkie tokeny mają małe litery. Zapytanie „jeruzalem" (małą literą)
zwraca niezerowy wektor — czyli trafienie na słowo „Jeruzalem" z tekstu
działa.

## 3. Wniosek: obawa CR-3 nie spełnia się

Problem opisany w CR-3 nie może wystąpić w obecnym stanie programu,
ponieważ tokenizator (część fastembed, nie nasz kod) sam zamienia tekst
na małe litery przed zapisaniem tokenów w indeksie. Dotyczy to wszystkich
trzech indeksów słownych, bo wszystkie korzystają z tego samego
tokenizatora. Nie zależy też od zmian z CR-2 (partie i równoległość
dotyczą liczby wywołań modelu, nie treści tokenów).

Uwaga o polskich znakach: małe litery w tokenach dotyczą też ogonków
(„Światłość" daje token „światłość", nie „światloŚĆ" ani podobne
kuriozum). Zamianę ogonków na litery podstawowe (ASCII) robi dopiero
nasza funkcja fold — i to ona jest wspólna dla ładowania i wyszukiwania
(D-S-5).

## 4. Co z tego wynika — dlaczego NIE piszemy własnej normalizacji

Rozważaliśmy dwa rozwiązania:

**Opcja A + C (wybrana): test zabezpieczający + zapis decyzji.**
Tokenizację zostawiamy w fastembed. Pisząemy test, który pilnuje:
(1) tokenizator zamienia wielkie litery na małe, (2) ten sam tekst
zapisany różną wielkością liter daje identyczny wektor rzadki.
Do tego wpis do `DECISIONS.md` (ADR-11) z tą decyzją.

**Opcja B (odrzucona): własne `text.lower()` w naszym kodzie.** Moglibyśmy
przekazać do modelu tekst już z małymi literami. Wynik byłby identyczny
(tokeny wyszłyby te same), więc to nie naprawia żadnego błędu —
powiela natomiast regułę, którą już realizuje tokenizator. To sprzeczne
z zasadą DRY (nie powtarzamy tej samej logiki w dwóch miejscach) i z
KISS. Dodatkowy argument: przy zmianie w CR-3 dla wektorów gęstych
nie robimy nic (model BGE-M3 sam porządkuje wielkość liter w swoim
tokenizatorze), więc mieszanie własnej normalizacji tylko dla części
rzadkiej utrudniłoby czytanie kodu.

**Koszty i ryzyka obu opcji.** Opcja A + C: zero zmian w kodzie
produkcji, zero przebudowy bazy (tokeny się nie zmieniają), jeden test
i jeden wpis do decyzji. Opcja B: zmiana w kodzie, która nic nie zmienia
w danych, a wprowadza drugie miejsce z tą samą regułą — do pilnowania
przy każdej zmianie. Wybieramy A + C.

## 5. Co zostaje do zrobienia (plan CR-3, opcja A + C)

1. Test zabezpieczający `tests/unit/test_bm25_normalization.py`
   (działa tam, gdzie zainstalowany fastembed; poza nim się pomija).
2. Wpis ADR-11 do `DECISIONS.md` (po polsku, w formacie pozostałych
   decyzji).
3. Zmiana statusu CR-3 w `docs/SPEC-LOAD.md` — to edycja użytkownika
   (plik `docs/` jest dla nas tylko do czytania).
