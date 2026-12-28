from __future__ import annotations

from dataclasses import dataclass

from app.load.embeddings import DENSE_MODEL
from app.load.lemmatize import MODEL_NAME as LEMMA_MODEL
from app.search.embedding import QueryEmbedder


@dataclass
class _FakeDense:
    name: str | None = None
    texts: list[str] | None = None

    def embed(self, texts: list[str]):
        self.texts = list(texts)
        # one vector per input text
        for _ in texts:
            yield [0.1, 0.2, 0.3]


@dataclass
class _FakeSparse:
    texts_seen: list[list[str]]

    def embed(self, texts: list[str]):
        batch = list(texts)
        self.texts_seen.append(batch)
        for text in batch:
            # deterministic pseudo-vector derived from text content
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
        # minimal stand-in for spaCy lemmatization in tests
        return " ".join("swiatlosc" if "wiat" in t else t for t in text.split())


def _make_embedder():
    dense = _FakeDense()
    sparse = _FakeSparse(texts_seen=[])
    lemma = _FakeLemmatizer()
    embedder = QueryEmbedder(dense_model=dense, sparse_model=sparse, lemmatizer=lemma)
    return embedder, dense, sparse, lemma


def test_ws4_embed_query_diacritic_query() -> None:
    embedder, dense, sparse, lemma = _make_embedder()
    qv = embedder.embed_query("  Światłość  ")

    assert qv.normalized == "światłość"
    assert qv.has_diacritics is True
    assert qv.ascii_query == "swiatlosc"
    # CR-14: the DENSE model receives the ORIGINAL (trimmed, case-kept) text.
    assert qv.dense == [0.1, 0.2, 0.3]
    assert dense.texts == ["Światłość"]
    # lemma model receives normalized query; its result feeds CR-12 underlines
    assert lemma.seen == ["światłość"]
    assert qv.lemma_query == "swiatlosc"
    # sparse called 3 times: raw, lemma, ascii (lemma gets lemmatized text)
    assert sparse.texts_seen == [["światłość"], ["swiatlosc"], ["swiatlosc"]]


def test_ws4_embed_query_no_diacritic_query() -> None:
    embedder, _dense, sparse, lemma = _make_embedder()
    qv = embedder.embed_query("swiatlosc")

    assert qv.normalized == "swiatlosc"
    assert qv.has_diacritics is False
    assert qv.ascii_query == "swiatlosc"
    assert lemma.seen == ["swiatlosc"]
    # ascii uses folded (same here) text
    assert sparse.texts_seen[2] == ["swiatlosc"]


def test_ws4_embed_query_mixed_diacritic_treated_as_precise() -> None:
    # W-S-3: one diacritic makes the whole query precise.
    embedder, _dense, _sparse, _lemma = _make_embedder()
    qv = embedder.embed_query("laska i pokoj")
    assert qv.has_diacritics is False
    qv2 = embedder.embed_query("łaska i pokoj")
    assert qv2.has_diacritics is True
    assert qv2.ascii_query == "laska i pokoj"


def test_ws4_sparse_vectors_are_plain_lists() -> None:
    embedder, *_ = _make_embedder()
    qv = embedder.embed_query("światłość")
    for vec in (qv.bm25_raw, qv.bm25_lemma, qv.bm25_ascii):
        assert isinstance(vec["indices"], list)
        assert isinstance(vec["values"], list)


def test_ws4_default_model_names_match_load_side() -> None:
    embedder = QueryEmbedder(
        dense_model=_FakeDense(), sparse_model=_FakeSparse([]), lemmatizer=_FakeLemmatizer()
    )
    assert embedder._dense_name == DENSE_MODEL
    assert embedder._lemma_model == LEMMA_MODEL


def test_ws4_lazy_loaders_are_used_not_eager() -> None:
    calls: list[str] = []

    def dense_loader(name: str):
        calls.append(f"dense:{name}")
        return _FakeDense(name=name)

    def sparse_loader(name: str):
        calls.append(f"sparse:{name}")
        return _FakeSparse(texts_seen=[])

    embedder = QueryEmbedder(
        dense_loader=dense_loader, sparse_loader=sparse_loader, lemmatizer=_FakeLemmatizer()
    )
    assert calls == []  # no model loading at construction
    embedder.embed_query("światłość")
    assert calls == [f"dense:{DENSE_MODEL}", "sparse:Qdrant/bm25"]
