"""CR-26: Bible registry (app/load/bibles.py)."""

from __future__ import annotations

import pytest

from app.load.bibles import BIBLES, bible_list, get_bible


def test_cr26_registry_contains_snp_and_bg1875_with_dedicated_collections() -> None:
    # Given
    by_id = {bible.id: bible for bible in BIBLES}
    # Then
    assert by_id["snp"].collection == "bible_snp"
    assert by_id["bg1875"].collection == "bible_bg1875"


def test_cr32_registry_lists_all_eight_modules_from_data() -> None:
    # Given
    by_id = {bible.id: bible for bible in BIBLES}
    # Then
    assert len(BIBLES) == 9  # SNP + the eight modules from data/
    for bible_id, collection in (
        ("wujek1599", "bible_wujek1599"),
        ("poznanska", "bible_poznanska"),
        ("tysiaclecia", "bible_tysiaclecia"),
        ("warszawska", "bible_warszawska"),
        ("warszawsko-praska", "bible_warszawsko_praska"),
        ("nbg", "bible_nbg"),
        ("pubg", "bible_pubg"),
    ):
        assert by_id[bible_id].collection == collection


def test_cr26_get_bible_unknown_id_raises() -> None:
    # Given / When / Then
    with pytest.raises(ValueError, match="unknown bible"):
        get_bible("nieznana")


def test_cr26_bible_list_shape_for_the_gui() -> None:
    # When
    listed = bible_list()
    # Then
    assert listed[0] == {"id": "snp", "name": "Biblia SNP 2018"}
    assert listed[1] == {"id": "bg1875", "name": "Biblia Gdańska 1875"}
    assert [item["id"] for item in listed] == [
        "snp", "bg1875", "wujek1599", "poznanska", "tysiaclecia",
        "warszawska", "warszawsko-praska", "nbg", "pubg",
    ]
    assert all(set(item) == {"id", "name"} for item in listed)
