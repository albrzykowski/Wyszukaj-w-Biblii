# SPECYFIKACJA FUNKCJONALNOŚCI: WYSZUKIWANIE (SPEC-SEARCH)

System: Wyszukiwarka Biblijna
Wersja: 0.4 (zakres: wyłącznie wyszukiwanie i interfejs; ładowanie
korpusu patrz SPEC-LOAD)
Uzależnienia: kolekcja `bible_snp` zbudowana przez SPEC-LOAD (wraz
z CR-1: pole `text_ascii`, indeks `bm25_ascii`; normalizację
rejestru liter w tokenach indeksów słownych zapewnia tokenizator
fastembed, potwierdzone testem i zapisane w DECISIONS.md jako
ADR-11).

## 1. CEL FUNKCJONALNOŚCI

Funkcjonalność znajduje wersety Biblii dwoma sposobami dopasowania
zapytania: po sensie (wektory) i po słowach (indeksy słowne BM25);
tryb „oba" uruchamia oba sposoby naraz (domyślny); w trybach
„sens" i „oba" wyniki przechodzą dodatkowo ponowne porządkowanie
(W-S-6). Poza tym system ma trzecią ścieżkę wejścia,
która nie jest dopasowaniem: rozpoznanie odniesienia (np. „J 3,16")
i otwarcie rozdziału bez listy wyników (wówczas widok
jednokolumnowy - rozdział na pełnej szerokości, W-S-9). Wyniki
pokazuje w dwóch
kolumnach: lista wyników z lewej, rozdział z prawej; klik na wynik
podświetla werset w rozdziale bez opuszczania listy. Wyniki
porcjujemy w strony po 25 trafień; użytkownik przechodzi między
stronami przyciskami, a każda strona to osobne żądanie do serwera.
Licznik pokazuje liczbę wszystkich trafień (W-S-13). Wzorzec
wyglądu i interakcji: plik
`docs/szablon-gui-wyszukiwarki-html.html` (patrz D-S-6).

## 2. SŁOWNIK POJĘĆ

- **Zapytanie** - tekst wpisany w pole wyszukiwania wraz
  z ustawieniami: trybem dopasowania i filtrami.
- **Odniesienie** - wskazanie miejsca w Biblii: skrót księgi,
  rozdział i ewentualnie werset, np. „J 3,16", „Rdz 1".
- **Tryb dopasowania** - sposób porównywania zapytania z tekstem:
  - **sens** - po znaczeniu (wektor gęsty),
  - **słowa** - po słowach (indeksy słowne BM25),
  - **oba** - jednocześnie sens i słowa (domyślny).
- **Trafienie** - werset pasujący do zapytania; w tekście wyniku
  trafienia słowne podkreślamy.
- **Fragment** - grupa trafień z jednego rozdziału, pokazywana
  jako jedna pozycja listy z liczbą trafień (np. „Rdz 1 ·
  5 trafień").
- **Strona wyników** - jedna porcja listy trafień (25 trafień;
  wartość z pliku konfiguracyjnego, patrz D-S-10); użytkownik
  przechodzi między stronami przyciskami, każda strona to osobne
  żądanie do serwera (patrz W-S-13).
- **Plakietka** - mała kolorowa nalepka przy wyniku z trybem
  trafienia: „oba", „sens" albo „słowa"; mówi użytkownikowi,
  dlaczego wynik się znalazł.
- **Podkreślenia** - oznaczenie dopasowanych słów w tekście
  wyniku, dwoma stylami: pełne - dopasowanie dokładne; kropkowane
  - dopasowanie po uproszczeniu ASCII (mniej pewne; patrz W-S-8).
- **Przycisk filtra** - zaokrąglony przycisk w pasku filtrów,
  pokazujący bieżący stan filtra (np. „Testament: oba ▾");
  kliknięcie otwiera wybór wartości.
- **Normalizacja zapytania** - uproszczenie zapytania przed
  porównaniem: małe litery, ewentualnie zamiana ogonków na litery
  podstawowe; spójna z normalizacją przy budowie indeksów
  (SPEC-LOAD, CR-1; tokenizator fastembed, ADR-11).
- **Lemat** (ang. lemma; forma podstawowa wyrazu) - słownikowa
  forma wyrazu, do której lematyzacja sprowadza wszystkie jego
  odmiany: „pustyni" -> „pustynia", „światłości" -> „światłość".
  Działa na formie gramatycznej słowa (i nie dotyka ogonków:
  lemat „światłość" ma nadal polskie znaki). Pole `text_lemma`
  powstaje z lematów wersetu (SPEC-LOAD, W-4); zapytanie
  w `bm25_lemma` znajduje wszystkie odmiany słowa („pustyni"
  i „pustynię" przy zapytaniu „pustynia").
- **Uproszczenie ASCII** (ang. ASCII folding) - zamiana polskich
  znaków (ą, ć, ę, ł, ń, ó, ś, ź, ż) na litery podstawowe;
  dotyczy zapisu znaków, nie formy słowa (od tego jest lemat:
  forma podstawowa wyrazu). Pole `text_ascii` powstaje przez
  uproszczenie ASCII (SPEC-LOAD, CR-1); zapytanie na
  `bm25_ascii` również je stosuje (D-S-5).
- **Scalanie rankingów** (ang. fusion) - połączenie list trafień
  z różnych indeksów w jedną listę; używamy metody RRF
  (ang. Reciprocal Rank Fusion, łączenie rang odwrotnych), liczone
  przez Qdrant.
- **Ponowne porządkowanie** (ang. reranking) - drugi przebieg
  oceny: model porównuje parę zapytanie-werset i wylicza nową
  kolejność trafień.
- **Baza testowa** - mała baza do testów: dwie pierwsze księgi
  Biblii, po dwa rozdziały (Rdz 1-2, Wj 1-2), plik
  `data/Polish2018Bible-book1-2-ch1-2.xml`; na niej sprawdzamy
  kryteria akceptacji i przypadki wzorcowe, dopóki nie ma pełnego
  korpusu.

## 3. ZASADY NADRZĘDNE

- **Z-S-1.** Wyszukiwanie tylko odczytuje bazę; nie zmienia żadnych
  danych. Wyszukiwanie wykonuje wyłącznie operacje odczytu Qdrant
  (`search`, `count`, `retrieve`); kod wyszukiwania nie zawiera
  żadnych operacji zapisu - pilnuje tego test automatyczny.
- **Z-S-3.** Każdy wynik pokazuje powód trafienia: plakietka trybu
  i podkreślone słowa.
- **Z-S-4.** Wektory zapytania liczy ten sam model i wersja co
  wektory korpusu przy ładowaniu (SPEC-LOAD, D-6); inny model
  psuje wyniki wyszukiwania po sensie.
- **Z-S-5.** Stan interfejsu jest zawsze widoczny i pozostaje
  zachowany po każdej czynności. Stan to: treść zapytania
  w polu, aktywny tryb dopasowania, stan filtrów, bieżący numer
  strony wyników, zaznaczony wynik i pozycja przewinięcia listy.
  Zachowany znaczy: klik na wynik nie czyści nic z powyższego;
  powrót z rozdziału przywraca listę w tym samym miejscu; zmiana
  filtra nie czyści zapytania; przy błędzie poprzednie wyniki
  zostają (W-S-12). Zmiana strony wyników (W-S-13) zastępuje
  treść listy nową porcją, ale zapytanie, tryb, filtry i rozdział
  po prawej zostają; powrót na stronę przywraca jej porcję,
  zaznaczenie (jeśli wybrany wynik jest na tej stronie) i pozycję
  przewinięcia.
- **Z-S-6.** Domyślny tryb dopasowania: oba.
- **Z-S-7.** Rozpoznanie odniesienia jest algorytmiczne i pewne
  (deterministyczne, bez modeli językowych); gdy odniesienia
  nie uda się rozpoznać, zapytanie trafia do wyszukiwania.
  Frontend nie potrzebuje żadnych danych ksiąg: rozpoznanie
  wykonuje backend w ramach punktu `search` (W-S-2), a odpowiedź
  mówi, czym zapytanie okazało się.

## 4. WYMAGANIA

### 4.1. Wyszukiwanie

Przepływ danych (krok po kroku):

1. Zapytanie użytkownika -> rozpoznanie typu i normalizacja
   (W-S-2, W-S-3).
2. Zapytanie przetworzone -> wektor gęsty i tokeny BM25 (W-S-4).
3. Wektory zapytania -> Qdrant -> lista trafień z ocenami,
   scalona metodą RRF w trybach, które odpytują więcej niż
   jedną przestrzeń („słowa", „oba"); w trybie „sens" pojedyncza
   lista z `dense`, bez scalania (W-S-5).
4. Surowa lista trafień -> ponowne porządkowanie -> kolejność
   końcowa (W-S-6): w trybach „sens" i „oba" model porównuje
   parę zapytanie-werset dla pierwszych 25 trafień - czyli całej
   pierwszej strony wyników (inwariant RERANK_TOP_K =
   RESULTS_PER_PAGE, D-S-10) - i przestawia czoło listy wg
   rzeczywistego podobieństwa sensownego; trafienia poniżej
   pozostają w kolejności po ocenach z W-S-5. W trybie „słowa"
   krok jest pomijany - kolejność zostaje po ocenach BM25
   (W-S-5).
5. Kolejność końcowa -> grupowanie w fragmenty -> lista wyników
   z plakietkami, podkreśleniami i legendą kontekstową (W-S-7,
   W-S-8).
6. Lista wyników -> interfejs: dwie kolumny, wyniki + rozdział
   (W-S-9); strony po 25 trafień, każda strona osobne żądanie
   (W-S-13).

---

**W-S-1. Wejście i tryby dopasowania**

- Treść: pole wyszukiwania w interfejsie (szablon: D-S-6).
- Tryby dopasowania: sens / słowa / oba; przełącznik w nagłówku;
  domyślnie: oba (Z-S-6); zmiana trybu wysyła zapytanie na nowo
  (tryb jest częścią zapytania, tak jak filtry - patrz W-S-5)
  i wraca do pierwszej strony wyników (W-S-13).
- Filtry: testament (Stary / Nowy / oba), księga (jedna albo
  wszystkie); przyciski filtrów w pasku filtrów.
- Licznik wyników: liczba wersetów i liczba fragmentów - liczba
  WSZYSTKICH trafień, nie tylko bieżącej strony (patrz W-S-13).

---

**W-S-2. Rozpoznanie odniesienia w zapytaniu**

- Czynność: algorytm deterministyczny (bez modeli językowych,
  Z-S-7), krok po kroku:
  1. Podziel zapytanie na części: rozdziel po odstępach
     i przecinkach; usuń kropki po liczbach.
  2. Spróbuj dopasować prefiks złożony z jednego, dwóch albo
     trzech pierwszych części do tabeli ksiąg (SPEC-LOAD, D-4);
     porównanie po normalizacji ASCII i małych literach, żeby
     „Rodzaju", „rodzaju" i „rdz" działały tak samo
     (np. „1 J 3" dopasuje dwuczęściową nazwę księgi).
  3. Jeśli księgę rozpoznano i następna część jest liczbą
     1-999 (zgodnie z wyrażeniem regularnym), to jest rozdział;
     jeśli po niej stoi kolejna liczba (po przecinku albo
     spacji), to werset.
  4. Jeśli kroki 2-3 się powiodły: to odniesienie - system
     otwiera rozdział z podświetlonym wersem (jeśli podano),
     bez listy wyników. W każdym innym przypadku zapytanie
     trafia do wyszukiwania.
  5. Jeśli księgę rozpoznano, ale miejsce nie istnieje:
     rozdział przekracza liczbę rozdziałów księgi (liczba
     rozdziałów z tabeli ksiąg; np. „Rdz 200,1" - Księga Rodzaju
     ma 50 rozdziałów): komunikat, że nie ma takiego miejsca
     w tej księdze, wraz z podpowiedzią; bez listy wyników
     (status odpowiedzi: „invalid_ref", D-S-1).
     Werset przekracza liczbę wersetów rozdziału (np. „Rdz 1,999"):
     rozdział otwarty BEZ podświetlenia + krótki komunikat, że
     w tym rozdziale nie ma takiego wersetu (liczba wersetów
     jest znana po pobraniu rozdziału - bez dodatkowych danych;
     komunikat w polu `notice` odpowiedzi, D-S-1).
     Im jaśniejsza intencja użytkownika, tym precyzyjniejsza
     odpowiedź: księga rozpoznana -> komunikat; księga
     nierozpoznana -> zwykłe wyszukiwanie (krok 4).
- Składnię odniesienia (po normalizacji ASCII i małych literach)
  opisuje wyrażenie regularne:
  `^([a-z0-9]+(?: [a-z0-9]+){0,2}) (\d{1,3})(?:[, ]+(\d{1,3}))?$`
  - grupa 1: nazwa albo skrót księgi (1-3 słowa; dopiero potem
    sprawdzany z tabelą ksiąg),
  - grupa 2: rozdział (1-3 cyfry),
  - grupa 3 (nieobowiązkowa): werset.
- Wykonanie: backend, w ramach punktu `search` - bez osobnego
  punktu końcowego. Odpowiedź `search` mówi typem, czym zapytanie
  okazało się: odniesienie -> dane rozdziału (ten sam format co
  `chapter`), w każdym innym razie -> lista trafień (D-S-1).
  Tabela ksiąg stoi na backendzie (SPEC-LOAD, D-4); frontend
  nie ma własnej kopii (zasada DRY).
- Cel: kto wpisuje miejsce z pamięci, dostaje je w jednym kroku;
  algorytm jest szybki i nie woła modelu dla każdego zapytania.

---

**W-S-3. Normalizacja zapytania (asymetria ogonkowa, wg CR-1)**

- Czynność: zamiana na małe litery; potem decyzja o trybie
  trafień, podejmowana dla CAŁEGO zapytania (patrz uwaga
  na zapytania mieszane na końcu):

| Zapytanie | Zachowanie systemu |
|---|---|
| z ogonkami (np. „łaska", „światłość") | trafienia dokładne: `bm25_raw` i `bm25_lemma`; zapas z `bm25_ascii` tylko przy małej liczbie trafień (próg: patrz W-S-5) |
| bez ogonków (np. „laska", „swiatlosc") | zapytanie po uproszczeniu ASCII (tu: bez zmian, bo nie ma czego zamieniać; uproszczenie działa zawsze, ale dla zapytania bez ogonków jest puste) i trafienia szerokie: dokładne plus `bm25_ascii` |

- Spójność normalizacji: o małe litery w tokenach BM25 dba ten sam
  tokenizator (fastembed) po obu stronach - i przy budowie
  indeksów (SPEC-LOAD), i przy tokenizacji zapytania; spójność
  zapewnia wspólne narzędzie, potwierdzone testem (DECISIONS.md,
  ADR-11). Polskie ogonki (zamiana na litery podstawowe) obsługuje
  jedna funkcja w kodzie (zasada DRY, patrz D-S-5), używana
  i przy budowie pola `text_ascii` (SPEC-LOAD, CR-1), i przy
  zapytaniach na `bm25_ascii`, i przy rozpoznawaniu odniesień
  (W-S-2).
- Po co łączyć `bm25_ascii` z trafieniami dokładnymi, skoro
  indeks ASCII i tak zawiera oba słowa („łaska" po uproszczeniu
  i „laska")? Bo są dwa różne zdarzenia: słowo „laska" występuje
  w tekście DOSŁOWNIE (pewne trafienie) i słowo „łaska" trafia
  dopiero po uproszczeniu (trafienie mniej pewne). Przy łączeniu
  obu list źródło każdego trafienia jest zapamiętane i widoczne
  w plakietce oraz podkreśleniach; jedna lista z samego
  `bm25_ascii` tego rozróżnienia by nie dała.
- Uzasadnienie: ogonek to sygnał precyzji od użytkownika
  (kolizje typu „łaska"/„laska" są akceptowane).
- Zapytania mieszane (jedno słowo z ogonkiem, drugie bez, np.
  „łaska i pokoj"): decyzja dotyczy całego zapytania - jeden
  ogonek czyni zapytanie precyzyjnym. „Pokoj" nie złapie
  „pokój" przez ASCII w pierwszym przebiegu; jeśli trafień
  dokładnych będzie mało, włączy się zapas z W-S-5. Ograniczenie
  znane i zaakceptowane (KISS); ocena po testach na użytkownikach.
- Operatory języka zapytań (AND, OR, NOT, nawiasy) w treści
  zapytania NIE są obsługiwane: zapytanie to fraza - ciąg słów
  bez znaczenia logicznego. To celowa decyzja (KISS, YAGNI),
  nie przeoczenie:
  - NOT jest niewyrażalny w trybie „sens": wektor zapytania
    nie zna pojęcia negacji. Operator mający znaczenie tylko
    w części trybów zmieniałby model: ten sam zapis znaczyłby
    co innego w „słowa", co innego w „sens" - a tryb ma zmieniać
    wyłącznie sposób dopasowania, nie język zapytania.
  - Koniunkcja zachodzi w BM25 niejawnie: werset zawierający
    oba słowa dostaje ocenę wyższą niż werset z jednym; AND
    jako operator nie dodaje nic, czego nie daje ranking.
    Symetrycznie OR zachodzi w BM25 jako MIĘKKI: na liście
    trafiają się także wersety z jednym tylko słowem - zwykła
    fraza „Bóg Jezus" daje w praktyce efekt zbliżony do „Bóg OR
    Jezus", bez twardej gwarancji kompletności listy. Twarda
    gwarancja (wszystkie wersety z pierwszym LUB drugim
    słowem) wymagałaby strukturalnego filtra tekstowego,
    nie operatora w treści - patrz furtka CR poniżej.
  - Pułapka cichego działania: bez obsługi operatorów
    „światłość AND bób NOT
    łaska" trafia do indeksów jako pięć zwykłych tokenów -
    „and" i „not" stają się bezsensownymi słowami zapytania,
    a „łaska" działa PRZECIWNIE do intencji: przyciąga wersety,
    które użytkownik chciał wykluczyć. Użytkownik nie dostaje
    żadnego sygnału, że operatory zignorowano. Gdyby operatory
    parsować, ta sama fraza zanieczyszcza wektor gęsty
    (tokeny „AND"/„NOT" wchodzą w embedding).
  - NOT jest destrukcyjny dla odbioru: wykluczone wersety
    znikają bez śladu; na korpusie, gdzie „łaska" należy do
    słów kluczowych, wykluczenie potrafi wyciąć trafienia
    istotne, a użytkownik tego nie zobaczy (wyniki nie mają
    sekcji „co usunięto").
  - Odkrywalność vs koszt: operatory po angielsku (AND/OR/NOT)
    polski użytkownik wpisze rzadko; wersja polska („i", „nie",
    „lub") to pułapka - „nie" i „nie bój się" to jedne
    z najczęstszych słów korpusu. Parser sprowadza walidację,
    komunikaty o błędach składniowych i interakcje z lematyzacją
    i uproszczeniem ASCII (NOT na formie czy na lemacie? NOT
    łączy się z ogonkami?).
  - Narzędzia zastępcze (istnieją już w specu): zawężanie
    księgą/testamentem jednym kliknięciem (W-S-10); „szukaj
    w rozdziale" (W-S-9) - dokładne, po stronie przeglądarki,
    służy do pomijania słów przy czytaniu; w ostateczności
    po prostu przejrzenie listy (fragmenty skracają pracę).
  - Gdyby przyszła wersja wprowadzała operatory (droga przez
    CR): zakres wyłącznie trybu „słowa" (AND między słowami,
    minuslista wykluczeń), semantyka wykluczeń spisana osobno
    (lemat i ASCII). Uwaga techniczna: wykluczenia muszą
    towarzyszyć zapytaniu zliczającemu (D-S-9), inaczej licznik
    przestanie się zgadzać z listą - to najtrudniejszy punkt,
    nie parser.
- Cel: wyszukiwarka działa na klawiaturach bez polskich znaków,
  a precyzyjni użytkownicy nie tracą dokładności.

---

**W-S-4. Wektoryzacja zapytania**

- Czynność: z normalizowanego zapytania liczymy:
  - wektor gęsty (model BGE-M3, ten sam co przy ładowaniu; Z-S-4),
  - tokeny BM25 z wagami IDF (ten sam tokenizator co przy budowie
    indeksów w SPEC-LOAD; spójna normalizacja rejestru liter:
    ADR-11).
- Wynik: opis zapytania w tych samych przestrzeniach co wpisy
  korpusu.
- Cel: porównanie zapytania z wersetami jest możliwe.

---

**W-S-5. Zapytanie do bazy**

- Czynność: algorytm doboru indeksów i odpytania, krok po kroku:

| Tryb | Użyte indeksy | Scalanie |
|---|---|---|
| sens | `dense` | niepotrzebne |
| słowa | `bm25_raw`, `bm25_lemma`; `bm25_ascii` od razu dla zapytania bez ogonków, jako zapas dla zapytania z ogonkami (W-S-3) | RRF |
| oba | wszystkie powyższe | RRF |

  Szczegóły:
  1. Ustal listę indeksów słownych zależnie od zapytania
     (decyzja z W-S-3):
     - zapytanie bez ogonków: `bm25_raw`, `bm25_lemma`,
       `bm25_ascii` (wszystkie, od razu);
     - zapytanie z ogonkami: na początek `bm25_raw`
       i `bm25_lemma`.
  2. Odpytaj `dense` (jeśli tryb to sens albo oba) i ustalone
     indeksy słowne (jeśli tryb to słowa albo oba); scal listy
     metodą RRF.
  3. Policz trafienia (po scaleniu).
  4. Jeśli zapytanie miało ogonki i trafień jest mniej niż
     próg (ASCII_FALLBACK_THRESHOLD, D-S-10), odpytaj `bm25_ascii`
     z wersją zapytania po uproszczeniu ASCII, scal ponownie
     i oznacz trafienia z ASCII jako mniej pewne (słowa
     dopasowane po uproszczeniu dostają podkreślenie
     kropkowane; W-S-8).
  5. Filtry (testament, księga) przekazujemy w każdym zapytaniu
     do Qdrant - filtr jest częścią zapytania, nie operacją
     na pobranej liście (zmiana filtra to nowe odpytanie).
- Wynik: lista trafień z ocenami i źródłem każdego trafienia
  (zbiór indeksów, które trafiły: `dense`, `bm25_raw`,
  `bm25_lemma`, `bm25_ascii`). Źródło jest zapisywane przy każdym
  trafieniu i służy do dalszych oznaczeń: interfejs wylicza
  z niego plakietkę trybu trafienia (W-S-8), podkreślenia
  pokazują dopasowane słowa.
- Próg z konfiguracji (D-S-10), do strojenia przy testach
  (D-S-7).
- Cel: jedna lista wyników z kilku indeksów, z zachowaniem
  przyczyny trafienia i z jasną regułą sięgania po zapas.

---

**W-S-6. Ponowne porządkowanie (ang. reranking)**

- Czynność: model porównuje parę zapytanie-werset dla pierwszych
  25 trafień - czyli całej pierwszej strony wyników (W-S-13,
  D-S-10) - i wylicza nową kolejność; wyniki poniżej pierwszej
  strony porządkujemy po ocenie z W-S-5.
- Inwariant: liczba trafień poddawanych ponownemu porządkowaniu
  jest równa liczbie wyników na stronie paginacji
  (RERANK_TOP_K = RESULTS_PER_PAGE, D-S-10). Równość zapewnia
  spójność listy między stronami: przestawiane jest dokładnie
  czoło surowej listy (pozycje 1-RERANK_TOP_K), więc strony
  dalsze pokazują surowe pozycje od RERANK_TOP_K + 1 wzwyż
  (przy wartości domyślnej 25: od pozycji 26.), bez luk
  i powtórzeń względem pierwszej strony.
- Powrót na pierwszą stronę (np. z dalszej strony): przeliczenie
  ponowne; wynik identyczny dzięki determinizmowi (ten sam
  model, Z-S-4; ten sam stan bazy). Wyników rerankingu nie
  przechowujemy po stronie serwera.
- Tryby: reranking działa w trybach „sens" i „oba"; w trybie
  „słowa" GO NIE STOSUJEMY - kolejność zostaje po ocenach BM25.
  Uzasadnienie: w trybie „słowa" użytkownik prosi o dopasowanie
  formalne; model porównujący pary mógłby podbijać wersetom
  bliskie znaczeniowo kosztem dokładnych trafień słownych,
  co podważyłoby obietnicę tego trybu.
- Model: z rodziny BGE (np. `bge-reranker-v2-m3`), pobierany
  z repozytorium Hugging Face (D-S-3); wybór ostateczny
  przy implementacji.
- Konfigurowalność: użycie rerankera steruje RERANKER_ENABLED
  (D-S-10; domyślnie: włączony). Wyłączenie NIE tworzy
  rozgałęzienia w kodzie: podpina się pusty reranker (wzorzec
  Null Object, D-S-3), który zwraca listę trafień bez zmian
  w tej samej kolejności; pipeline zachowuje jedną ścieżkę.
  Wtedy kolejność we wszystkich trybach jest surowa (po ocenach
  z W-S-5), a spójność listy między stronami pozostaje
  zachowana (inwariant nadal obowiązuje - przestawianie
  jest tożsamościowe).
- Wynik: kolejność końcowa listy.
- Cel: na górze listy stają się wersety najbliższe zapytaniu,
  nie tylko najlepiej dopasowane formalnie.

---

**W-S-7. Grupowanie wyników w fragmenty**

- Czynność: trafienia z jednego rozdziału sklejamy w jedną
  pozycję listy z liczbą trafień. Grupowanie wykonuje BACKEND,
  w obrębie porcji strony: odpowiedź `search` (D-S-1) zwraca
  gotowe pozycje listy (fragmenty z listą wersetów,
  plakietkami i podkreśleniami); frontend tylko je pokazuje.
- Granica strony może rozciąć fragment: kontynuacja
  na następnej stronie dostaje dopisek „cd." (np. „Rdz 1 ·
  cd. · 3 trafienia"); licznik wewnątrz fragmentu pokazuje
  liczbę trafień na bieżącej stronie.
- Liczba fragmentów w liczniku (W-S-1, W-S-10) jest globalna:
  backend liczy ją z listy rankingowej do głębokości 10 000
  trafień (odpytanie bez dodatkowych pól; ponad realne
  rozmiary wyników typowych zapytań); licznik wersetów jest
  zawsze pełny (D-S-9).
- Wynik: lista pozycji typu „Rdz 1 · 5 trafień".
- Cel: Biblia jest tekstem ciągłym; fragment oszczędza
  użytkownikowi składanie kontekstu z pojedynczych wersetów.

---

**W-S-8. Plakietki i podkreślenia**

- Czynność: przy każdym wyniku stawiamy plakietkę trybu trafienia,
  wyliczoną ze źródła z W-S-5 wg mapowania: tylko `dense` ->
  „sens"; tylko indeksy słowne (`bm25_raw`, `bm25_lemma`,
  `bm25_ascii`) -> „słowa"; `dense` i indeks słowny zarazem ->
  „oba". Trafienia słowne podkreślamy w tekście wyniku dwoma
  stylami: podkreślenie pełne - słowo dopasowane dokładnie;
  podkreślenie kropkowane - słowo dopasowane dopiero po
  uproszczeniu ASCII (zapas, mniej pewne, W-S-5). Mniejszej
  pewności NIE kodujemy w plakietce: plakietka mówi jakim typem
  trafiono, styl podkreślenia - jak pewnie. Etykieta po
  najechaniu kursorem (ang. tooltip) wyjaśnia różnicę stylów
  jednym zdaniem. Nad listą wyników pokazujemy legendę
  kontekstową - ale tylko wtedy, gdy w wynikach występują
  podkreślenia kropkowane (czyli gdy zadziałał zapas ASCII,
  W-S-5): dwa przykłady podkreśleń z jednozdaniowym
  wyjaśnieniem, pełne = dopasowanie dokładne, kropkowane =
  dopasowanie po uproszczeniu (mniej pewne). Gdy kropkowań
  nie ma, legenda się nie pokazuje - interfejs pozostaje
  czysty.
- Cel: użytkownik widzi, dlaczego wynik się znalazł (Z-S-3),
  bez znajomości pojęć technicznych.

---

**W-S-9. Widok rozdziału i interakcje listy**

- Czynność: prawa kolumna pokazuje rozdział ostatnio wybranego
  trafienia; klik na wynik:
  - podświetla werset w rozdziale i przewija do niego,
  - zaznacza wynik na liście,
  - lista wyników zostaje na miejscu (Z-S-5).
- „Szukaj w rozdziale": w otwartym rozdziale podkreślamy trafienia
  słowne i pozwalamy skakać między nimi. Dopasowanie po
  normalizacji ASCII (działa z ogonkami i bez nich, tak jak
  w W-S-3), a wykonanie jest po stronie przeglądarki
  (tekst rozdziału jest już pobrany; bez dodatkowych zapytań
  do bazy). Podkreślenia „szukaj w rozdziale" są ODZIELNE od
  podświetlenia „wynik wybrany": podświetlenie wyniku nie znika
  ani się nie przenosi; skakanie między trafieniami tylko
  przewija widok, nie zmienia wybranego wyniku.
- Widok odniesienia: gdy użytkownik otwiera odniesienie (W-S-2),
  lewa kolumna jest UKRYTA, a rozdział zajmuje pełną szerokość
  - widok jednokolumnowy. Poprzednia lista wyników nie jest
  pokazywana (nowe zapytanie tekstowe wysyła nowy request
  i przywraca dwie kolumny). Szablon D-S-6 musi przewidywać
  wariant jednokolumnowy.
- Cel: czytanie kontekstu bez pętli „klik - nowa strona - wróć".

---

**W-S-10. Filtry i licznik**

- Czynność: filtry (testament, księga) zawężają wyniki jednym
  kliknięciem. Wartości domyślne: testament = oba, księga =
  wszystkie (bez zawężenia). Stan filtra widać na przycisku
  filtra; zmiana filtra wysyła zapytanie na nowo (filtry są
  częścią zapytania, patrz W-S-5) i wraca do pierwszej strony
  wyników; nowe zapytanie (nowa fraza) nie czyści filtrów
  (Z-S-5) i również wraca do pierwszej strony; licznik
  pokazuje liczbę wersetów i fragmentów (wszystkich, patrz
  W-S-13).
- Semantyka filtrów (boolowska): filtry działają jako koniunkcja
  (ang. AND) warunków - każdy wybrany filtr zawęża zbiór
  niezależnie od pozostałych. Wartość domyślna (testament = oba,
  księga = wszystkie) nie generuje żadnego warunku. Testament
  wybrany: warunek na polu wiersza z testamentem; księga
  wybrana: warunek na polu z identyfikatorem księgi. Ten sam
  zestaw warunków towarzyszy zapytaniu strony i zapytaniu
  zliczającemu (D-S-9) - licznik i lista opisują ten sam zbiór.
- Zakres semantyki: filtry są wykonywane jako warunki boolowskie
  Qdrant (klauzula `must`) w KAŻDYM trybie dopasowania, także
  „słowa" (W-S-5 pkt 5). Operatory OR i NOT oraz nawiasy NIE są
  częścią modelu filtrów; to celowa decyzja (KISS, YAGNI),
  nie przeoczenie:
  - NOT jest pokryty przez wybór wartości: „testament = Stary"
    znaczy logicznie „nie-Nowy" - zaprzeczenie wynika z wyboru
    wartości, nie z operatora. Oddzielny operator NOT („wszystko
    oprócz Rdz") nie ma zastosowania w obecnych filtrach.
  - Koniunkcja dotyczy PÓL, nie wartości: warunek testamentu
    i warunek księgi dotyczą różnych pól wiersza, więc zbiór
    warunków jest jednoznaczny niezależnie od kolejności -
    nawiasy (grupowanie) nie mają czego rozstrzygać. Nawiasy
    nabierają sensu dopiero w swobodnym języku zapytań, a takiego
    celowo nie wprowadzamy.
  - OR mógłby się pojawić w przyszłości wewnątrz JEDNEGO pola
    (wybór wielu ksiąg zamiast jednej); to nadal OR
    per pole, bez operatorów i nawiasów. Qdrant ma natywny
    warunek `should` (alternatywa w filtrach zapytania), więc
    taka zmiana dotykałaby interfejsu
    i warstwy budowy warunku, nie bazy.
  - Treść zapytania (pole wyszukiwania) NIE jest językiem
    boolowskim - rozstrzygnięcie z pełnym uzasadnieniem
    w W-S-3 (operatory, nawiasy, pułapka cichego działania).
    Ścisły rozdział pozostaje: treść = dopasowanie, filtry =
    zawężanie jednym kliknięciem, bez nauki składni.
- Filtry a odniesienia: rozpoznanie odniesienia i otwarcie
  rozdziału (W-S-2) ignorują filtry - odniesienie to nawigacja
  do miejsca, nie wyszukiwanie; rozdział otwiera się
  niezależnie od stanu filtrów, a stan filtrów pozostaje
  (Z-S-5).
- Kombinacja sprzeczna (np. księga ze Starego Testamentu przy
  filtrze Testament = Nowy): wynik pusty z góry; system pokazuje
  komunikat z W-S-11 z podpowiedzią o sprawdzeniu filtrów.
- Cel: zawężanie bez przepisywania zapytania.

---

**W-S-13. Stronicowanie wyników**

- Czynność: lista wyników pokazywana jest w stronach po 25
  trafień (stała RESULTS_PER_PAGE, D-S-10). KAŻDA STRONA TO
  OSOBNE ŻĄDANIE do serwera (numer strony w żądaniu, D-S-1):
  serwer odpytuje Qdrant z limitem i przesunięciem (D-S-9)
  i zwraca jedną porcję wraz z liczbą wszystkich trafień
  (z osobnego zapytania zliczającego).
- Nawigacja: przyciski „poprzednia strona" i „następna strona"
  oraz informacja o bieżącej stronie i liczbie stron
  (liczba stron z licznika wszystkich trafień).
- Zmiana strony: treść listy to nowa porcja; zapytanie, tryb,
  filtry i rozdział po prawej zostają; powrót na stronę
  przywraca zaznaczenie wyniku (jeśli jest na tej stronie)
  i pozycję przewinięcia (Z-S-5).
- Porządek: pierwsza strona porządkowana przez ponowne
  porządkowanie (W-S-6); strony dalsze po ocenie z W-S-5.
- Licznik (W-S-1, W-S-10) pokazuje liczbę wszystkich trafień,
  nie tylko bieżącej strony.
- Cel: użytkownik dostaje wszystkie wyniki w przejrzystych
  porcjach, licznik zawsze mówi prawdę o liczbie trafień,
  a lista w przeglądarce liczy co najwyżej jedną porcję
  pozycji, co utrzymuje dokument poniżej progów wydajności
  przeglądarki (nadmiar węzłów DOM).

### 4.2. Sytuacje wyjątkowe i błędy

Każda sytuacja ma swój stan odpowiedzi API (D-S-1): „no_matches"
- brak wyników, „error" - baza niedostępna.

**W-S-11. Brak wyników**

- Reakcja: komunikat „nic nie znaleziono" + podpowiedzi
  (np. zmiana trybu dopasowania, usunięcie filtrów, sprawdzanie
  pisowni); lista wyników pusta, rozdział bez zmian.

**W-S-12. Baza niedostępna**

- Reakcja: komunikat błędu; poprzednie wyniki (jeśli były)
  zostają na ekranie; przycisk „spróbuj ponownie".

## 5. SCENARIUSZ UC-S-1: WYSZUKIWANIE

Aktor: użytkownik. Warunek wstępny: zbudowana baza testowa
(Rdz 1-2, Wj 1-2; słownik: Baza testowa), interfejs otwarty.

1. Użytkownik wpisuje zapytanie w pole i naciska Enter albo
   klika przycisk wyszukiwania.
2. System rozpoznaje typ zapytania (odniesienie albo tekst),
   normalizuje zapytanie, liczy wektory i odpytuje bazę
   (pierwsza strona wyników, W-S-13).
3. System porządkuje wyniki ponownie (w trybach sens i oba),
   grupuje w fragmenty i pokazuje listę z plakietkami; prawa
   kolumna pokazuje rozdział pierwszego trafienia
   z podświetlonym wersem.
4. Użytkownik klika kolejne wyniki; rozdział i podświetlenie
   podążają za wyborem.
5. Użytkownik zawęża wyniki filtrami; system odpytuje bazę
   na nowo (powrót do pierwszej strony) i odświeża listę
   oraz licznik.
6. Gdy trafień jest więcej niż na jedną stronę, użytkownik
   przechodzi do następnych stron przyciskiem; każda strona
   to nowe żądanie i nowa porcja listy (W-S-13).

Scenariusze alternatywne:

1. Zapytanie jest odniesieniem -> rozdział otwarty bez listy
   wyników (W-S-2).
2. Zapytanie bez ogonków -> trafienia szerokie (W-S-3);
   zapytanie mieszane (ogonki tylko w części słów) traktowane
   jak precyzyjne (W-S-3).
3. Brak wyników -> komunikat i podpowiedzi (W-S-11).
4. Trafień więcej niż 25 -> pierwsza strona 25 trafień,
   przejście do następnych stron przyciskami (W-S-13).

Kryteria akceptacji (sprawdzane na bazie testowej: Rdz 1-2,
Wj 1-2; po zbudowaniu pełnego korpusu testy powtórzymy):

1. Zapytanie „światłość" w trybie oba: wyniki z co najmniej
   dwiema różnymi plakietkami; kolejność po ponownym
   porządkowaniu (W-S-6); pierwszy fragment: „Rdz 1".
2. Zapytanie „Rdz 1,3": otwarty rozdział Rdz 1 z podświetlonym
   wersem 3; widok jednokolumnowy (rozdział na pełnej szerokości,
   lewa kolumna ukryta); lista wyników nie jest pokazana.
3. Klik na wynik: werset podświetlony w rozdziale po prawej;
   lista wyników nie znika i nie przewija się sama.
4. Filtr „Stary Testament": wszystkie wyniki ze Starego
   Testamentu (cała baza testowa); licznik zgodny z liczbą
   wyników.
5. Zapytanie „swiatlosc" (bez ogonków) daje te same trafienia
   co „światłość" (z ogonkiem), w tym wszystkie trafienia
   dokładne (asymetria, W-S-3).
6. Czas od Enter do pełnego wyrenderowania pierwszej strony
   wyników na bazie testowej: poniżej 500 ms (cel wydajnościowy,
   D-S-7); 2 sekundy to bezwzględna górna granica (budżet,
   D-S-10). Testy automatyczne raportują czasy per-etapowe;
   nieosiągnięcie celu skutkuje raportem z wąskim gardłem
   i propozycją środków, nie cichym podniesieniem budżetu
   (D-S-7).
7. Gdy zapytanie daje więcej niż 25 trafień (na pełnym korpusie;
   na bazie testowej: sztuczny przypadek z kopiowaniem),
   przejście do drugiej strony pokazuje kolejne 25 trafień,
   bez powtórzeń i bez luk względem pierwszej strony; licznik
   pokazuje liczbę wszystkich trafień (W-S-13).
8. Zapytanie „Rdz 200,1" (rozdział poza zakresem): komunikat,
   że nie ma takiego miejsca w tej księdze; bez listy wyników.
   Zapytanie „Rdz 1,999" (werset poza zakresem): rozdział
   otwarty bez podświetlenia + komunikat. Zapytanie „Abc 4,12"
   (księga nierozpoznana): zwykłe wyszukiwanie (W-S-2).

## 6. DODATEK TECHNICZNY

- **D-S-1. API:** dwa punkty końcowe, odpowiedzi w formacie JSON
  (metody HTTP i ścieżki: decyzja przy implementacji).
  Odpowiedzi aplikacyjne zawsze z kodem HTTP 200, rozstrzygnięcie
  w polu `status`; HTTP 500 tylko przy awarii samego serwera
  (frontend traktuje jak status „error"):
  - `search` (zapytanie, tryb, filtry, numer strony): rozpoznaje
    typ zapytania; odpowiedź zawiera pole `status`:
    - „ok" + pole `type`:
      - `chapter_view` - odpowiedź na odniesienie: dane
        rozdziału w tym samym formacie co `chapter`, plus
        `highlight` (numer podświetlanego wersetu; pusty, gdy
        werset poza zakresem) i `notice` (opcjonalny komunikat,
        np. „w tym rozdziale nie ma takiego wersetu",
        W-S-2 krok 5);
      - `results` - odpowiedź na zapytanie tekstowe: `items`
        (pozycje listy = fragmenty: identyfikacja księgi
        i rozdziału, licznik trafień, dopisek „cd.", lista
        wersetów bieżącej strony z tekstem, plakietką
        i podkreśleniami), `counts` (globalna liczba wersetów
        i globalna liczba fragmentów), `paging` (bieżący numer
        strony, liczba stron);
      - podkreślenia: zakresy w tekście wersetu (początek,
        długość) z atrybutem stylu - pełne albo kropkowane
        (W-S-8);
    - „no_matches" + `suggestions` (podpowiedzi, W-S-11);
    - „invalid_ref" + `message` (odniesienie do nieistniejącego
      rozdziału, W-S-2 krok 5);
    - „error" + `message` (baza niedostępna, W-S-12).
  - `chapter` (księga, rozdział): lista wersetów rozdziału
    (numer + tekst); ten sam format jest osadzany
    w `chapter_view`.
- **D-S-2. Scalanie:** metoda RRF wbudowana w Qdrant (zapytanie
  po kilku wektorach: `prefetch` po wektorach gęstych
  i rzadkich).
- **D-S-3. Ponowne porządkowanie:** model porównujący parę
  zapytanie-werset (ang. cross-encoder) z rodziny BGE, np.
  `bge-reranker-v2-m3` (licencja Apache 2.0), pobierany
  z repozytorium Hugging Face; wybór ostateczny przy
  implementacji. Reranker jest dostępny w kodzie przez jeden
  wspólny interfejs; konfiguracja RERANKER_ENABLED = false
  (D-S-10) podpina w jego miejsce obiekt pusty (wzorzec
  Null Object): zwraca listę trafień bez zmian, w tej samej
  kolejności - pipeline nie rozgałęzia się, a wywołanie
  ponownego porządkowania jest zawsze obecne w kodzie
  (czytelność, brak warunków na ścieżce głównej).
- **D-S-4. Wektoryzacja zapytania:** ten sam model i wersja co
  w SPEC-LOAD (D-6: `BAAI/bge-m3`, biblioteka `fastembed`).
- **D-S-5. Normalizacja ASCII:** mapowanie polskich znaków
  (ą, ć, ę, ł, ń, ó, ś, ź, ż) na litery podstawowe; jedna
  funkcja w kodzie (zasada DRY), używana i przy budowie pola
  `text_ascii` (SPEC-LOAD, CR-1), i przy zapytaniu na
  `bm25_ascii` (W-S-3), i przy rozpoznawaniu odniesień (W-S-2).
  Zamianę na małe litery w tokenach BM25 zapewnia ten sam
  tokenizator (fastembed) po obu stronach: przy budowie
  indeksów i przy tokenizacji zapytania (DECISIONS.md, ADR-11).
- **D-S-6. Szablon interfejsu:** plik
  `docs/szablon-gui-wyszukiwarki-html.html` (wzorzec wyglądu,
  struktury i interakcji; zasady w komentarzu nagłówkowym pliku).
  Kod i komentarze po angielsku, teksty interfejsu po polsku.
- **D-S-7. Wydajność:** dwa progi czasu od Enter do pełnego
  wyrenderowania pierwszej strony wyników:
  - budżet (górna granica jakościowa, SLA): 2 sekundy
    (SEARCH_TIME_BUDGET_S, D-S-10) - bezwzględny,
    niezależnie od konfiguracji;
  - cel wydajnościowy (performance target): 500 ms na bazie
    testowej (SEARCH_TIME_TARGET_MS, D-S-10) - przedmiot
    pracy agenta, nie opcja.
  Agent implementujący zobowiązany do: pomiarów per-etapowych
  (normalizacja, embedding, odpytanie bazy, reranking,
  serializacja, render - czasy w testach automatycznych)
  oraz optymalizacji gorącej ścieżki: modele ładowane raz
  przy starcie (nie per request), odpytanie `count`
  równolegle do `search`, reranking w jednym przejściu
  modelu (batch, nie 25 osobnych ocen), render porcji
  przez DocumentFragment bez reflow per pozycja. Jeżeli
  celu 500 ms nie da się osiągnąć na dostępnym sprzęcie,
  agent dokumentuje wąskie gardło (z pomiarami) i proponuje
  środki (np. kwantyzacja modelu, mniejszy reranker,
  akcelerator) - NIE podnosi cicho budżetu. Wiersz
  listy utrzymujemy prosty: mało węzłów DOM na pozycję,
  proste klasy; dzięki stronicowaniu (jedna porcja
  na żądanie) dokument liczy co najwyżej ~25 pozycji
  listy. Próg zapasu ASCII (W-S-5):
  ASCII_FALLBACK_THRESHOLD = 10, z pliku konfiguracyjnego
  (D-S-10), do strojenia po testach.
- **D-S-8. Interfejs użytkownika:** czysty JavaScript bez
  frameworków (ang. vanilla JavaScript), zgodnie z szablonem
  D-S-6; jedyna zależność to przeglądarka.
- **D-S-9. Stronicowanie:** porcja wyników to 25 trafień
  (RESULTS_PER_PAGE, D-S-10); każda strona to osobne żądanie
  HTTP z numerem strony (D-S-1); zapytanie do Qdrant
  z limitem i przesunięciem (ang. offset) wyliczonym z numeru
  strony; liczba wszystkich trafień z osobnego zapytania
  zliczającego (ang. count), zwracana w każdym żądaniu,
  z IDENTYCZNYM zestawem warunków jak zapytanie strony (tryb,
  forma zapytania, filtry - semantyka: W-S-10), tak by licznik
  i lista opisywały ten sam zbiór.
- **D-S-10. Plik konfiguracyjny:** parametry strojenia
  wyszukiwania czytane z jednego pliku konfiguracyjnego
  (format i umiejscowienie: decyzja przy implementacji;
  wartości domyślne w kodzie na wypadek braku pliku; plik
  czytany przy starcie serwera):
  - RESULTS_PER_PAGE = 25 (wyników na stronę; ta sama wartość
    steruje liczbą trafień poddawanych ponownemu porządkowaniu -
    inwariant RERANK_TOP_K = RESULTS_PER_PAGE, W-S-6),
  - ASCII_FALLBACK_THRESHOLD = 10 (próg zapasu ASCII, W-S-5),
  - SEARCH_TIME_BUDGET_S = 2 (górna granica jakościowa czasu
    odpowiedzi, D-S-7),
  - SEARCH_TIME_TARGET_MS = 500 (cel wydajnościowy na bazie
    testowej, D-S-7),
  - RERANKER_ENABLED = true (użycie ponownego porządkowania;
    false = pusty reranker, wzorzec Null Object - W-S-6, D-S-3).
  Zmiana parametru nie wymaga zmiany w kodzie.

## 7. PRZYPADEK WZORCOWY (ang. golden case)

Przypadek 1 (baza testowa: Rdz 1-2, Wj 1-2):

```text
zapytanie: światłość
tryb: oba (domyślny)
filtry: brak
```

Oczekiwane: lista wyników pogrupowana w fragmenty; pierwszy
fragment „Rdz 1" z kilkoma trafieniami (słowa „światłość"
w Rdz 1,3-5); wynik „Rdz 1,3" z plakietką „oba" i podkreślonym
słowem „światłość"; klik na ten wynik podświetla werset 3
w rozdziale Rdz 1 po prawej stronie.

Przypadek 2 (baza testowa):

```text
zapytanie: Rdz 1,3
```

Oczekiwane: rozdział Rdz 1 otwarty z podświetlonym wersem 3;
widok jednokolumnowy (lewa kolumna ukryta, rozdział na pełną
szerokość); lista wyników nie jest pokazana; odpowiedź `search`
z `type`: `chapter_view`.

Przypadek 3 (asymetria, baza testowa):

```text
zapytanie: swiatlosc
```

Oczekiwane: te same trafienia co dla „światłość", w tym wszystkie
trafienia dokładne (z `bm25_raw`); słowa dopasowane po
uproszczeniu ASCII mają podkreślenie kropkowane (mniej pewne,
W-S-8);
nad listą wyników legenda kontekstowa wyjaśniająca oba style
podkreśleń.

## 8. ZGŁOSZENIA ZMIAN

Brak zgłoszeń dla tej specyfikacji. Zgłoszenia zmian (CR) dla obu
specyfikacji trzymamy w `docs/CHANGE-REQUESTS.md`. Uwaga: CR-1
(z `docs/CHANGE-REQUESTS.md`, dawniej w SPEC-LOAD) jest uwzględnione
w W-S-3 (asymetria normalizacji); normalizację rejestru liter
w tokenach indeksów słownych zapewnia tokenizator fastembed,
potwierdzona testem i zapisana w DECISIONS.md jako ADR-11
(dawniej zgłoszenie CR-3 w SPEC-LOAD).