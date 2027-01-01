# Wyszukaj-w-Biblii

Projekt pozwala na przeszukiwanie Pisma Świętego (przekład SNP 2018).

## Wymagania

- Python 3.12
- Docker z Docker Compose
- Plik `data/Polish2018Bible.xml` (źródło: repozytorium Beblia; nie jest w repozytorium)

## Szybki start

1. Sklonuj repozytorium i wejdź do jego katalogu.

2. Utwórz środowisko wirtualne i zainstaluj projekt:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```

3. Uruchom bazę Qdrant:

   ```bash
   docker compose up -d
   ```

4. Zainstaluj model języka polskiego dla biblioteki spaCy:

   ```bash
   python -m spacy download pl_core_news_lg
   ```

5. Wczytaj dane do bazy:

   ```bash
   python -m app.load --source-file=data/Polish2018Bible.xml --bible=snp
   ```

   `--bible` (CR-26) wybiera przekład z rejestru `app/load/bibles.py`
   (`snp` → kolekcja `bible_snp`, `bg1875` → `bible_bg1875`); parametr
   jest obowiązkowy, każdy przekład ma własną kolekcję i własny cykl
   skip/rebuild po `doc_hash`.

   Pierwsze uruchomienie pobiera model `Qdrant/bm25` (fastembed), więc
   chwilę trwa.
   O powodzeniu świadczy podsumowanie na ekranie, na przykład:

   ```text
   verses: 31102
   elapsed_s: 123.456
   collection_size: 31102
   ```

## Konwersja modułów MyBible / MySword (CR-18)

Moduły SQLite (`.mybible`, także pliki MySword z tym rozszerzeniem, jak
`data/BG1875.bbl.mybible`) można zamienić na XML w formacie Beblia,
który przyjmuje `python -m app.load`:

```bash
python -m app.convert --input=data/BG1875.bbl.mybible --output=/tmp/bg1875.xml
python -m app.load --source-file=/tmp/bg1875.xml --bible=bg1875
```

Konwerter wykrywa format po tabelach, usuwa formatowanie oraz przypisy
i nagłówki MySword (`<RF>`, `<TS>`), odrzuca księgi spoza kanonu 66 ksiąg
i wypisuje raport (w tym ostrzeżenia i liczbę usuniętych bloków).
Wynik jest deterministyczny; źródło jest otwierane tylko do odczytu.

## Sprawdzanie wpisów w bazie

Baza Qdrant działa pod adresem `http://localhost:6333`. Liczbę wpisów
i przykładowe wersety sprawdzisz poleceniem `curl`.

1. Liczba wpisów (pole `points_count`):

   ```bash
   curl -s http://localhost:6333/collections/bible_snp | grep points_count
   ```

2. Przykładowy wpis (pierwszy werset z kolekcji):

   ```bash
   curl -s -X POST http://localhost:6333/collections/bible_snp/points/scroll \
     -H 'Content-Type: application/json' \
     -d '{"limit": 1, "with_payload": true}' \
     | python -c "import json,sys; print(json.dumps(json.load(sys.stdin), ensure_ascii=False, indent=2))"
   ```

   W odpowiedzi szukaj pól `text`, `reference` (np. `Rdz 1,1`) i `testament`.
   Uwaga: surowy JSON z Qdrant ma polskie znaki zapisane jako kody
   (na przykład `\u0142` = `ł`) — to normalne kodowanie JSON, nie błąd danych.
   Powyższe polecenie wyświetla je od razu w czytelnej postaci.

3. Wpisy można też podejrzeć w konsoli Qdrant w przeglądarce:
   `http://localhost:6333/dashboard`.

## Wyszukiwanie

Po zbudowaniu indeksu uruchom serwer wyszukiwania:

```bash
python -m app.search
```

Serwer domyślnie słucha na `http://127.0.0.1:8000` (zmienne `HOST`
i `PORT` zmieniają adres) i obsługuje:

- `http://127.0.0.1:8000/` — interfejs wyszukiwarki (dwie kolumny:
  wyniki i rozdział; bez bibliotek JS),
- `GET /api/search?q=...&bible=...&match=...&ignore_case=...&ignore_diacritics=...&testament=...&book=...&page=...` —
  wyszukiwanie; `bible` (CR-26) wybiera przekład — parametr obowiązkowy,
  brak lub nieznana wartość daje HTTP 400; oraz **dwa twarde tryby**
  `match` (CR-23; parametr
  obowiązkowy — brak lub nieznana wartość daje HTTP 400):
  - `exact` — dosłowny fragment, znak po znaku (wielkość liter i ogonki
    znaczące; interpunkcja w zapytaniu dosłowna),
  - `forms` — odmiany: sekwencja lematów w tej samej kolejności
    („światło" trafia też „światła", „światłem"); wielkość liter bez
    znaczenia; interpunkcja między słowami nie łamie frazy,
  - opcje (tylko z `exact`):
    `ignore_case=true` — bez rozróżniania wielkości liter,
    `ignore_diacritics=true` — bez ogonków, symetrycznie w obie strony
    („swiatlo" trafia „światło"); wielkość liter nadal znacząca; wartości
    inne niż true/false → HTTP 400,
- operatory boolowskie w zapytaniu (CR-30): `AND`, `OR`, `NOT` — wyłącznie
  WIELKIMI literami (`a AND NOT b`, `grzech OR pokuta`); priorytet
  `AND` > `OR`, bez nawiasów; `OR` włącznie (nie XOR); `NOT` tylko po
  operatorze (`NOT a`, `a NOT b` → HTTP 400); cudzysłowy wyłączają
  rozpoznawanie operatorów (`"AND"` szuka słowa AND, `"On"` ≡ `On`),
  niedomknięty cudzysłów → HTTP 400; zapytania bez operatorów działają
  jak dotąd (frazą sąsiednią),
- `GET /api/chapter?bible=...&book=...&chapter=...` — tekst rozdziału
  (parametr `bible` obowiązkowy, CR-26),
- `GET /api/books` — lista ksiąg (dla filtru w interfejsie; z liczbą
  rozdziałów — CR-32),
- `GET /api/bibles` — lista przekładów (dla selektora Biblii, CR-26),
- `GET /api/compare?bible1=...&bible2=...&book=...&chapter=...` —
  porównanie przekładów wers w wers (CR-32; scalenie po numerze wersu,
  `in1`/`in2` znaczą obecność w danym przekładzie; nieznany przekład lub
  błędny rozdział → HTTP 400).

Odpowiedzi są w JSON; wszystkie stany aplikacji (brak wyników,
błędne odniesienie, niedostępna baza) wracają z kodem HTTP 200
i rozstrzygnięciem w polu `status`; błędne parametry żądania dają
HTTP 400.

Podkreślenia dopasowanych słów mają dwa style: pełne (tryb dosłowny)
i kreskowane (odmieniona forma, dopasowanie po lemacie — CR-12).
Każdy werset listy wyników ma etykietę względnej trafności w procentach
(najlepszy wynik danego zapytania = 100 %, CR-28).

Stan wyszukiwania i wybrany werset są zapisywane w adresie URL (CR-31):
wyszukanie i zmiana strony dodają wpis historii (Wstecz/Dalej działają),
klik w wynik aktualizuje `sel=` w bieżącym adresie, a otwarcie linka
z parametrami odtwarza wyniki i podświetlony werset. Przycisk
„Kopiuj link" kopiuje adres do schowka; gdy Clipboard API jest
niedostępne (HTTP poza localhost), pojawia się pole do ręcznego
skopiowania.

## Porównanie przekładów (CR-32)

Strona `http://127.0.0.1:8000/compare.html` (link „Porównaj" obok
„Szukaj") ustawia obok siebie dwa przekłady: wybierz dwie Biblie
z `GET /api/bibles`, księgę i rozdział, następnie „Pokaż". Tabela
`Wers | przekład 1 | przekład 2` pokazuje wersety wers w wers; werset
obecny tylko w jednym przekładzie dostaje znacznik „— brak —". Dane
pochodzą wyłącznie z Qdrant (osobna kolekcja na przekład, CR-26);
na start załadowane są podzbiory Rdz 1-2 + Wj 1-2 wszystkich modułów
z `data/` (pełne moduły: `python -m app.load --source-file=... --bible=<id>`).
Gdy wyniki zawierają kreskowane podkreślenia, nad listą pojawia się
legenda, a najechanie kursorem na podkreślony fragment wyjaśnia powód
trafienia. Liczniki opisują zweryfikowany zbiór trafień (komplet),
a przy głębokości rankingu 10 000 oznaczane są znakiem `+` (CR-17).

Zapytanie bez żadnego znaku słownego (`\w`, np. same znaki
interpunkcyjne) zwraca od razu `no_matches` (CR-13).

Parametry strojenia (liczba wyników na stronę, próg zapasu ASCII)
można zmienić w pliku `config/search.toml`. Wyszukiwanie semantyczne
(wektory gęste BGE-M3, tryby `sens`/`oba`, reranker) zostało czasowo
wycofane — CR-19; powrót przez odtworzenie z historii gita i nowy CR.

## Kopie zapasowe (snapshoty Qdrant)

Kolekcje Qdrant można zabezpieczyć snapshotem (pełna kopia: wektory,
payload i indeksy). Snapshoty wszystkich 9 kolekcji są zapisane w
`data/backups/` (katalog gitignored; stan z 2027-01-01, po pełnym
załadowaniu `bible_snp` — 31 150 wersetów). Snapshoty NIE są
wersjonowane w git (celowo).

Zrzut kolekcji:

```bash
curl -X POST "http://localhost:6333/collections/bible_snp/snapshots?wait=true"
curl -o data/backups/<nazwa>.snapshot \
  "http://localhost:6333/collections/bible_snp/snapshots/<nazwa>.snapshot"
```

Odtworzenie kolekcji ze snapshotu (zastępuje kolekcję w całości — bez
22-minutowego przebudowywania):

```bash
curl -X PUT "http://localhost:6333/collections/bible_snp/snapshots/upload?priority=snapshot" \
  -F "snapshot=@data/backups/bible_snp-7088644391366090-2027-01-01-07-16-28-1.snapshot"
```

Snapshoty leżą też wewnątrz kontenera Qdranta (`storage/snapshots/`) —
kopie w `data/backups/` przeżywają usunięcie kontenera; nie przeżyją
utraty całego katalogu projektu.

## Wyszukiwanie w Dockerze

Zamiast uruchamiać serwer na hoście można wszystko trzymać w Dockerze.

1. Zbuduj obraz aplikacji:

   ```bash
   docker compose build
   ```

2. Wczytaj dane do bazy (jednorazowa usługa `load`; pierwszy start
   pobiera modele fastembed do wolumenów, więc chwilę trwa):

   ```bash
   docker compose run --rm load
   ```

   Dla szybkiej próby na małej bazie (103 wersety) wskaż plik próbki:

   ```bash
   docker compose run --rm load app.load --source-file=data/Polish2018Bible-book1-2-ch1-2.xml --bible=snp
   ```

3. Uruchom serwer wyszukiwania:

   ```bash
   docker compose up -d search
   ```

   Interfejs jest wtedy pod adresem `http://localhost:8080/`
   (hostowy port 8080 → kontenerowy 8000; port 8000 bywa zajęty na
   hoście). Modele pobierają się przy pierwszym wyszukiwaniu (zapisują
   się w wolumenach, więc kolejne uruchomienia są szybkie).

## Testy

Testy GUI (jsdom) wymagają jednorazowego `npm install` (zależność
`jsdom`, licencja MIT) oraz node — w nix-shell jest dodany; bez nich
testy GUI się pomijają (wrapper pytest czeka na node + `node_modules`).

```bash
pip install -e ".[dev]"
pytest
```

Nowy zestaw testów UI (CR-33) — czarna skrzynka w `tests/e2e/`
(funkcjonalności: `search/` i `compare/`, podzielone na
`happy-path` / `alternative-path`) — uruchamia się osobno:

```bash
node --test tests/e2e/search/*.test.js tests/e2e/compare/*.test.js
```

Wchodzi też do standardowej bramki pytest (wrapper `test_e2e_suite.py`)
i biegnie **równolegle ze starym zestawem** `tests/ui/` do czasu
potwierdzenia równoważności (macierz: `tests/e2e/migration-matrix.md`);
usuwanie starych testów = osobny krok po wspólnym przeglądzie.
Docelowo zestaw ma działać na Playwright (prawdziwa przeglądarka);
na tej maszynie czeka to na włączenie `nix-ld` (NixOS blokuje binarki
Playwrighta), więc obecnie działa wariant zapasowy: `node:test` + `jsdom`.

Testy akceptacyjne wymagają działającej bazy Qdrant (patrz `docker compose up -d`).
Uruchamiają się na własnej kolekcji testowej (`bible_snp_test`) i nie zmieniają
kolekcji `bible_snp` z danymi do wyszukiwania.

## Rozwiązywanie problemów

- Błąd `External data path escapes model directory` przy pierwszym ładowaniu:
  usuń katalog pamięci podręcznej modeli i uruchom ponownie
  (`rm -rf /tmp/fastembed_cache` albo ścieżka `fastembed_cache` z komunikatu błędu).
  Projekt sam obsługuje układ plików pamięci podręcznej; błąd może zostać
  tylko po starej, niepełnej pobierance z wcześniejszej wersji.
