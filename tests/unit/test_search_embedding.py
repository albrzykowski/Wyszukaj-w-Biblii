"""Query embedder unit tests: lazy loading + model names (CR-21: 2 sparse)."""

from __future__ import annotations

from dataclasses import dataclass

from app.load.lemmatize import MODEL_NAME as LEMMA_MODEL
from app.search.embedding import QueryEmbedder


@dataclass
class _FakeSparse:
    texts_seen: list[list[str]]

    def embed(self, texts: list[str]):
        batch = list(texts)
        self.texts_seen.append(batch)
        for text in batch:
            idx = [ord(c) % 7 for c in text[:3]] or [0]
            vals = [float(len(text)) or 1.0]
            yield _FakeSparseVec(idx, vals)


@dataclass
class _FakeSparseVec:
    indices: list[int]
    values: list[float]


class _FakeLemmatizer:
    def __init__(self) -> None:
        self.seen: list[str] = []

    def lemmatize(self, text: str) -> str:
        self.seen.append(text)
        return " ".join("swiatlosc" if "wiat" in t else t for t in text.split())


def _make_embedder():
    sparse = _FakeSparse(texts_seen=[])
    lemma = _FakeLemmatizer()
    embedder = QueryEmbedder(sparse_model=sparse, lemmatizer=lemma)
    return embedder, sparse, lemma


def test_ws4_embed_query_diacritic_query() -> None:
    embedder, sparse, lemma = _make_embedder()
    qv = embedder.embed_query("  Światłość  ")

    assert qv.normalized == "światłość"
    # lemma model receives the normalized query; feeds forms modes + CR-12
    assert lemma.seen == ["światłość"]
    assert qv.lemma_query == "swiatlosc"
    # sparse called 2 times: raw + lemma (CR-21: bm25_ascii is gone)
    assert sparse.texts_seen == [["światłość"], ["swiatlosc"]]


def test_ws4_sparse_vectors_are_plain_lists() -> None:
    embedder, *_ = _make_embedder()
    qv = embedder.embed_query("światłość")
    for vec in (qv.bm25_raw, qv.bm25_lemma):
        assert isinstance(vec["indices"], list)
        assert isinstance(vec["values"], list)


def test_ws4_default_model_names_match_load_side() -> None:
    embedder = QueryEmbedder(sparse_model=_FakeSparse([]), lemmatizer=_FakeLemmatizer())
    assert embedder._sparse_name == "Qdrant/bm25"
    assert embedder._lemma_model == LEMMA_MODEL


def test_ws4_lazy_loaders_are_used_not_eager() -> None:
    calls: list[str] = []

    def sparse_loader(name: str):
        calls.append(f"sparse:{name}")
        return _FakeSparse(texts_seen=[])

    embedder = QueryEmbedder(sparse_loader=sparse_loader, lemmatizer=_FakeLemmatizer())
    assert calls == []  # no model loading at construction
    embedder.embed_query("światłość")
    assert calls == ["sparse:Qdrant/bm25"]
