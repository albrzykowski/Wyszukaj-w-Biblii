import importlib.util

import pytest

from app.load.embeddings import Embedder, _register_bge_m3


class FakeDense:
    def __init__(self):
        self.calls: list[list[str]] = []
        self.last_parallel = None

    def embed(self, texts, parallel=None):
        self.calls.append(list(texts))
        self.last_parallel = parallel
        for _ in texts:
            yield [0.1] * 1024


class FakeSparse:
    def __init__(self, tag: str):
        self.tag = tag
        self.calls: list[list[str]] = []

    def embed(self, texts):
        self.calls.append(list(texts))
        for i, _ in enumerate(texts, 1):
            yield type("SV", (), {"indices": [i], "values": [float(i)]})()


def test_embedder_returns_named_vectors() -> None:
    dense = FakeDense()
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(dense_model=dense, sparse_raw_model=raw, sparse_lemma_model=lemma)

    res = emb.embed("Na początku było słowo.", "na początek być słowo")

    assert list(res["dense"]) == [0.1] * 1024
    assert res["bm25_raw"]["indices"] == [1]
    assert res["bm25_raw"]["values"] == [1.0]
    assert res["bm25_lemma"]["indices"] == [1]
    assert dense.calls == [["Na początku było słowo."]]
    assert raw.calls == [["Na początku było słowo."], ["Na początku było słowo."]]
    assert lemma.calls == [["na początek być słowo"]]


def test_embedder_batch() -> None:
    emb = Embedder(
        dense_model=FakeDense(),
        sparse_raw_model=FakeSparse("r"),
        sparse_lemma_model=FakeSparse("l"),
    )
    res = emb.embed_many(["a", "b"], ["a2", "b2"])
    assert len(res) == 2
    assert res[1]["dense"][0] == 0.1
    assert res[1]["bm25_raw"]["indices"] == [2]


def test_embedder_batches_in_chunks_preserving_order() -> None:
    dense = FakeDense()
    raw = FakeSparse("r")
    emb = Embedder(dense_model=dense, sparse_raw_model=raw, sparse_lemma_model=FakeSparse("l"))

    texts = [f"t{i}" for i in range(5)]
    res = emb.embed_many(texts, [t.upper() for t in texts], batch_size=2)

    assert len(res) == 5
    assert res[4]["bm25_raw"]["indices"] == [1]  # last chunk has 1 item, local numbering restarts
    assert dense.calls == [["t0", "t1"], ["t2", "t3"], ["t4"]]
    # raw is called twice per chunk: once for text, once for ascii (defaults to text)
    assert raw.calls == [
        ["t0", "t1"],
        ["t0", "t1"],
        ["t2", "t3"],
        ["t2", "t3"],
        ["t4"],
        ["t4"],
    ]


def test_embedder_forwards_parallel_to_dense_model() -> None:
    emb = Embedder(
        dense_model=FakeDense(),
        sparse_raw_model=FakeSparse("r"),
        sparse_lemma_model=FakeSparse("l"),
        parallel=3,
    )
    emb.embed_many(["a"], ["a"])
    assert emb._get_dense().last_parallel == 3


def test_embedder_parallel_default() -> None:
    emb = Embedder(
        dense_model=FakeDense(),
        sparse_raw_model=FakeSparse("r"),
        sparse_lemma_model=FakeSparse("l"),
    )
    assert emb._parallel >= 1


def test_embedder_batch_size_validation() -> None:
    emb = Embedder(
        dense_model=FakeDense(),
        sparse_raw_model=FakeSparse("r"),
        sparse_lemma_model=FakeSparse("l"),
    )
    with pytest.raises(ValueError, match="batch_size"):
        emb.embed_many(["a"], ["a"], batch_size=0)
    with pytest.raises(ValueError, match="same length"):
        emb.embed_many(["a", "b"], ["a"])
    with pytest.raises(ValueError, match="same length"):
        emb.embed_many(["a"], ["a"], ascii_texts=["x", "y"])


def test_embedder_ascii_vector() -> None:
    dense = FakeDense()
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(dense_model=dense, sparse_raw_model=raw, sparse_lemma_model=lemma)

    res = emb.embed("Kraków", "kraków", ascii_texts=["Krakow"])

    assert res["bm25_ascii"]["indices"] == [1]
    assert raw.calls == [["Kraków"], ["Krakow"]]


def test_embedder_ascii_defaults_to_text() -> None:
    dense = FakeDense()
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(dense_model=dense, sparse_raw_model=raw, sparse_lemma_model=lemma)

    emb.embed("abc", "abc")

    assert raw.calls == [["abc"], ["abc"]]


pytestmark_requires_fastembed = importlib.util.find_spec("fastembed") is not None


def test_register_bge_m3_adds_to_catalog() -> None:
    if not pytestmark_requires_fastembed:
        pytest.skip("fastembed not installed")
    from fastembed import TextEmbedding

    _register_bge_m3()
    registered = {m.model for m in TextEmbedding._list_supported_models()}
    assert "BAAI/bge-m3" in registered

    _register_bge_m3()  # idempotent, must not raise
