from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Bible:
    id: str
    name: str
    # CR-26: one dedicated Qdrant collection per translation, so doc_hash
    # skip/rebuild stays per bible and IDF statistics do not mix.
    collection: str


# CR-26: Bible registry (pattern: books.py, SPEC-LOAD D-4).
BIBLES: tuple[Bible, ...] = (
    Bible("snp", "Biblia SNP 2018", "bible_snp"),
    Bible("bg1875", "Biblia Gdańska 1875", "bible_bg1875"),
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
