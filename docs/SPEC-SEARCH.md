SPECYFIKACJA FEATURE'U: SEARCH-API (WYSZUKIWANIE W INDEKSIE)
System: Wyszukiwarka Biblijna
Wersja: 0.1 (zakres: wyłącznie wyszukiwanie; indeksacja w SPEC-INGEST)

1. CEL FEATURE'U

Feature udostępnia endpoint POST /search zwracający listę trafnych wersetów
dla zapytania użytkownika. Łączy wyszukiwanie leksykalne (BM25, opcjonalnie
z lematyzacją), semantyczne (dense) i operatory boolowskie; scala rankingi
przez RRF i doprecyzowuje cross-encoderem. Indeks jest read-only.

2. SŁOWNIK POJĘĆ

Zapytanie - tekst użytkownika: słowa, frazy w "", operatory AND/OR/NOT, wildcard *.
Traf - wynik: werset + reference + score + sources (które źródła go zwróciły).
Tryb - "fulltext" (tylko BM25) | "semantic" (tylko dense) | "hybrid" (RRF, domyślny).
RRF - Reciprocal Rank Fusion, k=60, server-side w Qdrant.
Lematyzacja zapytania - zamiana słów zapytania na lematy przed BM25 lemma.
Filtr - ograniczenie metadanych: testament / book_abbr / chapter.

3. ZASADY NADRZĘDNE

Z-1. Deterministyczność: ten sam indeks + to samo zapytanie = te same wyniki.
Z-2. Każdy traf ma pełną proweniencję: reference, verse_hash, score, sources.
Z-3. Brak wyników (`results: []`, status "no_matches") to osobny stan, nie błąd.
Z-4. Search jest read-only: nie modyfikuje kolekcji Qdrant.

4. WYMAGANIA

4.1. Wyszukiwanie
W-1. Endpoint POST /search (Litestar), body wg D-1.
W-2. Tryby: fulltext / semantic / hybrid (domyślnie hybrid).
W-3. use_lemmas (bool, domyślnie true): gdy true, zapytanie lematyzowane i użyty bm25_lemma.
W-4. filters: testament, book_abbr, chapter jako Qdrant payload filter.
W-5. Hybrid: prefetch dense(50) + bm25_raw(50) + bm25_lemma(50) → RRF → top 20.
W-6. rerank=true (domyślnie): top 20 przez BGE-Reranker-v2-m3 → top_k wyników.
W-7. Operatory boolowskie w BM25: AND/OR/NOT, nawiasy, frazy "", wildcard * (parser D-6).
W-8. top_k 1-100 (domyślnie 10). Walidacja body (W-8a: błąd → 400).

4.2. Obsługa błędów
W-9. Kolekcja nie istnieje/pusta → 503 "uruchom ingest".
W-10. Puste zapytanie → 400. Błąd parsingu boolowskiego → 400 z komunikatem.
W-11. Qdrant niedostępny → 503.

5. SCENARIUSZ UC-1: WYSZUKIWANIE
Aktor: użytkownik API. Warunek: kolekcja zaindeksowana (SPEC-INGEST).
1. POST /search {"query": "pustynia AND kuszenie", "mode": "hybrid",
   "use_lemmas": true, "filters": {"testament": "Nowy Testament"}, "top_k": 10}
2. System lematyzuje zapytanie, parsuje bool, robi prefetch z filtrem,
   RRF, reranking → top 10.
Alt: fulltext bez lematów; semantic; brak wyników (Z-3); błędy 400/503.

Kryteria akceptacji:
1. `pustynia` (fulltext, use_lemmas=true) → werset'y ze wszystkimi odmianami "pustynia".
2. `pustynia` (use_lemmas=false) → tylko dokładna forma "pustynia".
3. `pustynia AND kuszenie` → tylko werset'y z oboma słowami.
4. `co Jezus mówił o przebaczeniu` (semantic) → top: Mt 6,14-15 / Mt 18,21-22 / Łk 6,37.
5. Filtr testament="Nowy Testament" zawęża wyniki do NT.
6. Każdy traf ma reference + verse_hash + sources (Z-2).
7. To samo zapytanie dwa razy → identyczne wyniki (Z-1).
8. Puste zapytanie → 400; pusta kolekcja → 503.

6. DODATEK TECHNICZNY
D-1. Request: {query: str, mode: "fulltext"|"semantic"|"hybrid"="hybrid",
     use_lemmas: bool=true, filters: {testament?, book_abbr?, chapter?},
     top_k: int=10 (1-100), rerank: bool=true}.
D-2. Response: {status: "ok"|"no_matches", results: [{reference, text,
     testament, book_name, chapter, verse, verse_hash, score, sources[], matched_terms[]}],
     query_echo, mode, timing_ms}.
D-3. Qdrant: query_points z prefetch (dense/bm25_raw/bm25_lemma) + FusionQuery(RRF, k=60) + filter.
D-4. Reranker: BAAI/bge-reranker-v2-m3 (Apache 2.0) na top 20 → top_k.
D-5. Lematyzacja zapytania: spaCy pl_core_news_lg.
D-6. Parser boolowski: gramatyka expr/term/factor (NOT, nawiasy, frazy, wildcard); wynik: osobne zapytania BM25 + łączenie zbiorów (∩/∪/różnica).
D-7. Testy pytest: Qdrant mockowany fixture'ami, modele mockowane; e2e opcjonalnie z prawdziwym Qdrant.

7. GOLDEN CASE
POST /search {"query": "Bóg tak umiłował świat", "mode": "fulltext", "use_lemmas": false, "top_k": 5}
→ top 1: J 3,16 (bm25_raw, wysoki score).
POST /search {"query": "co Jezus mówił o przebaczeniu", "mode": "semantic", "top_k": 5}
→ top 3: Mt 6,14-15, Mt 18,21-22, Łk 6,37.
POST /search {"query": "pustynia", "mode": "fulltext", "use_lemmas": true}
→ werset'y ze wszystkimi odmianami "pustynia".