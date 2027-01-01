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
| CR-33 | Zmiana konwencji testów UI na czytelną, wykonywalną specyfikację zachowania | przyjęty, do wdrożenia |

### CR-33 | 2027-01-01 | Zmiana konwencji testów UI na czytelną, wykonywalną specyfikację zachowania

- **Status:** przyjęty, do wdrożenia (2027-01-01). Decyzja narzędziowa:
  **na razie wariant zapasowy node:test + jsdom** (2027-01-01) — Playwright
  (Apache-2.0) pozostaje celem docelowym, ale jego przeglądarki nie działają
  na tym systemie (NixOS blokuje dynamicznie linkowane binarki; wymaga
  włączenia nix-ld przez użytkownika). Konsekwencja wg CR-33: test
  rzeczywistego schowka jest niemożliwy w jsdom — zastąpiony testem
  kontraktu wywołania (atrapa), z zapisem w macierzy pokrycia.
- **Problem:** Obecne testy UI łączą sprawdzanie zachowania aplikacji ze szczegółami implementacji. Wywołują wewnętrzne funkcje, odczytują globalny stan, ręcznie wywołują zdarzenia i używają ustalonych uśpień. Część sprawdzeń dotyczy mechanizmów wewnętrznych zamiast rezultatów widocznych dla użytkownika. Obszerne testy łączą kilka reguł, a moduły pomocnicze zawierają dane i oczekiwania trudne do odczytania bez analizy ich definicji. Zielony test nie zawsze potwierdza zabezpieczenie wymaganego zachowania. Brakuje również formalnego warunku bezpiecznego zastąpienia obecnego zestawu nowym.
- **Rozwiązanie:** Wprowadzić nową konwencję testów UI jako czytelnej, wykonywalnej specyfikacji zachowania aplikacji. Testy mają opisywać zachowanie z perspektywy użytkownika oraz kontraktu HTTP i być zrozumiałe bez znajomości implementacji interfejsu użytkownika (ang. frontend). Zmiana obejmuje granicę testu, strukturę scenariusza, nazewnictwo, dane testowe i sposób weryfikacji, a nie tylko zamianę biblioteki lub składni.

  Nowy zestaw powstaje **równolegle z istniejącym zestawem**. Stare testy pozostają bez zmian i nadal są uruchamiane. Ich usunięcie jest dozwolone dopiero po wykazaniu równoważnego pokrycia zachowań, wspólnym przeglądzie i wyraźnej akceptacji.

  Rekomendowanym narzędziem jest Playwright Test z prawdziwą przeglądarką, prawdziwym interfejsem użytkownika i atrapą odpowiedzi HTTP na granicy sieci. Decyzja o dodaniu nowej zależności jest odrębna od akceptacji konwencji i wymaga osobnego zatwierdzenia. Językiem testów jest JavaScript; TypeScript wymaga osobnej akceptacji (dodatkowy łańcuch budowania). Jeżeli zależność zostanie odrzucona, wariantem zapasowym jest obecny `node:test` z `jsdom` i tym samym kontraktem testowym. Nie należy prowadzić dwóch docelowych architektur równocześnie.

- **Zakres:**
  - **Obejmuje:**
    - nową konwencję pisania i nazywania testów UI;
    - granicę czarnej skrzynki (ang. black box) dla testów UI;
    - strukturę Given/When/Then;
    - deterministyczną atrapę HTTP, konstruktory danych testowych i oczekiwane komunikaty należące do testów;
    - równoległe napisanie nowego zestawu oraz macierz pokrycia starego zestawu;
    - warunki potwierdzenia równoważności i późniejszego usunięcia starych testów;
    - dokumentację uruchamiania obu zestawów w okresie przejściowym.
  - **Nie obejmuje:**
    - zmiany zachowania aplikacji, API ani wyglądu interfejsu użytkownika;
    - zmiany treści SPEC-LOAD i SPEC-SEARCH;
    - przepisywania serwerowych testów `pytest`, które pozostają osobną warstwą;
    - przenoszenia logiki wyszukiwania lub grupowania do testów UI;
    - dodania nowej zależności bez osobnej akceptacji;
    - usuwania starych testów przed spełnieniem warunków migracji;
    - commitów i wypychania zmian bez wyraźnego pozwolenia.

- **Wymagania dotyczące czytelności testów:**
  1. **Jeden test sprawdza jedną regułę zachowania.** Niezależne reguły nie mogą być ukrywane w jednym obszernym scenariuszu. Duże testy CR-23 i CR-31 należy podzielić.
  2. **Nazwa testu opisuje wyłącznie obserwowalne zachowanie.** Nie umieszcza się w niej prefiksu z identyfikatorem. Znany identyfikator W/Z/D/UC, CR, BUG albo dotychczasowej nazwy regresji można zachować w komentarzu bezpośrednio nad testem. Nie wolno wymyślać nowych identyfikatorów. Nazwy testów i komentarze pozostają po angielsku.
  3. **Test ma trzy oznaczone części: przygotowanie (ang. Given), działanie (ang. When) i oczekiwany skutek (ang. Then).**
     - `Given` zawiera dane, atrapę HTTP, otwarcie strony i osiągnięcie stanu początkowego. Sprawdzenia w tej części potwierdzają wyłącznie warunek wstępny.
     - `When` zawiera jedną czynność użytkownika, której dotyczy test.
     - `Then` zawiera skutki obserwowalne w interfejsie, adresie URL, żądaniach HTTP lub schowku.
     - Potrzeba drugiego niezależnego `When` jest sygnałem do podziału testu.
     - Nie wprowadza się Cucumbera, Gherkina ani funkcji `given()`, `when()` i `then()` wyłącznie dla uzyskania składni.
     - `test.step` stosuje się tylko w długim scenariuszu, gdy poprawia raport lub czytelność. Krok opisuje czynność użytkownika, nie wewnętrzną funkcję aplikacji.
  4. **Dane testowe mają nazwane pola.** Nie stosuje się nieopisanych argumentów pozycyjnych ani końcowych wartości logicznych, których znaczenia nie da się odczytać bez definicji funkcji.
  5. **Konstruktory danych i oczekiwane komunikaty należą do testów.** Test nie importuje produkcyjnych stałych ani produkcyjnych konstruktorów odpowiedzi jako własnych oczekiwań, ponieważ potwierdzałby wtedy samego siebie.
  6. **Każdy test otrzymuje świeże dane.** Konstruktor zwraca nowy obiekt. Test nie usuwa pól ze współdzielonego obiektu ani nie zależy od mutacji wykonanych przez inny test.
  7. **Asercje wyrażają znaczenie**, na przykład `toBeVisible`, `toHaveText`, `toHaveCount`, `toBeDisabled`, zamiast porównywania pośrednich wartości logicznych.
  8. **Dokładny tekst jest sprawdzany tam, gdzie tekst jest wymaganiem.** Dotyczy to zwłaszcza polskiej odmiany liczników, komunikatów i podpowiedzi (ang. tooltip).
  9. **Lokalizatory opierają się na roli i dostępnej nazwie**, jeśli obecny HTML na to pozwala. Selektory CSS pozostają w warstwie `App`, a nie są rozproszone po testach. Test nie zawiera `getElementById` ani długich selektorów. Jeżeli dostępna nazwa lub rola wymaga doprecyzowania, dozwolone są dodatki atrybutów dostępności (ARIA/role) w HTML — bez zmiany zachowania, wyglądu i API.
  10. **Pliki grupuje się według funkcjonalności i klasy scenariusza**
      (happy-path / alternative-path) w ramach katalogu funkcjonalności
      (`search/`, `compare/`); w obrębie pliku testy porządkuje się według
      reguł ze specyfikacji. Granica klas: happy-path = przebieg zgodny
      z intencją użytkownika; alternative-path = odchylenia od tego
      przebiegu: stany puste (no_matches, pusty rozdział), błędne wejścia
      (400, invalid_ref), awarie i ponowienia, odpowiedzi opóźnione lub
      poza kolejnością, fallbacki (schowek). Identyfikatory CR i BUG
      mogą pozostać w komentarzach jako ślad historyczny.
  11. **Przypadki tablicowe mają nazwane wiersze.** Stosuje się je między innymi dla odmiany liczników, aby każdy przypadek był czytelny w raporcie.
  12. **Odrębne warunki brzegowe mają odrębne testy.** Przykładowo odrzucenie zapisu do schowka i brak Clipboard API nie mogą być ukryte w jednym scenariuszu.
  13. **Duplikatów nie scala się automatycznie.** BUG-3 z CR-12 oraz BUG-5 z CR-12 można połączyć dopiero po potwierdzeniu, że opisują tę samą regułę ze specyfikacją. Wspólny test zachowuje oba identyfikatory w komentarzu.
  14. **Nie stosuje się migawek całego DOM.** Migawka jest dopuszczalna tylko w osobnym teście układu graficznego. Klasy CSS sprawdza się wyłącznie wtedy, gdy są jawnym kontraktem stylu lub stanu.
  15. Kod, identyfikatory, komentarze i nazwy testów pozostają po angielsku. Oczekiwane teksty widoczne w interfejsie pozostają po polsku.
  16. Dane testowe i teksty pomocnicze przestrzegają CR-35 (słownictwo neutralne, bez słów związanych z Biblią/wiarą).

- **Wymagania dotyczące granicy czarnej skrzynki:**
  1. Test wykonuje czynności dostępne dla użytkownika: otwiera stronę lub adres, wypełnia pola, klika kontrolki, przechodzi między stronami i korzysta z przycisków Wstecz oraz Dalej.
  2. Test może obserwować wyłącznie:
     - widoczny interfejs użytkownika;
     - adres URL i rzeczywiste działanie historii przeglądarki;
     - żądania HTTP oraz ich parametry;
     - schowek systemowy, gdy test dotyczy kopiowania.
  3. Test nie może:
     - importować ani wywoływać kodu produkcyjnego;
     - wywoływać funkcji globalnych, takich jak `renderChapter`, `handleSearchResponse`, `ensureChapter` lub `showStatus`;
     - czytać `window.state`, prywatnych pól, liczników wywołań lub `gui.calls`;
     - zmieniać przez JavaScript kontrolek oznaczonych jako `disabled`, skoro użytkownik nie może ich zmienić;
     - wstrzykiwać sztucznego DOM, jeżeli taki stan nie może powstać przez interfejs lub odpowiedź API;
     - używać ustalonego `setTimeout` do synchronizacji;
     - sprawdzać `history.length` zamiast rzeczywistego zachowania przycisku Wstecz;
     - sprawdzać szczegółów implementacji, które nie są wymaganiem specyfikacji.
  4. Parametry HTTP porównuje się jako sparsowany obiekt, na przykład przez `URL.searchParams`, a nie przez `url.includes(...)`. Porównanie nie może zależeć od kolejności parametrów ani kodowania spacji.
  5. Odpowiedzi opóźnione i przychodzące poza kolejnością są jawnie sterowane przez atrapę HTTP. Nie buduje się własnego systemu czekania ani nie przenosi uśpień do testów.
  6. Nieobsłużone żądanie API przerywa test podczas sprzątania przystawki (ang. fixture). Test „nic nie zostało wysłane” nie może opierać się na zgadywaniu czasu oczekiwania. Jeżeli aplikacja wprowadzi odkładanie wywołania (ang. debounce), atrapa musi otrzymać jawne okno obserwacji.
  7. Przed migracją należy potwierdzić w repozytorium rzeczywiste punkty końcowe (ang. endpoints) i schematy odpowiedzi, w tym endpoint listy przekładów. Nie wolno bez sprawdzenia przenosić założeń ze starych modułów pomocniczych.

- **Wymagania dotyczące warstwy wsparcia:**
  1. Warstwa wsparcia ma być mała i mieć rozdzielone odpowiedzialności:
     - `App`: czynności użytkownika i obserwowalne lokalizatory;
     - `ApiStub`: trasy HTTP, dziennik żądań i odpowiedzi opóźnione;
     - `Clipboard`: dostęp do schowka oraz jego awarie;
     - konstruktory danych: deterministyczne odpowiedzi API;
     - oczekiwane komunikaty: teksty należące do testów.
  2. Nie tworzy się uniwersalnego obiektu typu `gui`, który robi wszystko, ani drugiego wszechobecnego modułu pomocniczego.
  3. Nie tworzy się własnych asercji dla każdej drobnostki ani własnego frameworka czekania.
  4. `ApiStub` udostępnia kolejne odpowiedzi, odpowiedzi wyliczane z bieżącego żądania, dziennik żądań, jawne wstrzymywanie odpowiedzi i czekanie na zdarzenia sieciowe.
  5. `openResult(2)` oznacza drugi wynik widoczny dla użytkownika, nie drugi element wewnętrznej tablicy.
  6. Wspólne konstruktory rozdziałów i fragmentów mogą skracać przygotowanie, ale nie mogą ukrywać danych istotnych dla sprawdzanej reguły.

- **Przykład testu w nowej konwencji:** Poniższy wzorzec zakłada docelowe przystawki `app` i `api` oraz konstruktory danych należące do testów. Ilustruje konwencję i nie przesądza wyboru narzędzia. Zakłada również, że `result--selected` jest jawnym kontraktem stanu zaznaczenia. Jeżeli interfejs udostępnia semantyczny atrybut zaznaczenia, należy użyć go zamiast klasy CSS.

  ```ts
  import { test, expect } from "../support/test";
  import { ok } from "../support/http-api";
  import {
    exodusChapter,
    exodusFragment,
    genesisChapter,
    genesisFragment,
    searchResponse,
  } from "../support/data";

  // Spec: UC-S-1 / Z-S-5
  test(
    "result click moves selection and preserves the list",
    async ({ app, api }) => {
      // Given two search results and the first chapter open
      api.onSearch(
        ok(
          searchResponse({
            fragments: [genesisFragment(), exodusFragment()],
          })
        )
      );
      api.onChapter((request) =>
        ok(request.query.book === "1" ? genesisChapter() : exodusChapter())
      );

      await app.open();
      await app.searchFor("deszcz");

      await expect(app.results).toHaveCount(2);
      await expect(app.result(1)).toHaveClass(/result--selected/);
      await expect(app.chapterTitle).toContainText("Rodzaju");

      // When the user opens the second result
      await app.openResult(2);

      // Then the second chapter opens, selection moves and the list remains
      await expect(app.chapterTitle).toContainText("Wyjścia");
      await expect(app.result(2)).toHaveClass(/result--selected/);
      await expect(app.result(1)).not.toHaveClass(/result--selected/);
      await expect(app.results).toHaveCount(2);
    }
  );
  ```

  W tym przykładzie `Given` przygotowuje odpowiedzi HTTP i potwierdza stan początkowy. `When` zawiera wyłącznie kliknięcie drugiego wyniku przez `app.openResult(2)`. `Then` sprawdza skutki widoczne dla użytkownika. Test nie importuje kodu produkcyjnego, nie odczytuje `window.state` i nie używa uśpień. Identyfikatory reguł znajdują się w komentarzu nad testem, a nazwa testu opisuje wyłącznie zachowanie.

- **Równoległa migracja i warunek usunięcia starych testów:**
  1. Przed przepisywaniem sporządza się spis wszystkich obecnych przypadków testowych.
  2. Dla każdego przypadku prowadzi się macierz pokrycia zawierającą co najmniej:
     - identyfikator reguły albo dotychczasową nazwę regresji;
     - nazwę starego testu;
     - nazwę nowego testu lub testów;
     - obserwowalne zachowanie i odpowiadające mu sprawdzenia;
     - status: do przepisania, w trakcie, pokryte, potwierdzone albo świadomie wyłączone z uzasadnieniem.
  3. Struktura katalogów: `tests/e2e/search/` oraz `tests/e2e/compare/`;
      w każdym pliki `happy-path.test.js` i `alternative-path.test.js`
      (maksymalnie 3 pliki na funkcjonalność; trzeci powstaje tylko, gdy
      któryś przekroczy ~600 linii). Wspólna warstwa wsparcia w
      `tests/e2e/support/`.
  4. Najpierw pionowy wycinek: w `search/happy-path.test.js` scenariusz
      „wyszukaj → wyniki → klik → rozdział", w
      `search/alternative-path.test.js` awaria z ponowieniem i odpowiedź
      poza kolejnością. Dalsze testy dołączają do tych plików według
      macierzy pokrycia.
  5. W okresie przejściowym oba zestawy mają oddzielne komendy uruchamiania i są uruchamiane równolegle. Stary zestaw nie jest osłabiany ani wyłączany.
  6. Nowy test jest gotowy tylko wtedy, gdy spełnia wymagania czytelności, jest izolowany i został sprawdzony przez celowe zepsucie zachowania. Test musi wtedy faktycznie upaść, a zmiana celowo wprowadzona do kodu musi zostać później cofnięta.
  7. Scenariusze asynchroniczne uruchamia się wielokrotnie, na przykład przez 20 powtórzeń, aby wykryć wyścigi (ang. race conditions).
  8. Każde zachowanie ze starego zestawu musi mieć wskazany nowy test. Sprawdzenie dotyczące wyłącznie szczegółu implementacji może zostać pominięte tylko po jawnym uzasadnieniu i osobnej akceptacji. Nie wolno cicho porzucać przypadków.
  9. Zielone wyniki obu zestawów ani procent pokrycia kodu nie wystarczają do potwierdzenia równoważności.
  10. Dopiero po kompletnej macierzy, wspólnym przeglądzie i wyraźnej akceptacji wolno usunąć stare testy. Usunięcie stanowi osobny krok, a po nim usuwa się wyłącznie nieużywane elementy starych modułów pomocniczych.

- **Szczególne zasady dla obecnych przypadków:**
  - BUG-1 i kliknięcie wyniku wykonuje się przez rzeczywiste kliknięcia. Ponawianie porównuje pełny adres żądania błędnego i ponowionego.
  - Test odpowiedzi opóźnionej używa trzech różnych rozdziałów, aby jednoznacznie pokazać, że nowsza odpowiedź została wyświetlona przed starszą. Jeżeli interfejs blokuje kolejne kliknięcie, nowsze żądanie wywołuje się przez nowe wyszukiwanie, a nie przez funkcję wewnętrzną.
  - `no_matches` i `invalid_ref` pochodzą z atrapy HTTP. Dla `chapter_view` zachowuje się podświetlenie; klasę układu przenosi się do osobnego testu wizualnego albo pomija, jeżeli układ nie jest kontraktem.
  - Przypadek uszkodzonych danych przepisuje się na uszkodzoną odpowiedź API. Jeżeli taki stan nie może powstać przez API lub interfejs, migrację tego przypadku zatrzymuje się do osobnej decyzji. Nie wstrzykuje się sztucznego DOM.
  - CR-17 pozostaje osobnym testem. Zamiast `window.state.totalPages` sprawdza się tekst stronicowania i parametry kolejnego żądania.
  - ISSUE-2 otrzymuje nazwane przypadki tablicowe. ISSUE-8 pozostaje osobną regułą: sukces usuwa stary błąd.
  - BUG-10 sprawdza tylko wyświetlanie grup. Grupowanie po stronie serwera należy do testów serwerowych.
  - CR-23 dzieli się na tryb domyślny, przełączenie, widoczność opcji i potwierdzone żądanie. CR-31 dzieli się na adres wyszukiwania, stronicowanie, zastępowanie zaznaczenia, otwarcie odnośnika, błędne parametry, `popstate`, kopiowanie i niepotwierdzone zmiany.
  - Historię sprawdza się rzeczywistym przyciskiem Wstecz. Niepotwierdzone zmiany sprawdza się przez adres URL oraz liczbę żądań przed potwierdzeniem i po nim.
  - Sukces kopiowania używa rzeczywistego schowka z uprawnieniem przeglądarki. Odrzucenie zapisu i brak Clipboard API pozostają osobnymi testami.

- **Wpływ na specyfikację (propozycja docelowa v0.9.0):**
  - SPEC-LOAD i SPEC-SEARCH pozostają bez zmian.
  - Wersja aplikacji bez zmian (zmiana wyłącznie deweloperska; nowe zależności wyłącznie dev).
  - Zmianie ulega sposób pisania, organizowania i uruchamiania testów UI oraz dokumentacja tego procesu.
  - Nie zmienia się publiczne API ani zachowanie aplikacji.
  - Jeżeli podczas migracji okaże się, że wymagane zachowanie nie da się wyrazić jako czarną skrzynkę, powstaje osobne zgłoszenie BUG albo CR. Niniejszy CR nie służy do cichej zmiany wymagań lub kodu produkcyjnego.

- **Uzasadnienie:** Obecna konwencja łączy sprawdzanie zachowania ze szczegółami implementacji, co utrudnia czytanie testów i bezpieczne zmiany kodu. Przeniesienie punktu obserwacji na interfejs użytkownika i HTTP pozwala testom opisywać wymagania niezależnie od implementacji. Równoległa migracja z macierzą pokrycia ogranicza ryzyko utraty zabezpieczeń. Sprawdzenie przez celowe zepsucie zachowania weryfikuje, czy test rzeczywiście wykrywa regresję. Przeniesienie identyfikatorów do komentarzy skraca nazwy testów bez utraty powiązania ze specyfikacją.

- **Ryzyko:**
  - Playwright jest wolniejszy od `jsdom` i wymaga nowej zależności. Ryzyko ogranicza osobna decyzja narzędziowa oraz wariant zapasowy.
  - Warstwa wsparcia może rozrosnąć się do kolejnego frameworka. Ograniczają to małe kontrakty, rozdzielone odpowiedzialności i zakaz budowania własnego systemu czekania.
  - Nowe testy mogą wyglądać poprawnie, ale przeoczyć część starych sprawdzeń. Ograniczają to macierz pokrycia, celowe zepsucie zachowania i obowiązkowa akceptacja przed usunięciem starego zestawu.
  - Utrzymywanie dwóch zestawów zwiększa koszt okresu przejściowego. Ogranicza go migracja małymi grupami, bez jednoczesnego przepisywania całości.
  - Scalanie duplikatów może usunąć ślad historyczny albo połączyć różne reguły. Wymagane jest potwierdzenie wspólnej reguły i zachowanie wszystkich identyfikatorów w komentarzu.
  - Usunięcie identyfikatorów z nazw testów może utrudnić wyszukiwanie powiązań ze specyfikacją. Ograniczają to jednolity komentarz nad testem oraz macierz pokrycia.
  - Niektóre obecne przypadki mogą być niemożliwe do odtworzenia jako czarna skrzynka. Wymagają jawnej decyzji, a nie obejścia przez sztuczny DOM lub dostęp do stanu wewnętrznego.

- **Kryteria akceptacji:**
  - Decyzja narzędziowa jest odnotowana, a nowa zależność nie jest dodana bez osobnej akceptacji.
  - Nowy zestaw działa równolegle ze starym, a stary zestaw pozostaje niezmieniony i uruchamiany.
  - Macierz pokrycia obejmuje wszystkie stare przypadki i nie zawiera przypadków bez statusu lub uzasadnienia.
  - Nazwy nowych testów opisują zachowanie bez prefiksów identyfikatorów, a powiązania ze specyfikacją są zachowane w komentarzach lub macierzy pokrycia.
  - Wszystkie nowe testy spełniają wymagania czytelności, granicy czarnej skrzynki, izolacji i determinizmu.
  - Każdy nowy test przechodzi sprawdzenie przez celowe zepsucie zachowania, a scenariusze asynchroniczne przechodzą wielokrotne uruchomienie.
  - Przed usunięciem starych testów wspólny przegląd potwierdza pokrycie wszystkich wymaganych zachowań i kończy się wyraźną akceptacją.
  - Stare testy i nieużywane moduły pomocnicze są usuwane dopiero po tej akceptacji, jako osobny krok.
  - Testy serwerowe `pytest` oraz zachowanie aplikacji pozostają bez zmian.
