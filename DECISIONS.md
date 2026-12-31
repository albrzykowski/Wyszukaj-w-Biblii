# Decyzje

Ten plik zawiera decyzje podjęte podczas tworzenia projektu. Każda decyzja ma swój numer, na przykład ADR-1.

Zasady dotyczące tego pliku:
- Nowe decyzje dopisujemy zawsze na końcu pliku. Starych decyzji nie zmieniamy i nie usuwamy.
- Ten plik zawiera tylko decyzje, które mają zostać w projekcie na dłużej. Plan pracy (lista kroków) jest poza projektem.

Kolejność ważności źródeł:
1. Najważniejsze są specyfikacje w folderze `docs/`.
2. Drugie w kolejności są decyzje z tego pliku.
3. Ostatni w kolejności jest plan pracy. Opisuje on tylko postęp prac.

Każdy krok w planie pracy musi być zgodny z decyzjami z tego pliku. Aby zmienić decyzję, najpierw dopisujemy nową decyzję na końcu tego pliku.

## ADR-10 | 2026-12-23 | Uproszczenie ASCII w polach tekstowych

**Wybór.** Pole `text_ascii` powstaje przez uproszczenie pola `text` za pomocą funkcji `fold` z modułu `app/load/ascii_fold.py`. Funkcja usuwa znaki diakrytyczne (normalizacja NFD) i jawnie mapuje polskie litery `ł`/`Ł` na `l`/`L`. Trzeci indeks słowny `bm25_ascii` korzysta z tego pola.

**Dlaczego.** Normalizacja NFD wraz z mapowaniem `ł` obejmuje wszystkie polskie znaki i nie wymaga nowej biblioteki. To samo podejście stosujemy do całego korpusu, więc indeks jest spójny.

**Odrzucona alternatywa.** Ręczna lista zamian tylko dla 9 polskich liter. Odrzucamy ją, ponieważ wymaga pilnowania listy przy każdej zmianie, a normalizacja NFD daje ten sam wynik dla polskiego korpusu.

## ADR-1 | 2026-12-23 | Wektory gęste bez biblioteki torch

**Wybór.** Do wektorów gęstych używamy biblioteki `fastembed` (licencja Apache-2.0, silnik ONNX Runtime) zamiast biblioteki `sentence-transformers` zapisanej w wymaganiu SPEC-LOAD D-6.

**Dlaczego.** Model i wynik są takie same jak w D-6: `BAAI/bge-m3`, 1024 wymiary, miara cosinusowa. Użytkownik zatwierdził to odstępstwo od nazwy biblioteki z D-6 w dniu 2026-12-23. Powód: projekt nie może używać biblioteki torch (licencja BSD).

**Odrzucona alternatywa.** Dosłowne użycie `sentence-transformers` z D-6, które wymaga torch. Odrzucamy je, ponieważ łamie zasadę "bez torch".

## ADR-2 | 2026-12-23 | Sposób obliczania sum kontrolnych

**Wybór.** Obie sumy kontrolne obliczamy za pomocą funkcji SHA-256.
- Suma kontrolna pliku (`doc_hash`) to SHA-256 całych bajtów pliku XML.
- Suma kontrolna wersetu (`verse_hash`) to SHA-256 tekstu `reference + "\n" + text` (kodowanie UTF-8). Tekst składa się z trzech części: odniesienia, znaku nowej linii i tekstu wersetu. Przykład: `Rdz 1,1`, potem nowa linia, potem tekst wersetu.

**Dlaczego.** Ten sposób obliczania jest prosty i zawsze daje ten sam wynik. Łatwo też sprawdzić, czy wynik jest poprawny. Test `tests/unit/test_hashing.py` pilnuje, że sposób obliczania się nie zmieni.

**Odrzucona alternatywa.** Moglibyśmy uwzględniać więcej pól lub fragmenty pliku XML. Nie wybieramy tego rozwiązania, ponieważ trudniej sprawdzić taki wynik, a specyfikacja tego nie wymaga.

## ADR-3 | 2026-12-23 | Wektory rzadkie BM25

**Wybór.** Wektory rzadkie `bm25_raw` i `bm25_lemma` tworzymy za pomocą `fastembed.SparseTextEmbedding("Qdrant/bm25")` (wagi IDF). W Qdrant oba pola mają ustawiony modyfikator IDF (`SparseVectorParams` z `modifier=IDF`). Nie dodajemy nowej biblioteki.

**Dlaczego.** Specyfikacja (D-1, W-6) wymaga wektorów rzadkich z wagami IDF. To rozwiązanie spełnia wymaganie i nie zwiększa liczby zależności projektu.

**Odrzucona alternatywa.** Własna implementacja BM25/IDF. Odrzucamy ją, ponieważ to więcej kodu bez korzyści wynikającej ze specyfikacji.

## ADR-4 | 2026-12-23 | Stałe identyfikatory wpisów w Qdrant

**Wybór.** Identyfikator wpisu (point id) w Qdrant obliczamy jako uuid5 z przestrzeni `NAMESPACE_URL` i tekstu `bible-snp:{verse_hash}`.

**Dlaczego.** Dzięki temu ten sam werset zawsze ma ten sam identyfikator. Powtórne zapisanie tego samego wersetu nadpisuje wpis zamiast tworzyć duplikat. Przebudowa kolekcji daje ten sam wynik przy każdym uruchomieniu (wymaganie Z-4).

**Odrzucona alternatywa.** Losowe identyfikatory albo identyfikatory nadawane przez bazę. Odrzucamy je, ponieważ wtedy powtórne uruchomienie mogłoby dać inny wynik.

## ADR-5 | 2026-12-23 | Ścieżka pominięcia (Z-2/W-7)

**Wybór.** Decyzję o pominięciu podejmujemy na podstawie `doc_hash`, zanim sparsujemy plik XML i zanim załadujemy jakikolwiek model. Przy pominięciu program nie wywołuje modeli i nie wykonuje żadnych zmian w bazie.

**Dlaczego.** Wymaganie Z-2 mówi, że przy tej samej sumie kontrolnej pliku bez `--force` program pomija całość bez użycia modeli i bez zmian w bazie.

**Odrzucona alternatywa.** Najpierw sparsować plik, a dopiero potem zdecydować o pominięciu. Odrzucamy to, ponieważ marnuje pracę i ryzykuje naruszenie Z-2.

## ADR-6 | 2026-12-23 | Ładowanie: albo pełny sukces, albo nic

**Wybór.** Najpierw przygotowujemy wszystkie wpisy: dane opisowe i wektory. Dopiero potem zmieniamy bazę. Najpierw tworzymy ponownie kolekcję albo sprawdzamy, czy już istnieje. Następnie zapisujemy wszystkie wpisy.

**Dlaczego.** Jeśli model albo plik XML spowoduje błąd, program kończy się kodem wyjścia 1, a baza zostaje bez zmian. W bazie nie ma wtedy częściowo zapisanych danych (wymaganie W-10).

**Odrzucona alternatywa.** Zapisywać wpisy do bazy od razu, werset po wersecie. To rozwiązanie zużywa mniej pamięci. Odrzucamy je jednak, ponieważ po błędzie część wpisów byłaby zapisana, a część nie.

## ADR-7 | 2026-12-23 | Poziomy testów

**Wybór.**
- Testy jednostkowe: Qdrant i wszystkie modele ML są mockowane.
- Testy akceptacyjne (wymagane): prawdziwe CLI/wejścia aplikacji, prawdziwy Qdrant, deterministyczne atrapy modeli, mały korpus testowy.
- Opcjonalne `real_e2e` (pomijane, gdy niedostępne): prawdziwy Qdrant i prawdziwe modele.

**Dlaczego.** Dzięki temu bramka testowa jest deterministyczna i nie wymaga ciężkich modeli (zgodnie z wymaganiem SPEC D-7).

**Odrzucona alternatywa.** Tylko testy z prawdziwymi modelami. Odrzucamy je na etapie bramki, ponieważ są wolne i niedeterministyczne.

## ADR-8 | 2026-12-23 | Język kodu

**Wybór.** Kod, komentarze oraz komunikaty na konsoli, w dzienniku i w błędach są po angielsku. Dokładne teksty wymagane przez specyfikację zostają bez zmian (na przykład słowo "pominięto" w komunikacie o pominięciu). Specyfikacje i README zostają po polsku.

**Dlaczego.** Ujednolicony język kodu ułatwia pracę agentom i ludziom spoza zespołu. Wyjątki wynikają wprost ze specyfikacji.

**Odrzucona alternatywa.** Całość po polsku. Odrzucamy ją, ponieważ kod ma być czytelny także dla osób, które nie znają polskiego.

## ADR-9 | 2026-12-23 | Obsługa wniosków o zmianę (CR)

**Wybór.** Wnioski o zmianę (ang. Change Request, w skrócie CR) dopisuje użytkownik jako nowe sekcje na końcu głównego pliku specyfikacji. Każdy CR planujemy i wdrażamy osobno od specyfikacji bazowej: osobny plan, osobne zatwierdzenia, osobny cykl pracy i osobne commity z identyfikatorem CR (na przykład `feat(cr-1): ...`). Pracy nad CR nie mieszamy z krokami, testami ani commitami specyfikacji bazowej.

**Dlaczego.** Dzięki temu specyfikacja bazowa i jej historia pozostają czyste, a każda zmiana jest widoczna i odwracalna osobno.

**Odrzucona alternatywa.** Wdrażanie CR razem z bieżącą pracą nad specyfikacją. Odrzucamy to, ponieważ zaciera granice między zakresem bazowym a zmianą.

## ADR-11 | 2026-12-27 | Brak zależności z licencją BSD; serwer wyszukiwania na Bottle

**Wybór.** Projekt nie używa żadnych zależności z licencją BSD (zasada twarda, decyzja użytkownika 2026-12-27). Warstwę HTTP wyszukiwania (SPEC-SEARCH) budujemy na `bottle>=0.12` (licencja MIT, zero zależności przechodnich). Serwer uruchamiamy przez standardowe `wsgiref` (biblioteka standardowa). Testy akceptacyjne HTTP wykonujemy przez standardowe `urllib.request`/`json` (bez `httpx`). Opcjonalny `gunicorn` (MIT) nie jest teraz dodawany.

**Dlaczego.** `bottle` jest zgodny z ograniczeniem licencyjnym i wystarcza dla dwóch punktów odczytu oraz serwowania statycznego GUI (KISS, jeden proces). `wsgiref` i `urllib` nie dodają zależności. To odchodzi od nazwy „Litestar" zapisanej wcześniej w `AGENTS.md` (Litestar ma licencję MIT, ale jego zależności przechodnie obejmują pakiety BSD, np. `msgspec`), więc `AGENTS.md` zostanie zaktualizowany przy wdrożeniu wyszukiwania.

**Odrzucona alternatywa.** Litestar (MIT) + uvicorn (BSD-3-Clause) + httpx (BSD-3-Clause) do testów. Odrzucamy ze względu na zależności BSD. Odrzucamy też Gin/Go: narzędzia Go mają licencję BSD, a osobny backend w Go dublowałby logikę Pythona (modele, normalizacja, lematyzacja) — sprzeczne z DRY/KISS.

## ADR-12 | 2026-12-27 | Liczby rozdziałów w tabeli ksiąg

**Wybór.** Tabela ksiąg w `app/load/books.py` (SPEC-LOAD D-4) przechowuje też statyczną liczbę rozdziałów dla każdej z 66 ksiąg oraz helper `chapter_count(...)`. Wartości zweryfikowano względem `data/Polish2018Bible.xml` (maksymalny numer rozdziału na księgę; rozdział Ml 4 istnieje w źródle, ale jest pusty). To jest źródło prawdy dla kroku W-S-2 (rozpoznanie odniesienia, odrzucenie rozdziału spoza zakresu).

**Dlaczego.** SPEC-SEARCH W-S-2 mówi wprost „liczba rozdziałów z tabeli ksiąg". Dane statyczne są deterministyczne, audytowalne i działają bez zapytania do korpusu (także na małej bazie testowej). Jedna wspólna tabela (DRY) dla ładowania i wyszukiwania.

**Odrzucona alternatywa.** Wyliczanie liczby rozdziałów z danych w Qdrant w czasie działania. Odrzucamy, bo zależy od załadowanego stanu, zachowuje się inaczej na bazie testowej (tylko rozdziały 1–2) i nie jest zgodne z dosłownym brzmieniem specyfikacji.

## ADR-13 | 2026-12-27 | Domyślny model ponownego porządkowania (reranker)

**Wybór.** Domyślny reranker wyszukiwania to `BAAI/bge-reranker-v2-m3` (licencja Apache-2.0) uruchamiany przez `fastembed.TextCrossEncoder` (bez torch). Używany tylko w trybach „sens" i „oba" na pierwszej stronie wyników (W-S-6, `RERANK_TOP_K = RESULTS_PER_PAGE`). Ustawienie `reranker_enabled = false` w konfiguracji wybiera `NullReranker` (bez rozgałęzienia w kodzie).

**Dlaczego.** Model jest wymieniony w specyfikacji (D-S-3) jako przykład, jest wielojęzyczny (dobry dla polskiego) i zgodny ze stosem fastembed/ONNX już używanym w projekcie. Ocenia tylko 25 par zapytanie-werset na zapytanie, więc nadaje się do uruchomienia na laptopie; w razie problemu z wydajnością można go wyłączyć konfiguracją.

**Odrzucona alternatywa.** `BAAI/bge-reranker-base` (mniejszy, ale słabszy jakościowo dla polskiego) oraz bardzo małe modele anglojęzyczne (np. MiniLM) — odrzucone z powodu gorszej jakości dla polskiego tekstu biblijnego.

## ADR-14 | 2026-12-27 | Licznik i stronicowanie z jednej listy rankingowej

**Wybór.** Każde żądanie wyszukiwania wykonuje DOKŁADNIE JEDNO zapytanie
fused do Qdrant (głębokość 10 000, W-S-7) z projekcją potrzebnych pól
(`HIT_PAYLOAD_FIELDS`). Z tej jednej listy pochodzą: strona wyników
(wycinek), licznik wersetów, licznik fragmentów i punkt odcięcia dla
dopisku „cd.". Nie używamy osobnego zapytania `count` ani przesunięcia
(offset) po stronie Qdrant; metoda `SearchRepository.search` z limit/offset
została usunięta — zostaje `ranking`.

**Dlaczego.** Dwa fakty z testów akceptacyjnych (S8): (1) licznik Qdrant
(`count`) nie umie zastosować zapytania — liczyłby WSZYSTKIE wersety
w zakresie filtrów, nie trafienia, więc licznik i lista opisywałyby różne
zbiory (sprzeczne z celem D-S-9: „licznik mówi prawdę o liczbie trafień");
(2) kolejność RRF w Qdrant nie jest stabilna przy różnych limitach —
strony liczone osobnymi zapytaniami z limit/offset odtwarzały tego samego
weseta na dwóch stronach i gubiły inne (zmierzone na liście 37 trafień).
Jedna lista rankingowej gwarantuje spójność stron i liczników z definicji.

**Odrzucona alternatywa.** Wierność literze D-S-9 (osobne zapytanie
zliczające `count` + przesunięcie w zapytaniu strony). Odrzucamy, bo
wymaga dwóch zapytań o różnej głębokości, których kolejności nie da się
pogodzić (punkty znikają i pojawiają się między stronami), a licznik
i tak by kłamał. Odchylenie od litery D-S-9 przy zachowaniu jego celu;
potwierdzone testami akceptacyjnymi (kryterium 7: brak luk i powtórzeń).

## ADR-15 | 2026-12-27 | Konteneryzacja: serwer wyszukiwania i ładowanie w Dockerze

**Wybór.** Obraz `python:3.12-slim` (zaakceptowany przez użytkownika; zasada
braku zależności BSD dotyczyła dotąd pakietów pip, a bazę obrazu zatwierdzono
osobno). W obrazie jest kod i model spaCy `pl_core_news_lg` (612 MB, stały
składnik). Modele fastembed (BGE-M3, reranker, razem ~4,5 GB) NIE są w obrazie:
pobierają się przy pierwszym użyciu do nazwanych wolumenów
(`/var/cache/fastembed`, `HF_HOME=/var/cache/huggingface`) i przetrwają
ponowne uruchomienia. `docker-compose.yml` dostaje usługę `search`
(pobieranie z `QDRANT_URL=http://qdrant:6333`, port 8000) i jednorazową
usługę `load` (profil `load`, katalog `data/` podmontowany tylko do odczytu,
logi do `./logs`). W kontenerze zostaje serwer `wsgiref` (bez `gunicorn`).
Kontener działa jako root (użycie lokalne; świadome uproszczenie).

**Dlaczego.** Ta sama paczka `pip install .` obsługuje oba wciażenia
(`ENTRYPOINT ["python", "-m"]` + `CMD`), bez nowych zależności pip.
Mały obraz z wolumenami na modele skraca budowanie i nie duplikuje 4,5 GB
w warstwach; wspólny wolumen między `search` i `load` oznacza pojedyncze
pobranie modeli. `wsgiref` wystarcza dla jednego użytkownika lokalnie
(KISS); `gunicorn` można dodać później osobną decyzją.

**Odrzucona alternatywa.** Wypieczenie modeli w obrazie (obraz ~7 GB,
deterministyczny, ale wolny w budowie i dystrybucji) oraz `gunicorn`
(MIT) — nowa zależność bez obecnej potrzeby. Woleliśmy też nie budować
osobnego obrazu dla ładowania — ten sam obraz, inny `CMD` (DRY).

## ADR-16 | 2026-12-28 | Czasowe cofnięcie wyszukiwania sens/oba i embeddings (CR-19)

**Wybór.** Z drzewa roboczego usuwamy całkowicie ścieżkę semantyczną:
wektor `dense` (BGE-M3) ze schematu kolekcji i z obu stron (load i query),
reranker cross-encoder (`app/search/rerank.py`), tryby `sens`/`oba`
(zostaje wyłącznie tryb `słowa`), parametr `mode` API (każde żądanie
z `mode=` → HTTP 400) oraz configi `reranker_enabled` i `min_dense_score`.
Wyszukiwanie działa na fuzji RRF trzech wektorów sparse (BM25 raw/lemma/
ascii); plakietki i podkreślenia części leksykalnej (pełne/kropkowane/
kreskowane, CR-1/12/13/17) pozostają. Decyzja zapisana w CR-19; powrót
funkcji = nowy CR i odtworzenie kodu z historii gita + pełna przebudowa
indeksu.

**Dlaczego.** Ścieżka semantyczna jest złożona (BGE-M3 ~1 s/werset przy
ładowaniu, reranker 20-38 s/stronę na CPU — deployment ma go wyłączonego,
progi dense wymagają strojenia) i wymaga przemyślenia. Martwy kod
utrzymywalibyśmy bez korzyści; historia gita zachowuje implementację
w całości. Usunięcie dense skraca pełny ładowanie z godzin do minut.

**Odrzucona alternatywa.** Zostawienie kodu dense/rerankera wyłączonego
configiem (szybszy powrót, ale martwy kod i testy do utrzymania oraz
myląca dokumentacja) i ciche mapowanie `mode=sens/oba` na `słowa`
(sprzeczne z ISSUE-1: brak cichego fallbacku).

## ADR-17 | 2026-12-31 | Sekcje Given/When/Then w testach

**Decyzja.** Każdy test zawiera komentarze `# Given`, `# When`, `# Then`
rozdzielające logiczne sekcje: przygotowanie, akcję i asercje. Dla
prostych przypadków dopuszczalny jest zwięzły podział (np. wspólny
`# Given / When`), ale podział musi być czytelny.

**Dlaczego.** Jednolita struktura testów ułatwia czytanie i przegląd
(człowiekowi i agentowi).

**Konsekwencja.** Nowe i zmieniane testy piszemy w tym formacie;
istniejące testy uzupełniamy przy okazji ich modyfikacji (bez osobnego
masowego przerabiania bez potrzeby).
