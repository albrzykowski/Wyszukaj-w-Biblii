# BUGS — zarejestrowane błędy

Rejestr błędów znalezionych podczas testowania. **Bug = niezgodność
implementacji ze specyfikacją** (specyfikacja jest źródłem prawdy);
naprawa = doprowadzenie kodu do zgodności + test regresyjny. Zmiana
specyfikacji lub nowa funkcja to CR (`docs/CHANGE-REQUESTS.md`), nie bug.
Jeden błąd = jedna sekcja; status aktualizujemy w miejscu
(nowe / w naprawie / naprawiony w commit X).

## BUG-1 | 2026-12-27 | Klik w wynik z innej księgi nie przeładowuje rozdziału

- **Status:** NAPRAWIONY (2026-12-27; przyczyna usunięta z kodu, wdwożona
  w kontenerze i potwierdzona przez użytkownika).
- **Objaw:** po wyszukiwaniu „Bóg" w trybie „słowa" lista wyników pokazuje
  fragmenty z kilku ksiąg (pierwszy: Rdz 1). Klik w wynik z Księgi Wyjścia
  (Wj) zaznacza wynik, ALE prawa kolumna dalej pokazuje poprzedni rozdział
  (Rdz 1) — treść rozdziału się nie przeładowuje.
- **Oczekiwanie:** klik na wynik ma pokazać rozdział ostatnio wybranego
  trafienia i podświetlić werset (SPEC-SEARCH W-S-9; Z-S-5).
- **Reprodukcja:** 1) wyszukaj „Bóg", tryb „słowa"; 2) poczekaj na render
  listy i rozdziału Rdz 1 po prawej; 3) kliknij wynik z Wj (np. Wj 1,20).
  W konsoli przeglądarki: `Uncaught (in promise) TypeError: can't access
  property "hidden", $(...) is null` w `renderChapter`.
- **Przyczyna (potwierdzona zgłoszeniem z konsoli):** element podpowiedzi
  `#chapter-hint` leżał WŚROD `#chapter-body`. Pierwsze wyrenderowanie
  rozdziału chowa podpowiedź, a następnie czyści `chapter-body`
  (`textContent = ""`) — czyli USUWA ją z dokumentu. Każde kolejne
  `renderChapter()` wywala się na `$("chapter-hint").hidden = true`
  (element już nie istnieje), zanim cokolwiek narysuje — rozdział zostaje
  stary, a błąd widać tylko w konsoli. Dlatego pierwszy rozdział (Rdz)
  działał, a każdy kolejny już nie.
- **Naprawa:**
  - `index.html`: podpowiedź przeniesiona POZA `#chapter-body`
    (renderowanie rozdziału nie niszczy już własnego wskazania);
  - `app.js`: obronna obsługa brakującego elementu (`if (hint)`), żeby
    stary HTML w cache przeglądarki nie wywoływał krytycznego błędu;
  - dodatkowo (utwardzenie tej samej klasy błędów): `fetchJson` nie odrzuca
    obietnicy (błędy sieci widoczne jako stan „error", W-S-12);
    `ensureChapter` pokazuje komunikaty błędów z przyciskiem „spróbuj
    ponownie" zamiast milczeć; ignorowanie przestarzałych odpowiedzi
    (znacznik żądania); obrona przed `NaN` z `dataset`;
    `Cache-Control: no-cache` na `/` i `/static/*` (stary `app.js` nigdy
    więcej nie zostanie w cache).

## BUG-2 | 2026-12-27 | Odniesienie z separatorem spacji nie jest rozpoznawane

- **Status:** NAPRAWIONY (2026-12-27; naprawa `17fe82a`: prefiksy ksiąg
  longest-first z fallbackiem; wdrożone w kontenerze, zweryfikowane:
  `rdz 1 3` → rozdział 1; potwierdzone — użytkownik kontynuował testy bez
  nawrotu objawu).
- **Objaw:** wyszukanie `rdz 1 3` daje listę wyników (tekst), a ma otworzyć
  Rdz 1 z podświetlonym wersem 3. `Rdz 1,3` działa poprawnie.
- **Oczekiwanie:** W-S-2 krok 3 — „jeśli po niej stoi kolejna liczba
  (po przecinku albo spacji), to werset".
- **Reprodukcja:** wyszukaj `rdz 1 3` → status „results" zamiast
  „chapter_view".
- **Przyczyna:** zachłanny regex grupy księgi w `app/search/reference.py`
  dopasowuje „rdz 1" jako nazwę księgi; wyszukanie w tabeli ksiąg zawodzi;
  parser spada do wyszukiwania tekstu bez próby krótszych prefiksów
  (brak backtrackingu po nieudanym dopasowaniu księgi).
- **Naprawa:** po nieudanym wyszukaniu księgi ponawiać z krótszymi
  prefiksami (3 → 2 → 1 część) przed spadnięciem do wyszukiwania tekstu.

## BUG-3 | 2026-12-27 | Brak tooltipa na podkreśleniach

- **Status:** NAPRAWIONY (2026-12-27; `mark.title` ustawiane w
  `renderUnderlined`, wdrożone w kontenerze, test jsdom w `tests/ui`).
- **Objaw:** podkreślenia (`<mark class="full|dotted">`) nie mają etykiety
  po najechaniu kursorem.
- **Oczekiwanie:** W-S-8 — „Etykieta po najechaniu kursorem (tooltip)
  wyjaśnia różnicę stylów jednym zdaniem".
- **Reprodukcja:** najechanie kursorem na podkreślone słowo w wyniku —
  brak etykiety.
- **Przyczyna:** `renderUnderlined` w `app.js` nie ustawia atrybutu
  `title`.
- **Naprawa:** `title = "dopasowanie dokładne"` (pełne) / „dopasowanie po
  uproszczeniu (mniej pewne)" (kropkowane) — słowa jak w legendzie W-S-8.

## BUG-4 | 2026-12-27 | Puste części zapytania psują rozpoznanie odniesienia

- **Status:** NAPRAWIONY (2026-12-27; puste części odrzucane, wdrożone
  w kontenerze, zweryfikowane: `Rdz 1,` → rozdział 1).
- **Objaw:** `Rdz 1,` (przecinek na końcu) oraz `rdz 1  3` (podwójna
  spacja) → wyszukiwanie tekstu zamiast otwarcia rozdziału.
- **Oczekiwanie:** W-S-2 krok 1 — podział po odstępach i przecinkach;
  puste fragmenty nie są „częściami"; `Rdz 1,` = odniesienie do rozdziału 1.
- **Reprodukcja:** wyszukaj `Rdz 1,` → status „results" zamiast
  „chapter_view".
- **Przyczyna:** parser nie odrzuca pustych elementów po podziale.
- **Naprawa:** odrzucanie pustych części po podziale, przed dopasowaniem
  prefiksu księgi.

## BUG-5 | 2026-12-27 | Legenda podkreśleń znika po kliknięciu wyniku

- **Status:** NAPRAWIONY (2026-12-27; `hideStatusIfTransient` zachowuje
  legendę dopóki wyniki zawierają kropkowania, wdrożone w kontenerze,
  testy jsdom w `tests/ui`).
- **Objaw:** wyniki z kropkowanymi podkreśleniami pokazują legendę; klik
  w wynik z innej księgi przeładowuje rozdział i CHOWA legendę, choć
  kropkowane trafienia wciąż są na liście.
- **Oczekiwanie:** W-S-8 — legenda widoczna zawsze, „gdy w wynikach
  występują podkreślenia kropkowane" (dopóki takie wyniki są wyświetlane).
- **Reprodukcja:** wyszukaj `swiatlo` (tryb `oba`) → legenda widoczna →
  klik w wynik z innej księgi → legenda znika.
- **Przyczyna:** `ensureChapter()` po sukcesie wywołuje
  `hideStatusIfTransient()`, który chowa obszar statusów, gdy nie ma
  w nim błędu/podpowiedzi — legenda (status bez komunikatu) ginie.
  Potwierdzone testem jsdom na prawdziwym kodzie GUI.
- **Naprawa:** po sukcesie chować statusy tylko wtedy, gdy lista wyników
  nie zawiera kropkowanych podkreśleń.

## BUG-6 | 2026-12-27 | „Szukaj w rozdziale" niszczy tekst wersetu

- **Status:** NAPRAWIONY przez USUNIĘCIE funkcji (CR-15,
  `docs/CHANGE-REQUESTS.md`): „szukaj w rozdziale" usunięte całkowicie
  (decyzja użytkownika 2026-12-28 — mało wartości, komplikuje system);
  wcześniejsza naprawa (`12b11b9`, idempotentne odtwarzanie) usunięta
  razem z funkcją; wdrożone w kontenerze, test BUG-6 usunięty.
- **Objaw:** po wpisaniu frazy w „szukaj w rozdziale" i jej ZMIANIE (każdy
  klawisz = ponowne szukanie) tekst wersetów się dubluje/trói; po
  zamknięciu paska szukania tekst pozostaje zepsuty. Zmierzono
  (jsdom, prawdziwy kod GUI):
  `0. „Niech się stanie światło."` → po ponownym szukaniu
  `„Niech się stanie Niech się stanie światło."` → po wyczyszczeniu
  `„Niech się stanie NiechNiech się stanie światło."`.
- **Oczekiwanie:** podkreślenia „szukaj w rozdziale" są tymczasowe
  (W-S-9); czyszczenie/ponowne szukanie ma odtwarzać oryginalny tekst.
- **Reprodukcja:** rozdział → „szukaj w rozdziale" → wpisz `światło.`
  (trafienie na końcu tekstu) → zmień frazę na `niech` → tekst zdublowany.
- **Przyczyna:** `clearFindMarks()` podmienia tylko OSTATNI węzeł
  (`verse.lastChild`) na pełny oryginalny tekst, zostawiając wcześniejsze
  fragmenty (tekst-przed / `mark.find-hit` / tekst-po); każde czyszczenie
  DODAJE tekst. Ten sam wzorzec co BUG-1 (funkcja renderująca zależna od
  węzłów, które sama rozwaliła), ale w pasku szukania.
- **Naprawa:** `setVerseText` odtwarza CAŁĄ zawartość tekstową wersetu
  z `dataset.text` idempotentnie (usunięcie wszystkiego po `<sup>`,
  wstawienie świeżego węzła); `runFind` i `clearFindMarks` startują
  z czystej karty przy każdym wywołaniu.

## BUG-7 | 2026-12-28 | Atrybut `hidden` nie działa wizualnie (CSS nadpisuje)

- **Status:** NAPRAWIONY (2026-12-28; globalna reguła
  `[hidden] { display: none !important; }` w `styles.css` + test strażniczy
  `tests/unit/test_css_rules.py`; wdrożone w kontenerze `92e1ac1`,
  potwierdzone przez użytkownika).
- **Objaw:** komunikaty statusów (np. „nic nie znaleziono") zostają
  na ekranie po powrocie wyników (przy zmianie trybów i filtrów);
  legenda podkreśleń, paginacja i pasek „szukaj w rozdziale" nigdy
  się nie chowają (pager widać nawet przy jednej stronie).
- **Oczekiwanie:** ukrywanie elementów przez atrybut `hidden` ma działać
  (standard HTML; dotyczy W-S-8, W-S-9, W-S-11, W-S-13).
- **Reprodukcja:** „Bóg" w trybie `oba` (39 wyników) → przełącz na `sens`
  („nic nie znaleziono") → przełącz na `słowa` (39 wyników wraca,
  a komunikat „nic nie znaleziono" ZOSTAJE). To samo przy zmianie filtrów.
- **Przyczyna:** `styles.css` definiuje `display: flex` dla `.status`,
  `.status-legend`, `.pager` i `.find-bar` — elementów przełączanych
  atrybutem `hidden`. Reguła autorska bije domyślną regułę przeglądarki
  `[hidden] { display: none }` (pochodzenie autorskie > user-agent),
  więc atrybut jest wizualnie nieskuteczny; w arkuszu nie ma żadnej
  reguły `[hidden]` (grep: 0).
- **Dlaczego testy nie złapały:** jsdom nie stosuje CSS — testy
  asertywowały właściwość `hidden` (prawdziwą w DOM), a przeglądarka
  i tak pokazywała element; ślepa plamka sieci regresyjnej.
- **Naprawa:** globalna reguła `[hidden] { display: none !important; }`
  na początku `styles.css` (przywraca zachowanie platformy dla wszystkich
  elementów) + test strażniczy (styles.css musi zawierać regułę
  `[hidden]`) + weryfikacja manualna w przeglądarce (jedyne wiarygodne
  sprawdzenie CSS).

## BUG-9 | 2026-12-28 | Pełny load pada na finalnym upsercie (limit 32 MB)

- **Status:** NAPRAWIONY (2026-12-28; chunking w `upsert_points`).
- **Objaw:** `python -m app.load --source-file=data/Polish2018Bible.xml
  --force` — embedding dochodzi do 100% (31 150 wersetów), po czym
  końcowy upsert dostaje `400 (Bad Request): JSON payload (71656616
  bytes) is larger than allowed (limit: 33554432 bytes)`. Kolekcja
  zostaje pusta (0 punktów) — naruszenie all-or-nothing w odczuciu
  użytkownika (pełny nieudany przebieg bez widocznego efektu).
- **Przyczyna:** `upsert_points` wysyła WSZYSTKIE punkty w jednym
  żądaniu HTTP; 31 150 wersetów ≈ 71,6 MB JSON > limit Qdranta
  (`max_request_size_mb`, domyślnie 32).
- **Naprawa:** chunking w `upsert_points` — wysyłka partiami
  (batch_size=512), `wait=True`; deterministyczne `point_id` (uuid5)
  czyni ponowne przebiegi idempotentnymi.
- **Weryfikacja:** bramki unit + acceptance przechodzą; pełny load
  BG1875 (31 171 wersetów) kończy się sukcesem.

## BUG-10 | 2026-12-28 | Fragmenty rozdziałów rozbite przy przeplatanym rankingu (W-S-7)

- **Status:** NOWY (2026-12-28) — naprawa zaplanowana, **wstrzymana
  decyzją użytkownika** (plan: `bug10-chapter-fragment-grouping.md`
  poza repo).
- **Objaw:** wyszukiwanie `q=Bóg`, `match=exact`, `testament=Stary
  Testament` — licznik mówi „37 wersetów w **4** fragmentach", ale lista
  renderuje **14 grup**; trafienia Rdz 1 są rozbite na 5 fragmentów
  (część z „cd.", część bez).
- **Przyczyna:** ranking dla częstego słowa jest PRZEPLATANY między
  rozdziałami (Rdz 1 → Wj 2 → Wj 1 → Rdz 1 → …), a `group_fragments`
  skleja tylko KOLEJNE ciągi tego samego rozdziału. Przy przeplatanym
  rankingu jeden rozdział dostaje wiele pozycji listy.
- **Specyfikacja (W-S-7):** „trafienia z jednego rozdziału sklejamy
  w jedną pozycję listy … Granica strony może rozciąć fragment:
  kontynuacja … dostaje dopisek «cd.»" — czyli jeden rozdział NA
  STRONIE = jeden fragment. Implementacja (grupowanie po ciągach) ≠
  specyfikacja. Licznik (różne rozdziały) jest zgodny ze specem;
  niezgodne jest renderowanie.
- **Naprawa (zaplanowana, nie wdrażana):** grupowanie po rozdziale
  w obrębie strony (merge nieciągłych ciągów; kolejność fragmentów =
  pierwsze trafienie w rankingu, wersetów wewnątrz = ranking); „cd."
  gdy rozdział miał trafienia na bezpośrednio poprzedniej stronie;
  licznik bez zmian.
- **Alternatywa odrzucona:** kolejność wyników po porządku biblijnym
  (zmiana semantyki W-S-5/W-S-7 → osobny CR).

## BUG-11 | 2026-12-28 | Pusty wektor zapytania anuluje działający recall (krótkie słowa)

- **Status:** NAPRAWIONY (2026-12-29; `app/load/store.py`,
  `app/search/repository.py` + testy regresyjne; mały korpus przebudowany,
  wdrożone w kontenerze, zweryfikowane live).
- **Objaw:** `?q=On&match=exact` zwraca `no_matches`, mimo że Rdz 1,16
  zawiera „Utworzył **On** również gwiazdy." (próbka Rdz 1–2, Wj 1–2).
- **Diagnoza (empiryczna):** recall DZIAŁA (MatchText „on" → 6 wersetów),
  weryfikacja DZIAŁA („On" w Rdz 1,16 → zakres (103,105)), ale RANKING
  zwraca 0: fastembed `Qdrant/bm25` nadał tokenowi „on" wagę 0
  (ultra-częste słowo w wewnętrznej tabeli IDF modelu → waga zerowa
  odrzucona) → **pusty wektor zapytania** (`indices: [], values: []`)
  → wyszukiwanie wektorowe z pustym zapytaniem nie zwraca NIC, nawet
  z filtrem przypomnienia → weryfikacja nie ma czego badać.
- **Klasa błędu:** ta sama co Opcja B (etap rankingu wektorowego anuluje
  działający filtr przypomnienia); dotyczy krótkich/częstych słów
  („on", „ona", „ja", „ty"…) i obu trybów.
- **Naprawa:** `scoring: true` na wszystkich trzech indeksach tekstowych;
  w `ranking`: oba wektory zapytania puste → ranking `TextQuery` na polu
  trybu (`spec.field`) z zachowanym filtrem przypomnienia; jeden niepusty
  → RRF z jednego niepustego prefetcha; oba niepuste → RRF bez zmian.
  Przebudowa małego korpusu + smoke: „On"/exact → Rdz 1,16 i Rdz 2,3
  (twarda weryfikacja wielkości litery); „on" → 4 trafienia; „On" +
  `ignore_case` → 6; „ja" → Wj 2,9; „Bóg" i `forms`/`ignore_diacritics`
  bez regresji; bramki unit + acceptance + ruff przechodzą.

## BUG-8 | 2026-12-28 | Korpus SNP 2018 nie zawiera treści Jl 3:6-21 (hebr. Jl 4)

- **Status:** NOWY (2026-12-28). Uwaga: to wada DANYCH źródłowych
  (`data/Polish2018Bible.xml`, plik z Beblii; gitignored), nie kodu —
  loader wiernie wczytuje to, co jest w pliku. Wymaga weryfikacji ze
  źródłem OSIS przekładu i naprawy u źródła (nowy plik), nie w kodzie.
- **Objaw:** księga Joela w korpusie SNP kończy się na Jl 3,5
  („Wtedy każdy, kto wezwie imienia PANA, będzie wybawiony…").
  Treść sądu nad narodami (hebrajski rozdział 4 / chrześcijańskie
  Jl 3,1-21: „dolina Josafata", „Egipt", „dzień PANA") nie występuje
  w pliku nigdzie — w całej księdze Jl nie ma ani jednego wersetu
  ze słowem „Egipt".
- **Wykrycie:** porównanie adresów wersetów SNP 2018 (31 150) z
  konwersją BG1875 (`data/BG1875.bbl.mybible`, 31 171; konwerter CR-18).
  Różnica netto +21 dla BG1875 to W CAŁOŚCI Joels: BG ma 26 adresów
  w Jl, SNP tylko 5. Pozostałe księgi bilansują się do zera
  (renumeracja hebrajska vs chrześcijańska — ta sama treść pod innymi
  adresami: np. SNP Ml 3,19-24 = BG Ml 4,1-6; SNP 1 Krn 5,27-41 =
  BG 1 Krn 6,1-15; SNP Ne 3,33-38 = BG Ne 4,1-6 — NIE są błędami).
- **Reprodukcja:**
  `python -m app.convert --input=data/BG1875.bbl.mybible --output=/tmp/bg1875.xml`,
  następnie porównanie zbiorów `(book, chapter, verse)` obu plików
  XML; `Jl 3,6..21` istnieje tylko w BG1875, a treści (Jl 3,1-21 BG)
  nie ma w SNP pod żadnym adresem.
- **Oczekiwanie:** korpus ma zawierać pełny tekst przekładu; Jl po
  hebrajsku ma 4 rozdziały, po chrześcijańsku 3 (z 21 wersetami w rozdz.
  3) — SNP ma 3 rozdziały, ale rozdz. 3 ma tylko 5 wersetów
  (= BG Jl 2,28-32, perykopa o Duchu); brakuje ~16 wersetów treści.
- **Możliwe przyczyny (do weryfikacji):** błąd w pliku źródłowym Beblii
  (utraty przy konwersji źródła do XML) albo celowy skrót w tym wydaniu
  cyfrowym. Do rozstrzygnięcia porównaniem ze źródłem OSIS projektu
  SNP 2018 i z wydaniem papierowym.
- **Dalsze kroki (po weryfikacji):** poprawiony plik źródłowy → pełny
  `python -m app.load --force`; do tego czasu wyszukiwanie w Jl zwraca
  niepełny rozdział 3.
