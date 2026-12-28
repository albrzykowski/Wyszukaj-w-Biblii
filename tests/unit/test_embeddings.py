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
    raw = FakeSparse("raw")
    lemma = FakeSparse("lemma")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=lemma)

    res = emb.embed("Na początku było słowo.", "na początek być słowo")

    assert res["bm25_raw"]["indices"] == [1]
    assert res["bm25_raw"]["values"] == [1.0]
    assert res["bm25_lemma"]["indices"] == [1]
    assert raw.calls == [["Na początku było słowo."], ["Na początku było słowo."]]
    assert lemma.calls == [["na początek być słowo"]]


def test_embedder_batch() -> None:
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    res = emb.embed_many(["a", "b"], ["a2", "b2"])
    assert len(res) == 2
    assert res[1]["bm25_raw"]["indices"] == [2]


def test_embedder_batches_in_chunks_preserving_order() -> None:
    raw = FakeSparse("r")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=FakeSparse("l"))

    texts = [f"t{i}" for i in range(5)]
    res = emb.embed_many(texts, [t.upper() for t in texts], batch_size=2)

    assert len(res) == 5
    assert res[4]["bm25_raw"]["indices"] == [1]  # last chunk has 1 item, local numbering restarts
    # raw is called twice per chunk: once for text, once for ascii (defaults to text)
    assert raw.calls == [
        ["t0", "t1"],
        ["t0", "t1"],
        ["t2", "t3"],
        ["t2", "t3"],
        ["t4"],
        ["t4"],
    ]


def test_embedder_parallel_default() -> None:
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    assert emb._parallel >= 1


def test_embedder_batch_size_validation() -> None:
    emb = Embedder(sparse_raw_model=FakeSparse("r"), sparse_lemma_model=FakeSparse("l"))
    with pytest.raises(ValueError, match="batch_size"):
        emb.embed_many(["a"], ["a"], batch_size=0)
    with pytest.raises(ValueError, match="same length"):
        emb.embed_many(["a", "b"], ["a"])
    with pytest.raises(ValueError, match="same length"):
        emb.embed_many(["a"], ["a"], ascii_texts=["x", "y"])


def test_embedder_ascii_vector() -> None:
    raw = FakeSparse("raw")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=FakeSparse("lemma"))

    res = emb.embed("Kraków", "kraków", ascii_texts=["Krakow"])

    assert res["bm25_ascii"]["indices"] == [1]
    assert raw.calls == [["Kraków"], ["Krakow"]]


def test_embedder_ascii_defaults_to_text() -> None:
    raw = FakeSparse("raw")
    emb = Embedder(sparse_raw_model=raw, sparse_lemma_model=FakeSparse("lemma"))

    emb.embed("abc", "abc")

    assert raw.calls == [["abc"], ["abc"]]
