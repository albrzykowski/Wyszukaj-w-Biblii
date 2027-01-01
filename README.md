# Wyszukaj-w-Biblii

Program do przeszukiwania Biblii. Obsługuje kilka polskich przekładów —
na start „Święte Pismo Starego i Nowego Przymierza" (wydanie 2018,
w skrócie SNP 2018) oraz Biblię Gdańską z 1875 roku; kolejne można dograć.

## Co potrafi ten program?

- **Wyszukiwanie** — po wpisaniu słów lub miejsca (na przykład „Rdz 1,3")
  program pokazuje pasujące wersety i otwiera rozdział z zaznaczonym
  wersem. Znajduje odmienione formy wyrazów, rozróżnia wielkość liter
  i polskie znaki, rozumie łączenia typu „i", „lub", „bez".
- **Porównanie przekładów** — dwa przekłady obok siebie, werset w werset.
- **Łatwe dzielenie się wynikiem** — stan wyszukiwania jest zapisany
  w adresie strony; przycisk „Kopiuj link" kopiuje ten adres do schowka.

Jak to działa w skrócie: program wczytuje tekst Biblii z pliku do bazy
Qdrant (baza do szybkiego przeszukiwania tekstów, uruchamiana przez
Dockera), a wyniki pokazuje strona internetowa w przeglądarce.

## Wymagania

- Python 3.12
- Docker z Docker Compose
- Plik z tekstem Biblii w formacie XML: `data/Polish2018Bible.xml`
  (źródło: repozytorium Beblia; pliku nie ma w repozytorium projektu)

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

4. Zainstaluj model języka polskiego dla biblioteki spaCy (program
   używa go do ustalania form podstawowych wyrazów):

   ```bash
   python -m spacy download pl_core_news_lg
   ```

5. Wczytaj tekst Biblii do bazy:

   ```bash
   python -m app.load --source-file=data/Polish2018Bible.xml --bible=snp
   ```

   Parametr `--bible` wybiera przekład z listy w pliku
   `app/load/bibles.py`; każdy przekład ma własną kolekcję w bazie.
   Program pamięta, jaki plik wczytał: ponowne uruchomienie z tym samym
   plikiem pomija pracę, a z dopiskiem `--force` przebudowuje kolekcję
   od zera.

   Pierwsze uruchomienie pobiera model do wyszukiwania, więc chwilę
   trwa. O powodzeniu świadczy podsumowanie na ekranie, na przykład:

   ```text
   verses: 31150
   elapsed_s: 123.456
   collection_size: 31150
   ```

6. (Opcjonalnie) Wczytaj pozostałe przekłady. Małe próbki (księgi Rdz
   i Wj, rozdziały 1-2) są w katalogu `data/`; pełne teksty trzeba
   najpierw przetworzyć konwerterem (patrz niżej):

   ```bash
   python -m app.load --source-file=data/BG1875-book1-2-ch1-2.xml --bible=bg1875
   python -m app.load --source-file=data/Wujek1599-book1-2-ch1-2.xml --bible=wujek1599
   ```

   Dalsze identyfikatory: `poznanska`, `tysiaclecia`, `warszawska`,
   `warszawsko-praska`, `nbg`, `pubg`.

## Użycie: wyszukiwanie

Uruchom serwer:

```bash
python -m app.search
```

Strona działa pod adresem `http://127.0.0.1:8000/` (adres zmienisz
ustawieniami `HOST` i `PORT` przed uruchomieniem). Wpisz słowa albo
miejsce (na przykład „Rdz 1,3") i naciśnij „Szukaj".

Przykłady zapytań:

- `światło` — znajdzie dokładnie ten wyraz (wielkość liter i polskie
  znaki mają znaczenie),
- `światło AND woda` — wersety, w których są oba słowa,
- `światło OR woda` — wersety z dowolnym z tych słów,
- `światło AND NOT woda` — wersety ze słowem „światło" i bez słowa
  „woda",
- `Rdz 1,3` — otwiera rozdział 1 Księgi Rodzaju i zaznacza werset 3.

Zasady wyszukiwania:

- **Dwa tryby dopasowania** (przyciski nad wynikami):
  - „dokładnie" — szuka dokładnie tego, co wpisano, znak po znaku,
  - „formy" — znajduje też odmienione formy wyrazów (program sprowadza
    słowa do formy podstawowej, zwanej lematem).
- **Opcje (tylko w trybie „dokładnie")**: „bez rozróżniania wielkości
  liter" oraz „bez ogonków" — czyli bez polskich znaków diakrytycznych
  (ą, ę, ł i podobnych). W trybie „formy" obie opcje są widoczne, ale
  zablokowane: ten tryb zawsze ignoruje wielkość liter, a znaków
  diakrytycznych nie upraszcza.
- **Słowa łączące** (pisane WIELKIMI literami): `AND` (i), `OR` (lub),
  `NOT` (bez). Przykład: `światło AND NOT woda`. Cudzysłów sprawia, że
  słowo nie jest traktowane jako łączące: `"AND"` szuka zwykłego słowa
  „AND".
- Wyniki są pogrupowane według rozdziałów, a trafione fragmenty są
  podkreślone (jednolite podkreślenie w każdym trybie).
- Każdy werset na liście ma etykietę z procentem trafności; najlepszy
  wynik danego zapytania ma 100%.
- Gdy wyników jest bardzo dużo (ponad 10 000), liczniki pokazują znak
  `+` — to oznaczenie wartości przybliżonej.
- Zapytanie bez żadnej litery ani cyfry (na przykład same znaki
  interpunkcyjne) od razu daje komunikat „nic nie znaleziono".
- Stan wyszukiwania i zaznaczony werset są zapisywane w adresie strony:
  „Szukaj" i zmiana strony dodają wpis do historii przeglądarki
  (przyciski Wstecz i Dalej działają), a kliknięcie wyniku dopisuje go
  do adresu. Przycisk „Kopiuj link" kopiuje adres do schowka; gdy
  przeglądarka nie pozwala na kopiowanie (połączenie po protokole HTTP
  z innego komputera), pojawia się pole z adresem do ręcznego
  skopiowania.

Parametry programu (m.in. liczba wyników na jedną stronę) można zmienić
w pliku `config/search.toml`. Wyszukiwanie uwzględniające sens słów
(a nie tylko ich formę) jest obecnie tymczasowo wyłączone.

Strony informacyjne (po angielsku, CR-37):

- `/help` — instrukcja wyszukiwania dla użytkownika nietechnicznego
  (odnośnik „Help" na stronie wyszukiwania),
- `/bibles` — lista dostępnych przekładów z metadanymi modułów
  (odnośnik „Bibles" na stronie wyszukiwania i porównania; angielska
  wersja treści `BIBLES.md`).

## Użycie: porównanie przekładów

Otwórz odnośnik „Porównaj" (obok „Szukaj") albo adres
`http://127.0.0.1:8000/compare`. Wybierz dwa przekłady, księgę
i rozdział, następnie naciśnij „Pokaż". Tabela pokazuje wersety wers
w wers: `Wers | przekład 1 | przekład 2`. Werset obecny tylko w jednym
przekładzie ma po drugiej stronie dopisek „— brak —".

## Interfejs dla programistów (API)

Serwer udostępnia dane również w formacie JSON:

- `GET /api/search?q=...&bible=...&match=...` — wyszukiwanie. Parametry
  `bible` i `match` są obowiązkowe: brak lub nieznana wartość daje błąd
  HTTP 400. Parametr `match` przyjmuje wartości `exact` (dokładnie)
  lub `forms` (formy podstawowe). Opcje `ignore_case=true` oraz
  `ignore_diacritics=true` działają tylko z wartością `exact`. Dalsze
  parametry: `testament`, `book`, `page`; słowa łączące wpisuje się
  w treści parametru `q`.

  Przykład:

  ```bash
  curl "http://localhost:8000/api/search?q=%C5%9Bwiat%C5%82o&bible=snp&match=forms"
  ```

- `GET /api/chapter?bible=...&book=...&chapter=...` — tekst rozdziału,
- `GET /api/books` — lista ksiąg (z liczbą rozdziałów każdej księgi),
- `GET /api/bibles` — lista dostępnych przekładów,
- `GET /api/compare?bible1=...&bible2=...&book=...&chapter=...` —
  porównanie dwóch przekładów werset po wersecie; pola `in1` i `in2`
  mówią, czy werset występuje w danym przekładzie.

Odpowiedzi są w formacie JSON. Stany aplikacji (brak wyników, błędne
odniesienie, niedostępna baza) wracają z kodem HTTP 200 i wynikiem
w polu `status`; błędne parametry żądania dają błąd HTTP 400.

Szczegóły decyzji projektowych i historia zmian opisane są w katalogu
`docs/` (m.in. `docs/CHANGE-REQUESTS-DONE.md` — wykonane zgłoszenia
zmian).

## Konwersja modułów MyBible / MySword

Moduły w formacie SQLite (pliki `.mybible`, także pliki MySword z tym
samym rozszerzeniem, na przykład `data/BG1875.bbl.mybible`) można
zamienić na plik XML w formacie Beblia — ten sam format, który przyjmuje
wczytywanie danych:

```bash
python -m app.convert --input=data/BG1875.bbl.mybible --output=/tmp/bg1875.xml
python -m app.load --source-file=/tmp/bg1875.xml --bible=bg1875
```

Konwerter rozpoznaje format po tabelach bazy danych, usuwa formatowanie
oraz przypisy i nagłówki MySword, odrzuca księgi spoza kanonu 66 ksiąg
i wypisuje raport (w tym ostrzeżenia i liczbę usuniętych fragmentów).
Wynik jest zawsze taki sam dla tego samego pliku; plik źródłowy jest
otwierany tylko do odczytu.

## Sprawdzanie, co jest w bazie (diagnostyka)

Baza Qdrant działa pod adresem `http://localhost:6333`. Liczbę wpisów
i przykładowe wersety można sprawdzić poleceniem `curl`:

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

   W odpowiedzi szukaj pól `text`, `reference` (na przykład `Rdz 1,1`)
   i `testament`. Uwaga: surowa odpowiedź serwera zapisuje polskie znaki
   jako kody (na przykład `\u0142` to `ł`) — to normalne kodowanie JSON,
   nie błąd danych. Powyższe polecenie wyświetla je od razu w czytelnej
   postaci.

3. Zawartość bazy można też podejrzeć w panelu Qdrant w przeglądarce:
   `http://localhost:6333/dashboard`.

## Kopie zapasowe (zrzuty stanu bazy)

Zawartość bazy Qdrant można zabezpieczyć snapshotem, czyli pełnym zrzutem
stanu (dane, informacje dodatkowe i indeksy). Zrzuty wszystkich 9 kolekcji
są zapisane w katalogu `data/backups/` (katalog ten jest celowo
pomijany przez gita; stan z 2027-01-01, po pełnym wczytaniu kolekcji
`bible_snp` — 31 150 wersetów).

Wykonanie zrzutu kolekcji:

```bash
curl -X POST "http://localhost:6333/collections/bible_snp/snapshots?wait=true"
curl -o data/backups/<nazwa>.snapshot \
  "http://localhost:6333/collections/bible_snp/snapshots/<nazwa>.snapshot"
```

Odtworzenie kolekcji z zrzutu (zastępuje kolekcję w całości — bez
ponownego, wielominutowego wczytywania):

```bash
curl -X PUT "http://localhost:6333/collections/bible_snp/snapshots/upload?priority=snapshot" \
  -F "snapshot=@data/backups/bible_snp-7088644391366090-2027-01-01-07-16-28-1.snapshot"
```

Kopie zrzutów leżą też wewnątrz kontenera Qdranta (katalog
`storage/snapshots/`). Kopie w `data/backups/` przetrwają usunięcie
kontenera, ale nie przetrwają utraty całego katalogu projektu — warto
skopiować je w inne miejsce.

## Praca w Dockerze

Zamiast uruchamiać serwer na komputerze można wszystko trzymać
w Dockerze.

1. Zbuduj obraz aplikacji:

   ```bash
   docker compose build
   ```

2. Wczytaj dane do bazy (jednorazowa usługa `load`; pierwszy start
   pobiera modele do pamięci podręcznej, więc chwilę trwa):

   ```bash
   docker compose run --rm load
   ```

   Dla szybkiej próby na małej bazie (103 wersety) wskaż przykładowy
   plik:

   ```bash
   docker compose run --rm load app.load --source-file=data/Polish2018Bible-book1-2-ch1-2.xml --bible=snp
   ```

3. Uruchom serwer wyszukiwania:

   ```bash
   docker compose up -d search
   ```

   Strona jest wtedy dostępna pod adresem `http://localhost:8080/`
   (port 8080 na komputerze jest przekierowany na port 8000 w kontenerze,
   ponieważ port 8000 bywa zajęty przez inne programy). Modele pobierają
   się przy pierwszym wyszukiwaniu i zapisują w pamięci podręcznej, więc
   kolejne uruchomienia są szybkie.

## Testy

Testy sprawdzające wygląd i działanie stron (testy interfejsu) wymagają
jednorazowego `npm install` (zależność `jsdom`, licencja MIT) oraz
programu node; bez nich te testy są pomijane (specjalny test w pytest
czeka na node i katalog `node_modules`).

```bash
pip install -e ".[dev]"
pytest
```

Zestaw testów interfejsu sprawdza program od zewnątrz — tak jak
użytkownik — i jest podzielony według funkcjonalności: `search/`
(wyszukiwanie) oraz `compare/` (porównanie), a w każdej z nich na
scenariusze udane (`happy-path`) i sytuacje szczególne
(`alternative-path`). Można go uruchomić osobno:

```bash
node --test tests/e2e/search/*.test.js tests/e2e/compare/*.test.js
```

Testy akceptacyjne wymagają działającej bazy Qdrant (patrz
`docker compose up -d`). Uruchamiają się na własnej kolekcji testowej
(`bible_snp_test`) i nie zmieniają kolekcji `bible_snp` z danymi
do wyszukiwania.

## Rozwiązywanie problemów

- Komunikat `External data path escapes model directory` przy pierwszym
  wczytywaniu danych: usuń katalog pamięci podręcznej modeli i uruchom
  ponownie (`rm -rf /tmp/fastembed_cache` albo ścieżka `fastembed_cache`
  z treści komunikatu). Program sam porządkuje pliki pamięci podręcznej;
  błąd może zostać tylko po niepełnym pobraniu ze starszej wersji
  programu.
