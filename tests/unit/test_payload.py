from app.load.payload import build_payload, make_reference


def test_make_reference() -> None:
    assert make_reference("Rdz", 1, 1) == "Rdz 1,1"
    assert make_reference("Ap", 22, 21) == "Ap 22,21"


def test_build_payload_has_all_d1_fields() -> None:
    p = build_payload(
        testament="Old",
        book_number=1,
        chapter=1,
        verse=1,
        text="Na początku było słowo.",
        text_lemma="na początek być słowo",
        doc_hash="dochash",
        verse_hash_value="versehash",
    )
    assert p == {
        "testament": "Stary Testament",
        "book_number": 1,
        "book_name": "Księga Rodzaju",
        "book_abbr": "Rdz",
        "chapter": 1,
        "verse": 1,
        "reference": "Rdz 1,1",
        "text": "Na początku było słowo.",
        "text_lemma": "na początek być słowo",
        "text_ascii": "Na poczatku bylo slowo.",
        "doc_hash": "dochash",
        "verse_hash": "versehash",
    }


def test_build_payload_new_testament() -> None:
    p = build_payload(
        testament="New",
        book_number=66,
        chapter=22,
        verse=21,
        text="Łaska...",
        text_lemma="łaska",
        doc_hash="d",
        verse_hash_value="v",
    )
    assert p["testament"] == "Nowy Testament"
    assert p["book_name"] == "Apokalipsa św. Jana"
    assert p["reference"] == "Ap 22,21"


def test_build_payload_folds_ascii() -> None:
    p = build_payload(
        testament="New",
        book_number=66,
        chapter=22,
        verse=21,
        text="Łaska i łódź",
        text_lemma="łaska i łódź",
        doc_hash="d",
        verse_hash_value="v",
    )
    assert p["text_ascii"] == "Laska i lodz"
