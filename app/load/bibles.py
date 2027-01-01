from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Bible:
    id: str
    name: str
    # CR-26: one dedicated Qdrant collection per translation, so doc_hash
    # skip/rebuild stays per bible and IDF statistics do not mix.
    collection: str


# CR-26/CR-32: Bible registry (pattern: books.py, SPEC-LOAD D-4). One
# collection per translation keeps doc_hash skip/rebuild per bible and
# IDF statistics separate. CR-32: all eight modules from data/ (subsets
# Rdz 1-2 + Wj 1-2 initially; full modules loaded on demand).
BIBLES: tuple[Bible, ...] = (
    Bible("snp", "Biblia SNP 2018", "bible_snp"),
    Bible("bg1875", "Biblia Gdańska 1875", "bible_bg1875"),
    Bible("wujek1599", "Biblia Wujka 1599", "bible_wujek1599"),
    Bible("poznanska", "Biblia Poznańska", "bible_poznanska"),
    Bible("tysiaclecia", "Biblia Tysiąclecia", "bible_tysiaclecia"),
    Bible("warszawska", "Biblia Warszawska", "bible_warszawska"),
    Bible("warszawsko-praska", "Biblia Warszawsko-Praska", "bible_warszawsko_praska"),
    Bible("nbg", "Biblia NBG", "bible_nbg"),
    Bible("pubg", "Biblia PUBG", "bible_pubg"),
)

_BY_ID: dict[str, Bible] = {bible.id: bible for bible in BIBLES}


def get_bible(bible_id: str) -> Bible:
    """Bible metadata for an id; raises ValueError for an unknown id."""
    bible = _BY_ID.get(bible_id)
    if bible is None:
        raise ValueError(f"unknown bible: {bible_id}")
    return bible


def bible_list() -> list[dict[str, str]]:
    """Bible filter data for the GUI (single source: the registry, DRY)."""
    return [{"id": bible.id, "name": bible.name} for bible in BIBLES]
