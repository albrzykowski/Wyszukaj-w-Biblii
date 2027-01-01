# Wersje Biblii w projekcie

Tabela wersji Biblii dostępnych w projekcie: plik XML z pełnym tekstem,
kolekcja w bazie Qdrant, liczba wersetów oraz atrybuty `language` i `status`
z tagu `<bible>` każdego pliku XML (treść dosłowna, tak jak w pliku).

| Nazwa (w programie) | Rok | Plik XML (pełny tekst) | Kolekcja Qdrant | Liczba wersetów | Atrybut `language` | Atrybut `status` | Źródło zasobu |
|-----|-----|-----|-----|-----|-----|-----|-----|
| Biblia SNP 2018 | 2018 ¹ | `data/Polish2018Bible.xml` | `bible_snp` | 31 150 | Polish 2018 (Biblia, to jest Pismo Święte Starego i Nowego Przymierza Wydanie pierwsze 2018) | Polish Bible © Ewangeliczny Instytut Biblijny, 2018 Wydanie cyfrowe przy współpracy z Platformą SzukajacBoga.pl. Dodatkowe informacje o SNP oraz wykaz skrótów użytych w przypisach znajdziesz klikając poniżej | [Beblia — Holy-Bible-XML-Format (GitHub)](https://github.com/Beblia/Holy-Bible-XML-Format) |
| Biblia Gdańska 1875 | 1875 | `data/BG1875-full.xml` | `bible_bg1875` | 31 171 | Biblia Gdańska 1875 | Konwersja z modułu MyBible: BG1875.bbl.mybible, suma SHA-256: 40cc8a05e5960184096d430f5a22892dd89b189bb23ff140978e46e790433d37 | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia Wujka 1599 | 1599 | `data/Wujek1599-full.xml` | `bible_wujek1599` | 31 102 | WUJEK 1599 - v.1.1 | Konwersja z modułu MyBible: Biblia Jakuba Wujka_1599_-_v.bbl.mybible, suma SHA-256: d6234038eb725892c356a22d936189c145bebed28e1f7f5cb35e98629862fceb | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia Poznańska | 2008 ² | `data/Poznanska-full.xml` | `bible_poznanska` | 31 102 | Biblia poznanska - z apokryfami v.1.5 | Konwersja z modułu MyBible: Biblia_Poznanska.bbl.mybible, suma SHA-256: 5f6ddec7d8f01584cba222107ed95b4865722cfebaa3716ef0a5a95f36e19efa | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia Tysiąclecia | 2005 ³ | `data/Tysiaclecia-full.xml` | `bible_tysiaclecia` | 31 102 | _Biblia Tysiąclecia V (2005) | Konwersja z modułu MyBible: Biblia Tysiaclecia Wyd V V1_1.bbl.mybible, suma SHA-256: a4fcb51c254dda77c46a6c77fcaf6617842b32947c90e3b120f916e6a8dc8049 | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia Warszawska | 1975 ² | `data/Warszawska-full.xml` | `bible_warszawska` | 31 014 | Biblia Warszawska | Konwersja z modułu MyBible: Biblia Warszawska.bbl.mybible, suma SHA-256: 1619075f196cecb793836acb16f8722e4ce31c68b1b86525cfd52f79682795f1 | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia Warszawsko-Praska | 1997 ² | `data/Warszawsko-Praska-full.xml` | `bible_warszawsko_praska` | 31 102 | Biblia Warszawsko-Praska | Konwersja z modułu MyBible: Biblia Warszawsko-Praska.bbl.mybible, suma SHA-256: de77dc93c2e441e90c4598ada169540fc778987b1d7cb778609c215a98d6696e | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia NBG | 2012 ² | `data/NBG-full.xml` | `bible_nbg` | 31 162 | NBG Polish Bible | Konwersja z modułu MyBible: nbgpolishbible.bbl.mybible, suma SHA-256: 8c172e45f606c06659003d6b6751afe2f94e723f8f9694577caaed800 | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |
| Biblia PUBG | 2014 ² | `data/PUBG-full.xml` | `bible_pubg` | 31 102 | Uwspółcześniona Biblia Gdańska | Konwersja z modułu MyBible: pubg.bbl.mybible, suma SHA-256: 085cc72b597f9900c7ed0aecb1f49704678ff291303982690aa37d1fe6604211 | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html) |

¹ Rok wydania potwierdzony treścią atrybutu `language` („Wydanie pierwsze 2018").
² Rok wydania przyjęty z powszechnie znanych danych o przekładzie — nie jest
zapisany w pliku źródłowym (atrybuty podają tylko nazwę i wersję modułu).
Biblia Warszawsko-Praska: Nowy Testament 1997, pełne wydanie 2008.
³ Potwierdzony atrybutem `language` („_Biblia Tysiąclecia V (2005)").

## Uwagi

- Identyfikator przekładu (parametr `--bible` przy wczytywaniu i parametr
  `bible` w API) to pierwsza kolumna bez spacji: lista w
  `app/load/bibles.py`.
- Pliki XML z pełnym tekstem powstają konwerterem MyBible/MySword
  (patrz README, sekcja „Konwersja modułów MyBible / MySword”); moduły
  źródłowe: `data/*.bbl.mybible`, pobierane z serwisu
  | [module.literature-peb.com (MySword)](https://module.literature-peb.com/mysword.html); plik SNP (XML) pochodzi wprost z repozytorium
  | [Beblia — Holy-Bible-XML-Format (GitHub)](https://github.com/Beblia/Holy-Bible-XML-Format).
- Dla każdego przekładu istnieje też mała próbka testowa
  `data/<Nazwa>-book1-2-ch1-2.xml` (księgi Rdz i Wj, rozdziały 1-2;
  103 wersety) — używana przy pracy nad programem.
- Pliki `data/` są pomijane przez gita; snapshoty kolekcji po wczytaniu
  — patrz README („Kopie zapasowe").
