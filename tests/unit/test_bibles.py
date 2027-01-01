"""CR-26: Bible registry (app/load/bibles.py)."""

from __future__ import annotations

import pytest

from app.load.bibles import BIBLES, bible_list, get_bible


def test_cr26_registry_contains_snp_and_bg1875_with_dedicated_collections() -> None:
    by_id = {bible.id: bible for bible in BIBLES}
    assert by_id["snp"].collection == "bible_snp"
    assert by_id["bg1875"].collection == "bible_bg1875"
    assert len(BIBLES) == 2


def test_cr26_get_bible_unknown_id_raises() -> None:
    with pytest.raises(ValueError, match="unknown bible"):
        get_bible("nieznana")


def test_cr26_bible_list_shape_for_the_gui() -> None:
    assert bible_list() == [
        {"id": "snp", "name": "Biblia SNP 2018"},
        {"id": "bg1875", "name": "Biblia Gdańska 1875"},
    ]
