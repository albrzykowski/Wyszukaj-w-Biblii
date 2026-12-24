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
   python -m app.load --source-file=data/Polish2018Bible.xml
   ```

   Pierwsze uruchomienie pobiera model BGE-M3, więc chwilę trwa.
   O powodzeniu świadczy podsumowanie na ekranie, na przykład:

   ```text
   verses: 31102
   elapsed_s: 123.456
   collection_size: 31102
   ```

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

Wyszukiwanie po treści (leksykalne i semantyczne) jest w przygotowaniu —
patrz `docs/SPEC-SEARCH.md`. Ta wersja projektu zawiera wyłącznie ładowanie
danych do bazy.

## Testy

```bash
pip install -e ".[dev]"
pytest
```

Testy akceptacyjne wymagają działającej bazy Qdrant (patrz `docker compose up -d`).

## Rozwiązywanie problemów

- Błąd `External data path escapes model directory` przy pierwszym ładowaniu:
  usuń katalog pamięci podręcznej modeli i uruchom ponownie
  (`rm -rf /tmp/fastembed_cache` albo ścieżka `fastembed_cache` z komunikatu błędu).
  Projekt sam obsługuje układ plików pamięci podręcznej; błąd może zostać
  tylko po starej, niepełnej pobierance z wcześniejszej wersji.
