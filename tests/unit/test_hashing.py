import hashlib

from app.load.hashing import doc_hash, verse_hash


def test_doc_hash_is_sha256_of_file_bytes(tmp_path) -> None:
    p = tmp_path / "bible.xml"
    p.write_bytes(b"<bible>abc</bible>")
    assert doc_hash(p) == hashlib.sha256(b"<bible>abc</bible>").hexdigest()


def test_doc_hash_changes_on_content_change(tmp_path) -> None:
    p = tmp_path / "bible.xml"
    p.write_bytes(b"a")
    h1 = doc_hash(p)
    p.write_bytes(b"b")
    assert doc_hash(p) != h1


def test_verse_hash_deterministic_and_sensitive() -> None:
    h1 = verse_hash("Rdz 1,1", "Na początku Bóg stworzył niebo i ziemię.")
    h2 = verse_hash("Rdz 1,1", "Na początku Bóg stworzył niebo i ziemię.")
    h3 = verse_hash("Rdz 1,2", "Na początku Bóg stworzył niebo i ziemię.")
    h4 = verse_hash("Rdz 1,1", "Inny tekst.")
    assert h1 == h2
    assert h1 != h3
    assert h1 != h4
