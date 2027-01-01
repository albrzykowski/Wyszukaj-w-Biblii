from types import SimpleNamespace

from app.load.store import (
    TEXT_INDEX_FIELDS,
    build_point,
    ensure_collection,
    get_existing_doc_hash,
    load_decision,
    point_id,
)


class FakeClient:
    def __init__(self, exists=False, points=None):
        self.exists = exists
        self.points = points or []
        self.calls = []

    def collection_exists(self, name):
        self.calls.append(("collection_exists", name))
        return self.exists

    def create_collection(self, **kwargs):
        self.calls.append(("create_collection", kwargs))

    def create_payload_index(self, **kwargs):
        self.calls.append(("create_payload_index", kwargs))

    def delete_collection(self, name):
        self.calls.append(("delete_collection", name))
        self.exists = False

    def get_collection(self, name):
        self.calls.append(("get_collection", name))
        return SimpleNamespace(points_count=123)

    def scroll(self, **kwargs):
        self.calls.append(("scroll", kwargs))
        return (self.points, None)

    def upsert(self, **kwargs):
        self.calls.append(("upsert", kwargs))


def test_point_id_is_deterministic() -> None:
    # Given
    h = "a" * 64
    # When / Then
    assert point_id(h, "snp") == point_id(h, "snp")
    assert point_id(h, "snp") != point_id(h, "bg1875")  # CR-26: per-bible ids


def test_build_point_has_payload_and_vectors(monkeypatch) -> None:
    # Given
    import app.load.store as store

    monkeypatch.setattr(
        store, "_qm", SimpleNamespace(PointStruct=lambda **kw: SimpleNamespace(**kw))
    )
    # When
    point = build_point(
        verse_hash="1" * 64,
        payload={"reference": "Rdz 1,1", "verse_hash": "1" * 64, "bible": "snp"},
        vectors={"bm25_raw": "raw", "bm25_lemma": "lemma"},
    )
    # Then
    assert point.id == point_id("1" * 64, "snp")
    assert point.payload["reference"] == "Rdz 1,1"
    assert point.vector["bm25_raw"] == "raw"


def test_load_decision_skip_when_same_hash_no_force() -> None:
    # Given / When / Then
    assert load_decision(existing_doc_hash="h1", new_doc_hash="h1", force=False) == "skip"


def test_load_decision_rebuild_cases() -> None:
    # Given / When / Then
    assert load_decision(existing_doc_hash=None, new_doc_hash="h1", force=False) == "load"
    assert load_decision(existing_doc_hash="h1", new_doc_hash="h1", force=True) == "rebuild"
    assert load_decision(existing_doc_hash="old", new_doc_hash="new", force=False) == "rebuild"


def test_get_existing_doc_hash_none_when_missing_collection() -> None:
    # Given
    client = FakeClient(exists=False)
    # When / Then
    assert get_existing_doc_hash(client) is None
    assert all(name != "scroll" for name, _ in client.calls)


def test_get_existing_doc_hash_reads_payload() -> None:
    # Given
    client = FakeClient(exists=True, points=[SimpleNamespace(payload={"doc_hash": "abc"})])
    # When / Then
    assert get_existing_doc_hash(client) == "abc"


def _fake_qm():
    return SimpleNamespace(
        SparseVectorParams=lambda **kw: ("SparseVectorParams", kw),
        Modifier=SimpleNamespace(IDF="IDF"),
        TextIndexParams=lambda **kw: ("TextIndexParams", kw),
        TextIndexType=SimpleNamespace(TEXT="text"),
        TokenizerType=SimpleNamespace(WORD="word"),
    )


def test_cr21_ensure_collection_schema_two_sparse_four_text_indexes(monkeypatch) -> None:
    # Given
    import app.load.store as store

    monkeypatch.setattr(store, "_qm", _fake_qm())
    client = FakeClient(exists=False)

    # When
    ensure_collection(client)

    # Then
    create = next(c for c in client.calls if c[0] == "create_collection")
    sparse = create[1]["sparse_vectors_config"]
    assert set(sparse) == {"bm25_raw", "bm25_lemma"}  # CR-19/23: sparse only
    assert "vectors_config" not in create[1] or not create[1]["vectors_config"]

    indexes = [c for c in client.calls if c[0] == "create_payload_index"]
    assert [c[1]["field_name"] for c in indexes] == list(TEXT_INDEX_FIELDS)
    # CR-23: three text fields (text_lemma_ascii removed). BUG-11: scoring on
    # ALL text indexes (so TextQuery ranking works as a fallback when sparse
    # query vectors are empty, e.g. ultra-common short words like "on").
    # Only text_ascii is folded (ignore_diacritics option).
    by_field = {c[1]["field_name"]: c[1]["field_schema"] for c in indexes}
    scored = ("TextIndexParams", {"type": "text", "tokenizer": "word", "lowercase": True,
                                  "ascii_folding": None, "scoring": True})
    folded = ("TextIndexParams", {"type": "text", "tokenizer": "word", "lowercase": True,
                                  "ascii_folding": True, "scoring": True})
    assert by_field["text"] == scored
    assert by_field["text_lemma"] == scored
    assert by_field["text_ascii"] == folded
    assert all(c[1]["wait"] is True for c in indexes)


def test_recreate_collection_drops_then_creates(monkeypatch) -> None:
    # Given
    import app.load.store as store

    monkeypatch.setattr(store, "_qm", _fake_qm())
    client = FakeClient(exists=True)
    # When
    store.recreate_collection(client)
    # Then
    kinds = [c[0] for c in client.calls]
    assert kinds.index("delete_collection") < kinds.index("create_collection")
