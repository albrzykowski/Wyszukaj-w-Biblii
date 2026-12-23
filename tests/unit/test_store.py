from types import SimpleNamespace

from app.load.store import (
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
    h = "a" * 64
    assert point_id(h) == point_id(h)
    assert point_id(h) != point_id("b" * 64)


def test_build_point_has_payload_and_vectors(monkeypatch) -> None:
    import app.load.store as store

    monkeypatch.setattr(
        store, "_qm", SimpleNamespace(PointStruct=lambda **kw: SimpleNamespace(**kw))
    )
    point = build_point(
        verse_hash="1" * 64,
        payload={"reference": "Rdz 1,1", "verse_hash": "1" * 64},
        vectors={"dense": [0.1, 0.2], "bm25_raw": "raw", "bm25_lemma": "lemma"},
    )
    assert point.id == point_id("1" * 64)
    assert point.payload["reference"] == "Rdz 1,1"
    assert point.vector["dense"] == [0.1, 0.2]


def test_load_decision_skip_when_same_hash_no_force() -> None:
    assert load_decision(existing_doc_hash="h1", new_doc_hash="h1", force=False) == "skip"


def test_load_decision_rebuild_cases() -> None:
    assert load_decision(existing_doc_hash=None, new_doc_hash="h1", force=False) == "load"
    assert load_decision(existing_doc_hash="h1", new_doc_hash="h1", force=True) == "rebuild"
    assert load_decision(existing_doc_hash="old", new_doc_hash="new", force=False) == "rebuild"


def test_get_existing_doc_hash_none_when_missing_collection() -> None:
    client = FakeClient(exists=False)
    assert get_existing_doc_hash(client) is None
    assert all(name != "scroll" for name, _ in client.calls)


def test_get_existing_doc_hash_reads_payload() -> None:
    client = FakeClient(exists=True, points=[SimpleNamespace(payload={"doc_hash": "abc"})])
    assert get_existing_doc_hash(client) == "abc"


def test_ensure_collection_creates_when_missing(monkeypatch) -> None:
    # avoid importing real qdrant models by passing fake constructors via module globals
    import app.load.store as store

    monkeypatch.setattr(
        store,
        "_qm",
        SimpleNamespace(
            Distance=SimpleNamespace(COSINE="Cosine"),
            VectorParams=lambda **kw: ("VectorParams", kw),
            SparseVectorParams=lambda **kw: ("SparseVectorParams", kw),
            HnswConfigDiff=lambda **kw: ("HnswConfigDiff", kw),
        ),
    )
    client = FakeClient(exists=False)
    ensure_collection(client)
    kinds = [c[0] for c in client.calls]
    assert "create_collection" in kinds
    assert "delete_collection" not in kinds


def test_recreate_collection_drops_then_creates(monkeypatch) -> None:
    import app.load.store as store

    monkeypatch.setattr(
        store,
        "_qm",
        SimpleNamespace(
            Distance=SimpleNamespace(COSINE="Cosine"),
            VectorParams=lambda **kw: ("VectorParams", kw),
            SparseVectorParams=lambda **kw: ("SparseVectorParams", kw),
            HnswConfigDiff=lambda **kw: ("HnswConfigDiff", kw),
            Modifier=SimpleNamespace(IDF="IDF"),
        ),
    )
    client = FakeClient(exists=True)
    store.recreate_collection(client)
    kinds = [c[0] for c in client.calls]
    assert kinds.index("delete_collection") < kinds.index("create_collection")


def test_bm25_ascii_vector_in_schema(monkeypatch) -> None:
    import app.load.store as store

    monkeypatch.setattr(
        store,
        "_qm",
        SimpleNamespace(
            Distance=SimpleNamespace(COSINE="Cosine"),
            VectorParams=lambda **kw: ("VectorParams", kw),
            SparseVectorParams=lambda **kw: ("SparseVectorParams", kw),
            HnswConfigDiff=lambda **kw: ("HnswConfigDiff", kw),
            Modifier=SimpleNamespace(IDF="IDF"),
        ),
    )
    client = FakeClient(exists=False)
    store.ensure_collection(client)
    call = next(c for c in client.calls if c[0] == "create_collection")
    assert "bm25_ascii" in call[1]["sparse_vectors_config"]
