# CHANGE-REQUESTS-TODO — zgłoszenia do wdrożenia

Jedno zgłoszenie = jedna sekcja; **status aktualizujemy w miejscu**,
a przy zmianie statusu przenosimy sekcję między
`CHANGE-REQUESTS-TODO.md` i `CHANGE-REQUESTS-DONE.md` i odświeżamy
indeksy w obu plikach. Numery ID są globalnie unikalne i nieodnawialne.
Treści sekcji CR nie edytujemy (zmienia je użytkownik).

Baza: `docs/CHANGE-REQUESTS-TODO.md` (do wdrożenia) ·
`docs/CHANGE-REQUESTS-DONE.md` (wdrożone / cofnięte) · rejestr błędów:
`docs/BUGS-TODO.md` / `docs/BUGS-DONE.md`.

Statusy i zasada zmiany statusu: patrz `AGENTS.md` („Register statuses").

## Indeks

| ID | Tytuł | Status |
|-----|-------|--------|
| CR-26 | Wyszukiwanie w wielu Bibliach (selektor przekładu) | przyjęty, do wdrożenia |
| CR-27 | Widoczne, nieaktywne opcje w trybie „formy" | przyjęty, do wdrożenia |
| CR-28 | Etykieta trafności (względny %) przy każdym wersecie listy wyników | przyjęty, do wdrożenia |
| CR-29 | Usunięcie etykiety „wynik wybrany" z ramki zaznaczonego wersetu | przyjęty, do wdrożenia |
| CR-30 | Operatory boolowskie `AND` / `OR` / `NOT` i cudzysłowy jako literal | przyjęty, do wdrożenia |
| CR-31 | Udostępnialne URL-e: stan wyszukiwania i wybrany werset | przyjęty, do wdrożenia |
| CR-32 | Porównanie przekładów wers w wers (osobna strona) | przyjęty, do wdrożenia |
| CR-35 | Złożoność cyklomatyczna ≤ 5 | przyjęty, do wdrożenia |

### CR-26 | 2026-12-30 | Wyszukiwanie w wielu Bibliach (selektor przekładu)

*(zgłoszone przez użytkownika 2026-12-29/30: „I want to be able to search
in multiple Bibles, so that should be additional 'filter' to select Bible.
It probably implies to use different collections for each Bible";
decyzje z dyskusji: parametr wymagany, wyłącznie jedna Biblia na
zapytanie, rejestr SNP 2018 + BG1875, pole `bible` w payload)*

- **Status:** przyjęty, do wdrożenia (plan: `cr26-multi-bible-search.md`
  poza repo); **nie wdrożony** na życzenie użytkownika (2026-12-30).
- **Zakres:** użytkownik wybiera przekład („Biblia") jako dodatkowy filtr
  w GUI i API. **Osobna kolekcja Qdranta na każdy przekład**: `bible_snp`
  (istniejąca, bez zmiany nazwy), `bible_bg1875` (nowa). Rejestr Biblii
  w `app/load/bibles.py` (wzorzec `books.py`, SPEC-LOAD D-4):
  `id → {collection, nazwa}`; na start `snp` (SNP 2018) i `bg1875`
  (BG1875, skonwertowany przez CR-18).
- **API:** `GET /api/bibles` (lista `{id, name}` dla GUI, wzorzec
  `/api/books`); parametr `bible` **wymagany** na `GET /api/search`
  i `GET /api/chapter` — brak lub nieznana wartość → HTTP 400
  (konsekwentnie z `match`, CR-23; brak back-compat i wartości
  domyślnej). `SearchRepository` działa na kolekcji wybranej Biblii.
- **Load:** `python -m app.load --source-file=... --bible=<id>` ładuje
  do kolekcji przypisanej do id; każdy punkt dostaje w payload pole
  `bible` (id przekładu) obok `doc_hash`/`verse_hash` (SPEC-LOAD D-1)
  — proweniencja i przygotowanie pod przyszłe scalanie (wymaga
  przebudowy korpusów przy wdrożeniu). Niezmienniki Z-x bez zmian:
  `doc_hash` → skip/rebuild **per przekład**, all-or-nothing,
  niezależne statystyki IDF/BM25.
- **GUI:** trzeci select „Biblia" (pierwszy z lewej, przed Testamentem
  i Księgą), opcje z `/api/bibles`; zgodnie z CR-24 zmiana wyboru
  aktualizuje tylko stan, wyszukiwanie dopiero po „Szukaj"/Enter;
  żądania `search`/`chapter` zawsze przesyłają `bible=`. Bez nowych
  zależności (D-S-6, vanilla JS).
- **Zakres wyników:** wyłącznie **jedna Biblia na zapytanie** (filtr
  zawęża też liczniki, fragmenty, paginację i rozdział). Scalanie
  wyników z wielu przekładów nie jest w tym CR (osobny CR w przyszłości).
- **Testy:** unit (rejestr, walidacja 400, `/api/bibles`, wybór kolekcji,
  pole `bible` w payload), acceptance (dwie kolekcje, load/skip/rebuild
  per przekład, izolacja wyników, determinizm), jsdom (selektor,
  CR-24, brak auto-search) + checklist manualny.
- **Wersja:** 0.12.0 (po CR-25 wycofanym; bieżąca 0.11.0 → 0.12.0);
  commit `feat(cr-26): ...`.
- **Uzasadnienie (antytezy):** jedna kolekcja + pole `translation`
  vs kolekcja na przekład — ta pierwsza łamie niezmiennik `doc_hash`
  → skip (różne pliki źródłowe, różne hashe w jednej kolekcji) i
  miesza IDF między tłumaczeniami → **odrzucona**; domyślne `bible=snp`
  vs parametr wymagany → jawność i spójność z CR-23 (decyzja
  użytkownika); tryb „wszystkie Biblie" od razu → **odrzucony**
  (mieszanie rankingów z różnych przestrzeni IDF to osobny CR).
- **Uwaga:** BUG-8 (brak Jl 3,6-21 w pliku SNP 2018) pozostaje wadą
  danych źródłowych; wybór BG1875 (pełny Jl 3) pozwala obejść brak.

### CR-27 | 2026-12-30 | Widoczne, nieaktywne opcje w trybie „formy"

*(zgłoszone przez użytkownika 2026-12-30: „When I switch to 'formy'
mode I want to see this options but first should be checked and second
uncheck and also both should be inactive - unavailable for chenge";
kolejność: po CR-26)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr27-forms-mode-disabled-options.md` poza repo); **nie wdrożony**
  na życzenie użytkownika (2026-12-30).
- **Zakres (wyłącznie GUI, bez zmian w API i backendzie):** w trybie
  „formy" oba checkboxy opcji pozostają **widoczne, lecz zablokowane**
  (`disabled`):
  - „bez rozróżniania wielkości liter" — **zaznaczona**,
  - „bez ogonków" — **odznaczona**.
  W trybie „dokładnie" oba pola są aktywne i zachowują wybór
  użytkownika (przejście `dokładnie → formy → dokładnie` nie gubi
  jego stanu). Zmiana trybu nadal nie odpala wyszukiwania (CR-24);
  opcje pozostają wyłączne dla `exact` w API (CR-23).
- **Uzasadnienie:** stany te są faktyczną, sztywną semantyką trybu
  „formy" (lematyzacja ignoruje wielkość liter; `text_lemma` nie ma
  składania ogonków, `forms_ascii` usunięty w CR-23). Zamiast ukrywać
  checkboxy, GUI pokazuje ich niezmienność wprost — uczciwość
  interfejsu bez zmiany zachowania wyszukiwania.
- **Pliki:** `app.js` (synchronizacja stanu przy zmianie trybu,
  zapamiętanie stanu dla „dokładnie"), `styles.css` (wyszarzenie
  `input:disabled` + etykiety, `cursor: not-allowed`); `index.html`
  bez zmian; testy jsdom + punkt w checklist manualnym.
- **Wersja:** 0.12.1 (po CR-26 na 0.12.0); commit `feat(cr-27): ...`.
- **Antyteza:** ukrywanie opcji w „formy" (status quo z CR-23) —
  odrzucona przez użytkownika; zablokowane pole komunikuje regułę
  bez konieczności sięgania do specyfikacji. Ryzyko próby kliknięcia
  w nieaktywne pole mitygowane wyszarzeniem.

### CR-28 | 2026-12-30 | Etykieta trafności (względny %) przy każdym wersecie listy wyników

*(zgłoszone przez użytkownika 2026-12-30: „I want to have a label with
relevance score for each result that is presented in left column";
decyzje z dyskusji: względny %, per werset, wyłącznie lewa kolumna)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr28-relevance-labels.md` poza repo); **nie wdrożony** na życzenie
  użytkownika (2026-12-30).
- **Zakres:** każdy werset w listach fragmentów (lewa kolumna) dostaje
  etykietę **względnej trafności w procentach**
  `round(100 * score / max_score)`, gdzie `max_score` to najwyższy
  wynik w pełnym rankingu zapytania (deterministycznie, ADR-14;
  przy progu `counts_capped` z CR-17 — maksimum z pobranej głębokości).
  Najlepsze trafienie = `100`; ten sam werset ma identyczny %
  niezależnie od strony (normalizacja nie zależy od wycinka strony).
  Etykieta opcjonalnie z podpowiedzią (`title`) wyjaśniającą sens
  wartości. Widok rozdziału (prawa kolumna) i pozostałe pola
  kontraktu `results` bez zmian, poza nowym polem w wersecie.
- **Uzasadnienie formatu (antyteza):** surowy `score` nie nadaje się do
  prezentacji — zależy od ścieżki rankingu (RRF ≈ 0.03 dla `exact`/
  `forms`, nieograniczony BM25 przy `ignore_diacritics` i fallbacku
  BUG-11), więc byłby nieporównywalny między trybami i nieczytelny.
  Względny % jest zrozumiały i stabilny w obrębie zapytania (nie jest
  jednak miarą trafności bezwzględnej — stąd podpowiedź).
- **Antytezy (odrzucone):** etykieta na poziomie fragmentu (rozdziału)
  i etykieta w widoku rozdziału — użytkownik wybrał per werset i tylko
  lewa kolumna; powrót do usuniętych w CR-21 badge'ów parametrów
  dopasowania to odrębna funkcja (nie ta zmiana).
- **Pliki:** `shaping.py` (`ShapedVerse.relevance`, `max_score` w
  `shape_page`), `service.py` (`max_score` z rankingu), `app.js` +
  `styles.css` (render małej etykiety % przy referencji wersu,
  tooltip, bez zmian w `renderChapter`); testy unit, jsdom,
  acceptance (spójność % między stronami) + checklist manualny.
- **Kolejność / wersja:** po CR-26 (0.12.0) i CR-27 (0.12.1); CR-28
  zmienia kontrakt API → **0.13.0**; commit `feat(cr-28): ...`.

### CR-29 | 2026-12-30 | Usunięcie etykiety „wynik wybrany" z ramki zaznaczonego wersetu

*(zgłoszone przez użytkownika 2026-12-30 jako „New Bug": „Remove label
'wynik wybrany' in the frame that highlits selected result in right
column. Frame is enught. This label sometimes covers the verset text
that is below." Klasyfikacja: **CR, nie BUG** — etykieta pochodzi
ze szablonu D-S-6, więc implementacja jest zgodna ze specyfikacją;
zmiana wzorca GUI = zmiana specyfikacji)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr29-remove-selected-label.md` poza repo); **nie wdrożony**
  na życzenie użytkownika (2026-12-30).
- **Diagnoza:** etykieta jest generowana pseudoelementem
  `.verse--selected::after { content: "wynik wybrany"; position:
  absolute; top: 6px; right: 8px; … }` w `app/search/static/styles.css`
  (linia 124), skopiowanym ze szablonu D-S-6
  (`docs/szablon-gui-wyszukiwarki-html.html`, linia 126). Spec
  W-S-9 używa pojęcia „podświetlenie «wynik wybrany»" dla stanu
  zaznaczenia (ramka + tło), nie nakładki tekstowej. Ponieważ
  etykieta jest pozycjonowana absolutnie nad wersem o paddingu
  `3px 8px`, nachodzi na tekst i czasem zasłania werset poniżej.
- **Zakres:** usunięcie reguły `.verse--selected::after` w
  `styles.css`; sam styl ramki i tła `.verse--selected` oraz
  logika zaznaczania/kliku/przewijania (`app.js`) zostają bez zmian.
  Szablon D-S-6 w `docs/` jest read-only dla agenta — CR odnotowuje
  celowe odstępstwo implementacji od szablonu do uwzględnienia
  przy kolejnej rewizji specyfikacji.
- **Testy / weryfikacja:** strażniczy test w
  `tests/unit/test_css_rules.py` (brak `content: "wynik wybrany"`
  w `styles.css`, analogicznie do strażnika `[hidden]` z BUG-7),
  punkt w checklist manualnym (ramka bez etykiety, tekst nie
  zasłonięty), ruff + unit + jsdom + acceptance, rebuild i
  weryfikacja wizualna w przeglądarce.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0)
  → **0.13.1** (zmiana wizualna, bez zmiany API); commit
  `feat(cr-29): ...`.
- **Antyteza:** etykieta pomagała zlokalizować zaznaczony werset po
  przewinięciu rozdziału — odrzucona przez użytkownika: ramka + tło
  wystarczają, a zasłanianie tekstu jest gorsze.

### CR-30 | 2026-12-30 | Operatory boolowskie `AND` / `OR` / `NOT` i cudzysłowy jako literal

*(zgłoszone przez użytkownika 2026-12-30: „Do we have CR to handle
boolean operators in user search phrase?", doprecyzowane w dyskusji:
składnia `slowo AND NOT slowo` / `slowo OR NOT slowo` zamiast
minuslisty, inkluzywny OR, AND > OR, bez nawiasów w v1, operatory
wyłącznie WIELKIMI literami, cudzysłowy jako escape, parser przed
normalizacją. Spec `SPEC-SEARCH.md` odrzucała operatory z furtką CR;
zmiana specyfikacji = ten CR)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr30-boolean-operators.md` poza repo); **nie wdrożony** na życzenie
  użytkownika (2026-12-30).
- **Gramatyka:**
  `zapytanie : term (OP term)*`, `OP = AND | OR`;
  `term : [NOT] element`; `element : słowo | fraza | "literal"`
  (fraza = słowa rozdzielone spacjami).
  - Operatory **wyłącznie WIELKIMI literami** (`AND`, `OR`, `NOT`);
    małe `and`/`or`/`not`, „i", „nie" to zwykłe słowa zapytania.
  - `NOT` **tylko** jako modyfikator termu po operatorze:
    `a AND NOT b` / `a OR NOT b`. Samotne `NOT` (`a NOT b`, `NOT a`)
    → **HTTP 400** (konwencja walidacji CR-23).
  - Priorytet **AND > OR**: `a AND b OR c` = `(a AND b) OR c`.
    **Nawiasy nie są obsługiwane w v1** (YAGNI; osobny CR w przyszłości).
  - `OR` jest **inkluzywny** (logiczne ∨), **nie XOR**:
    `p OR NOT q` ≡ p ∨ ¬q (odrzucenie tylko gdy ¬p ∧ q); w wersecie
    zawierającym oba słowa trafia. XOR nie istnieje w języku.
  - **Cudzysłowy** `"…"` oznaczają element literalny — wyłączają
    rozpoznawanie operatora (`"AND"` = szukanie słowa „AND"); poza
    operatorami są neutralne (`"On"` ≡ `On`, zwraca te same wyniki
    co `On`); niedomknięty cudzysłów → **HTTP 400**. Naprawiają
    dzisiejszą niespójność (`exact` szukał dosłownych znaków `"`,
    `forms` wycinał je przez tokenizację).
  - **Parser działa na surowym zapytaniu, przed wszelką normalizacją**:
    `ignore_case`, `ignore_diacritics` i lematyzacja dotyczą WYŁĄCZNIE
    termów, nigdy tokenów gramatyki (gdyby `AND` zlowerpowano do
    `and`, zapytanie cicho zmieniłoby sens na frazę — pułapka,
    przed którą ostrzega spec).
  - Zapytania **bez operatorów** działają dokładnie jak dziś (fraza
    sąsiednia, CR-23 / BUG-11 bez zmian). Puste wyniki (w tym gdy
    `NOT` wykluczy wszystko) → standardowy `no_matches` (W-S-4), bez
    sekcji „co usunięto".
- **Przykłady:** `światło AND ciemność`; `światło AND NOT ciemność`;
  `grzech OR pokuta`; `grzech OR NOT pokuta`; `duch święty AND ogień`;
  `"AND" OR światło`; `"On"` ≡ `On`; błędy 400:
  `światło NOT ciemność`, `NOT światło`, `"On`.
- **Mechanizm:** nowy parser (`app/search/query_lang.py`) → drzewo
  boolowskie; recall w `repository.py` odwzorowuje drzewo 1:1 na filtr
  Qdranta (`AND` → `must`, `OR` → `should`, `NOT` → `must_not`
  MatchText na polu trybu) jako nadzbiór weryfikacji; `verify.py`
  ewaluuje drzewo per werset (fraza = sąsiednia sekwencja, `AND` =
  obecność niezależna, `NOT` = nieobecność) i wyznacza zakresy
  podkreśleń dodatnich elementów (styl wg trybu). Ranking, liczniki
  i paginacja bez zmian — jedna zweryfikowana lista (ADR-14), więc
  spójność licznika z listą (D-S-9 w furtce specu) jest automatyczna.
- **Tryby:** `exact` (word-bounded literal, z opcjami wielkości
  liter/ogonków stosowanymi do termów) i `forms` (po lemacie).
- **GUI / zależności:** brak zmian w v1; brak nowych bibliotek
  (D-S-6, Z-S-x bez zmian).
- **Testy:** unit (parser: gramatyka, priorytet AND>OR, cudzysłowy,
  WIELKIE vs małe, błędy składni → 400, parser przed normalizacją;
  verify: AND/OR/NOT w obu trybach i `p OR NOT q`; repository:
  `must`/`should`/`must_not`), acceptance (zapytania mieszane,
  determinizm, spójność liczników/paginacji, `no_matches`),
  bramki ruff + unit + acceptance + rebuild i smoke live.
- **Kolejność / wersja:** po CR-26 (0.12.0), CR-27 (0.12.1),
  CR-28 (0.13.0), CR-29 (0.13.1) → **0.14.0**; commit `feat(cr-30): ...`.
- **Antytezy:** minuslista `-słowo` → odrzucona (słowny `NOT`);
  samotny `a NOT b` → odrzucony (wymagany operator); nawiasy w v1 →
  odrzucone (YAGNI); operatory niewrażliwe na wielkość liter →
  odrzucone (kolizje słów, normalizacja musi iść po parserze); XOR →
  nieobsługiwany; pominięcie cudzysłowów → odrzucone przez użytkownika
  (luka literalnego `AND` i niespójność `exact` vs `forms`).

### CR-31 | 2026-12-30 | Udostępnialne URL-e: stan wyszukiwania i wybrany werset

*(zgłoszone przez użytkownika 2026-12-30: „When I hit search butto, the
URL in browser doesnt change. That means that I cant share search
results with somebody (send somebody the link). How to fix this?";
doprecyzowane: historia pushState + popstate oraz link do dokładnie
wskazanego fragmentu/wersetu)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr31-shareable-urls.md` poza repo); **nie wdrożony** na życzenie
  użytkownika (2026-12-30).
- **Zakres (wyłącznie GUI, bez zmian w API i backendzie):** stan
  potwierdzonego wyszukiwania i wybrany werset synchronizowane z URL
  przez vanilla History API (D-S-6):
  `/?q=…&match=…&ignore_case=…&ignore_diacritics=…&testament=…&book=…&page=…&sel=<book>,<chapter>,<verse>`
  - Pomijamy parametry domyślne (`match=exact`, wyłączone opcje,
    `page=1`, brak filtrów, brak `sel`); `URLSearchParams` koduje
    polskie znaki. `sel` to stabilny identyfikator
    `(book_number, chapter, verse)` determinujący otwarty rozdział
    i podświetlony werset.
  - **„Szukaj"/Enter i paginacja → `history.pushState`** (Wstecz/Dalej
    przechodzi między wyszukiwaniami i stronami; `popstate` odtwarza
    pełny stan: formularz, wyniki, stronę, rozdział, werset).
  - **Klik w wynik (wybór wersetu) → `history.replaceState`** —
    aktualizuje `sel` w bieżącym wpisie historii bez jej zaśmiecania;
    skopiowany link zawsze prowadzi do aktualnie wybranego wersetu.
  - **Zmiana trybu/filtrów/checkboxów bez „Szukaj" nie zmienia URL**
    (spójnie z CR-24; URL = stan potwierdzony).
  - **Otwarcie linka z parametrami** → wypełnienie formularza,
    automatyczne wykonanie wyszukiwania i (jeśli `sel`) otwarcie
    rozdziału + przewinięcie/podświetlenie wersetu. URL bez
    parametrów → strona startowa bez auto-search.
  - Walidacja liczbowych parametrów (`page`, `sel`, `book`) z obroną
    przed `NaN`; nieznane parametry ignorowane. Reguły GUI
    (BUG-1/5/6/7/10) bez zmian.
  - **Przycisk „Kopiuj link" obok „Szukaj"** (rozszerzenie zatwierdzone
    2026-12-30): kopiuje do schowka **aktualny stan** tą samą funkcją
    serializacji co URL-sync (z `sel`, gdy werset wybrany; przed
    pierwszym wyszukiwaniem nieaktywny lub kopiuje URL bazowy —
    decyzja implementacyjna). `navigator.clipboard.writeText(...)` +
    krótki komunikat potwierdzający; przy błędzie lub braku Clipboard
    API (HTTP poza `localhost` = nieSecure context) **fallback bez
    cichej porażki**: pole z URL-em do ręcznego skopiowania (próba
    `document.execCommand('copy')`, w ostateczności zaznaczenie
    tekstu). Bez zmian w API; vanilla JS (D-S-6).
- **Uwaga integracyjna:** po wdrożeniu CR-26 serializacja/deserializacja
  obejmuje też parametr `bible` (wymagany w API od CR-26).
- **Testy:** jsdom (serializacja, push/replace, odtwarzanie z URL-a
  wraz z `sel`, `popstate`, CR-24, błędne parametry, „Kopiuj link"
  z fake `navigator.clipboard`: sukces → komunikat, odrzucenie/brak
  API → fallback bez wyjątku), checklist manualny (skopiuj link →
  nowa karta → ten sam wynik/strona/werset; Wstecz/Dalej; przypadek
  HTTP-LAN z fallbackiem), ruff + unit + acceptance, rebuild i smoke live.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0),
  CR-29 (0.13.1), CR-30 (0.14.0) → **0.15.0**; commit `feat(cr-31): ...`.
- **Antytezy:** samo `replaceState` (odrzucone — użytkownik chce
  historii Wstecz/Dalej); `pushState` przy każdym kliku w werset
  (zalewa historię); osobne parametry rozdziału i wersetu (zbędne,
  `sel` wyznacza oba); zmiana URL przy niepotwierdzonych zmianach
  filtrów (sprzeczna z CR-24).

### CR-32 | 2026-12-30 | Porównanie przekładów wers w wers (osobna strona)

*(zgłoszone przez użytkownika 2026-12-30: „I want to store multiple Bibles
editions (available in data/) in a way that will easly allow me to make
a comparions of them. So in example I can select compare Edition1 and
Edition2, than i must select Book and chapter and I see verse to verse
comparition in table"; decyzje z dyskusji: 8 przekładów jako podzbiory
Rdz/Wj 1-2, dokładnie 2 przekłady, tabela bez znaczników różnic,
fizyczny podział na dwie strony z nawigacją, Qdrant jako jedyne
źródło danych)*

- **Status:** przyjęty, do wdrożenia (plan:
  `cr32-verse-comparison.md` poza repo); **nie wdrożony** na życzenie
  użytkownika (2026-12-30).
- **Zależność:** wymaga **CR-26** (osobne kolekcje `bible_<id>`,
  `/api/bibles`, parametr `bible`, pole `bible` w payload).
- **Zachowanie:** w GUI nawigacja **„Szukaj" | „Porównaj"** między
  dwiema stronami. Na stronie porównania użytkownik wybiera
  **dokładnie dwa przekłady**, potem Księgę i rozdział; widzi tabelę
  `Wers | <Przekład 1> | <Przekład 2>` — wiersz na werset, **bez**
  znaczników różnic i word-diff (tylko tekst obok siebie). Werset
  obecny tylko w jednym przekładzie → pusta komórka z placeholderem
  (np. `— brak —`); scalanie po numerze wersu `(book, chapter, verse)`.
- **Dane:** na start **wszystkie 8 modułów z `data/`** (BG1875, Wujek
  1599, Poznańska, Tysiąclecia, Warszawska, Warszawsko-Praska, NBG,
  PUBG), lecz **tylko podzbiory Rdz 1-2 + Wj 1-2** (analogicznie do
  `Polish2018Bible-book1-2-ch1-2.xml`, gitignored): konwersja przez
  `app/convert` (CR-18) → wycięcie podzbioru → load z `--bible=<id>`.
  Pełne moduły ładowane na żądanie.
- **Źródło prawdy / brak nowego silnika:** **wyłącznie Qdrant** —
  istniejący odczyt rozdziału z dwóch kolekcji per przekład i scalanie
  w backendzie. Nie dodajemy SQLite ani nie czytamy plików źródłowych
  w czasie zapytania (drugie źródło prawdy, rozjazd przy przebudowie,
  zależność od plików gitignored).
- **API:** nowy endpoint `GET /api/compare?bible1=&bible2=&book=&chapter=`
  — walidacja obu przekładów (nieznany/brakujący → HTTP 400),
  dwóch rozdziałów i scalenie deterministyczne po numerze wersu:
  `{verse, text1, text2, in1, in2}` (posortowane po `verse`).
- **GUI (podział na strony, decyzja użytkownika):**
  `index.html` + `app.js` (Szukaj, bez zmian logiki) oraz nowe
  `compare.html` + `compare.js` (Porównaj); wspólne `common.js`
  (`fetchJson`, walidacje, render selektów Biblii/Księgi/Rozdziału)
  i `styles.css`. Stały nagłówek z linkami **„Szukaj" | „Porównaj"**
  na obu stronach. URL porównania:
  `compare.html?bible1=…&bible2=…&book=…&chapter=…`; link „Szukaj"
  zachowuje query string z CR-31, więc powrót odtwarza listę wyników
  przez auto-search (re-fetch zaakceptowany jako cena podziału).
  CR-31 dla `index.html` bez zmian; reguły GUI (BUG-1/5/6/7/10)
  bez zmian; konwencja statyki w `app/search/` uzupełniona o nowe pliki.
- **Testy:** unit (scalanie dopasowanie/tylko-w-1/tylko-w-2,
  sortowanie, walidacje 400), acceptance (`GET /api/compare` na
  małych kolekcjach, determinizm, spójność z `/api/chapter`,
  `GET /api/bibles`), jsdom (tabela, placeholdery, odtworzenie z
  URL-a, nawigacja; bez regresji wyszukiwania), checklist manualny,
  ruff + unit + acceptance + rebuild i smoke live.
- **Wersja:** po CR-26 (0.12.0), CR-27 (0.12.1), CR-28 (0.13.0),
  CR-29 (0.13.1), CR-30 (0.14.0), CR-31 (0.15.0) → **0.16.0**;
  commit `feat(cr-32): ...`.
- **Antytezy:** jedno HTML z przełącznikiem widoku (odrzucone przez
  użytkownika na rzecz fizycznego podziału stron; koszt: re-fetch
  stanu wyszukiwania przy powrocie i wyodrębnienie `common.js`);
  osobna baza SQLite / odczyt plików źródłowych (podwójne źródło
  prawdy); scalanie w GUI przez dwa `/api/chapter` (backend waliduje
  i scala, W-S-7); word-diff / znaczniki różnic / 3+ przekłady
  (odrzucone przez użytkownika, YAGNI).

### CR-35 | 2026-12-30 | Złożoność cyklomatyczna ≤ 5

*(zgłoszone przez użytkownika 2026-12-30 po wprowadzeniu pomiaru CC:
próg początkowy 12 = obecne maksimum, cel docelowy 5; decyzja:
refaktoryzację wykonujemy jako osobny CR, nie blokując bieżącej bramki)*

- **Status:** przyjęty, do wdrożenia (plan: `static-metrics-and-cr35.md`
  poza repo); **nie wdrożony** na życzenie użytkownika (2026-12-30).
- **Zależność:** wymaga wprowadzenia pomiaru `C901` (Ruff) i progu 12
  w `pyproject.toml` (bramka zielona na stanie obecnym).
- **Cel:** żadna funkcja w `app/` ani `tests/` nie przekracza złożoności
  cyklomatycznej **5** wg `C901` (McCabe). Zmiana wyłącznie strukturalna
  (wyciągnięcie helperów, uproszczenie warunków) — **bez zmiany zachowania**
  (W-x / Z-x / kontrakt API nietknięte).
- **Zakres (14 funkcji, stan na 2026-12-30):**
  - `app/convert/convert.py:144` `map_books` (11), `:190` `_clean_verses` (12),
    `:251` `_validate_and_group` (6);
  - `app/convert/text.py:55` `clean_text` (11);
  - `app/convert/writer.py:32` `write_bible_xml` (6);
  - `app/load/pipeline.py:108` `run_load` (6);
  - `app/load/xml_parser.py:17` `parse_bible_xml` (7), `:41` `_parse_root` (6);
  - `app/search/api.py:21` `create_app` (12);
  - `app/search/config.py:43` `load_config` (7);
  - `app/search/reference.py:70` `parse_reference` (8);
  - `app/search/service.py:109` `build_filters` (7), `:163` `search` (8);
  - `tests/unit/test_search_api.py:50` atrapa `search` (12).
- **Zmiany konfiguracyjne:** `[tool.ruff.lint.mccabe] max-complexity = 5`
  w `pyproject.toml` oraz asercja `max <= 5` w `tests/unit/test_complexity.py`;
  raport nadal pokazuje maks., średnią, top-5 i liczbę funkcji > 5 (docelowo 0).
- **Testy / bramki:** `ruff check app tests`, unit (w tym `test_complexity.py`),
  acceptance (brak regresji API, CLI, Qdrant), rebuild i smoke live;
  przegląd dialektyczny + refaktoryzacja w osobnym cyklu.
- **Wersja / commit:** po CR-32 (0.16.0) i CR-35 jako osobny krok;
  commit `refactor(cr-35): reduce cyclomatic complexity to 5`.
- **Antytezy:** `noqa: C901` na istniejących funkcjach (zostawiałoby dług techniczny
  widoczny tylko w komentarzach) → odrzucone na rzecz rzeczywistego uproszczenia;
  próg 10 zamiast 5 → odrzucone przez użytkownika jako zbyt łagodny.
