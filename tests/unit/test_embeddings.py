import pytest

from app.load.embeddings import Embedder


class FakeSparse:
    def __init__(self, tag: str):
        self.tag = tag
        self.calls: list[list[str]] = []

    def embed(self, texts):
        self.calls.append(list(texts))
        for i, _ in enumerate(texts, 1):
            yield type("SV", (), {"indices": [i], "values": [float(i)]})()


def test_embedder_returns_named_vectors() -> None:
    # Given
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=lemma)

    # When
    res = emb.embed("Ziemia była pełna życia.", "ziemia być pełny życie")

    # Then
    assert res["bm25_raw"]["indices"] == [1]
    assert res["bm25_raw"]["values"] == [1.0]
    assert res["bm25_lemma"]["indices"] == [1]
    assert raw.calls == [["Ziemia była pełna życia."]]
    assert lemma.calls == [["ziemia być pełny życie"]]


def test_embedder_batch() -> None:
    # Given
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    # When
    res = emb.embed_many(["a", "b"], ["a2", "b2"])
    # Then
    assert len(res) == 2
    assert res[1]["bm25_raw"]["indices"] == [2]


def test_embedder_batches_in_chunks_preserving_order() -> None:
    # Given
    raw = FakeSparse("r")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=FakeSparse("l"))

    texts = [f"t{i}" for i in range(5)]
    # When
    res = emb.embed_many(texts, [t.upper() for t in texts], batch_size=2)

    # Then
    assert len(res) == 5
    assert res[4]["bm25_raw"]["indices"] == [1]  # last chunk has 1 item, local numbering restarts
    # one raw call per chunk (CR-21: no separate ascii pass)
    assert raw.calls == [
        ["t0", "t1"],
        ["t2", "t3"],
        ["t4"],
    ]


def test_embedder_parallel_default() -> None:
    # Given / When
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    # Then
    assert emb._parallel >= 1


def test_embedder_batch_size_validation() -> None:
    # Given
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    # When / Then
    with pytest.raises(ValueError, match="batch_size"):
        emb.embed_many(["a"], ["a"], batch_size=0)
    with pytest.raises(ValueError, match="same length"):
        emb.embed_many(["a", "b"], ["a"])


def test_cr21_embedder_returns_two_sparse_vectors_only() -> None:
    # Given
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=lemma)

    # When
    res = emb.embed("Kraków", "kraków")

    # Then
    assert set(res) == {"bm25_raw", "bm25_lemma"}  # CR-21: bm25_ascii removed
    assert res["bm25_raw"]["indices"] == [1]
    assert raw.calls == [["Kraków"]]  # one call per sparse space, no ascii pass
    assert lemma.calls == [["kraków"]]
