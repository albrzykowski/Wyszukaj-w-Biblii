# BUGS-DONE — naprawione błędy

Jeden błąd = jedna sekcja; **status aktualizujemy w miejscu**, a przy
zmianie statusu przenosimy sekcję między `BUGS-TODO.md` i `BUGS-DONE.md`
i odświeżamy indeksy w obu plikach. Numery ID są globalnie unikalne
i nieodnawialne.

Baza: `docs/BUGS-TODO.md` (otwarte) · `docs/BUGS-DONE.md` (naprawione)
· rejestr CR: `docs/CHANGE-REQUESTS-TODO.md` / `docs/CHANGE-REQUESTS-DONE.md`.

Statusy i zasada zmiany statusu: patrz `AGENTS.md` („Register statuses").

## Indeks

| ID | Tytuł | Status |
|-----|-------|--------|
| BUG-1 | Klik w wynik z innej księgi nie przeładowuje rozdziału | NAPRAWIONY |
| BUG-2 | Odniesienie z separatorem spacji nie jest rozpoznawane | NAPRAWIONY |
| BUG-3 | Brak tooltipa na podkreśleniach | NAPRAWIONY |
| BUG-4 | Puste części zapytania psują rozpoznanie odniesienia | NAPRAWIONY |
| BUG-5 | Legenda podkreśleń znika po kliknięciu wyniku | NAPRAWIONY |
| BUG-6 | „Szukaj w rozdziale" niszczy tekst wersetu | NAPRAWIONY przez USUNIĘCIE funkcji |
| BUG-7 | Atrybut `hidden` nie działa wizualnie (CSS nadpisuje) | NAPRAWIONY |
| BUG-9 | Pełny load pada na finalnym upsercie (limit 32 MB) | NAPRAWIONY |
| BUG-10 | Fragmenty rozdziałów rozbite przy przeplatanym rankingu (W-S-7) | NAPRAWIONY (`9d50c9b`) |
| BUG-11 | Pusty wektor zapytania anuluje działający recall (krótkie słowa) | NAPRAWIONY |
| BUG-12 | Porównanie: pusta lista rozdziałów do czasu zmiany księgi; „Pokaż” czysto nic nie robi | NAPRAWIONY (2027-01-01) |
| BUG-13 | Porównanie: link „Szukaj” prowadzi do /index.html → 404 | NAPRAWIONY (2027-01-01) |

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

- **Status:** NAPRAWIONY (2026-12-29; `9d50c9b`; naprawa zaplanowana
  w `bug10-chapter-fragment-grouping.md` poza repo).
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

## BUG-12 | 2027-01-01 | Porównanie: pusta lista rozdziałów do czasu zmiany księgi; „Pokaż” czysto nic nie robi

- **Status:** NAPRAWIONY (2027-01-01). Zgłoszone przez użytkownika podczas
  testów CR-32 („I can't select chapter number - the list is empty”). Błąd w
  implementacji (`app/search/static/compare.js`), nie w specyfikacji.
- **Objaw:** na `compare.html` po otwarciu strony lista rozdziałów jest
  pusta, mimo że lista ksiąg jest wypełniona i pierwsza księga (Rdz) jest
  domyślnie zaznaczona. Klik „Pokaż” nie daje żadnej reakcji — brak tabeli
  i brak komunikatu.
- **Przyczyna:**
  1. `fillChapterSelect` wywoływany był wyłącznie w obsłudze zdarzenia
     `change` selektu księgi oraz w `applyUrlState` (odtworzenie z URL-a).
     Po załadowaniu listy ksiąg przeglądarka sama zaznacza pierwszą opcję
     bez zdarzenia `change`, więc lista rozdziałów nie powstawała.
  2. Guard w obsłudze „Pokaż” kończył się cichym `return` — naruszenie
     zasady „no silent failures” (AGENTS.md, GUI rules).
- **Naprawa:** inicjalizacja `state.book` + `fillChapterSelect` po
  `loadBooksForCompare` (lista gotowa od razu); komunikaty zamiast cichego
  `return` („Wybierz księgę i rozdział.” / „Wybierz dwa przekłady.”);
  regresyjne testy jsdom w `tests/ui/compare.test.js`
  (`bug9_chapter_list_ready_on_load_and_submit_works`,
  `bug9_incomplete_selection_shows_message_no_request`); punkt w checklist
  (sekcja 9).

## BUG-13 | 2027-01-01 | Porównanie: link „Szukaj” prowadzi do /index.html → 404

- **Status:** NAPRAWIONY (2027-01-01). Zgłoszone przez użytkownika podczas testów
  CR-32 („http://localhost:8080/index.html?q=...&match=forms - 404”). Błąd w
  implementacji (`app/search/static/compare.js` + brak trasy w `api.py`).
- **Objaw:** klik „Szukaj” na `compare.html` prowadzi do
  `/index.html?<query string>` i kończy się 404; to samo przy ręcznym
  wpisaniu `/index.html`.
- **Przyczyna:** `restoreSearchLink()` ustawia href `/index.html` + zapisany
  query string (sessionStorage; mechanizm CR-31/32 przekazuje stan
  poprawnie), ale serwer obsługuje stronę wyszukiwania wyłącznie pod `/`
  (brak trasy `/index.html`).
- **Oczekiwanie:** link „Szukaj” wraca na działający adres strony
  wyszukiwania z zachowanym query string (auto-search odtwarza wyniki);
  adres `/index.html` też działa (symetria z `/compare.html`).
- **Naprawa (plan: `bug12-compare-chapter-list.md` poza repo):** href na `/`
  w `compare.js`; dodatkowa trasa `GET /index.html` w `api.py` (obronna);
  testy: jsdom (href) + unit API (200 + no-cache). Po naprawie: status
  NAPRAWIONY, sekcja do `BUGS-DONE.md`.
