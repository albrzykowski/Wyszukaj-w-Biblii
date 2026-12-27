import io
import json
import math
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest
from fastembed import SparseTextEmbedding
from qdrant_client import QdrantClient

from app.load.ascii_fold import fold
from app.load.cli import main
from app.load.store import BM25_ASCII, BM25_LEMMA, BM25_RAW, COLLECTION, DENSE_NAME
from app.search.api import create_app
from app.search.config import SearchConfig
from app.search.embedding import QueryVectors
from app.search.repository import SearchRepository
from app.search.rerank import NullReranker
from app.search.service import SearchService

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"
_WORD = re.compile(r"\w+")
# Real BM25 tokenizer/IDF weights (same as production), deterministic and cached.
_BM25 = SparseTextEmbedding(model_name="Qdrant/bm25")


def _token_index(token: str) -> int:
    return int.from_bytes(token.encode(), "big") % 1024


def _sparse(text: str) -> dict[str, list]:
    emb = next(iter(_BM25.embed([text])))
    return {
        "indices": [int(i) for i in emb.indices],
        "values": [float(v) for v in emb.values],
    }


def _dense(text: str) -> list[float]:
    vec = [0.0] * 1024
    for token in _WORD.findall(text.lower()):
        vec[_token_index(token)] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class FakeLemmatizer:
    def lemmatize(self, text: str) -> str:
        return text.lower()


class FakeEmbedder:
    def embed_many(self, texts, lemmas, ascii_texts=None, *, batch_size=128, parallel=None):
        return [
            {
                DENSE_NAME: _dense(text),
                BM25_RAW: _sparse(text),
                BM25_LEMMA: _sparse(lemma),
                BM25_ASCII: _sparse(ascii_texts[idx] if ascii_texts else text),
            }
            for idx, (text, lemma) in enumerate(zip(texts, lemmas, strict=True))
        ]


class FakeQueryEmbedder:
    def embed_query(self, text: str) -> QueryVectors:
        normalized = text.strip().lower()
        return QueryVectors(
            normalized=normalized,
            has_diacritics=fold(normalized) != normalized,
            dense=_dense(normalized),
            bm25_raw=_sparse(normalized),
            bm25_lemma=_sparse(normalized),
            bm25_ascii=_sparse(fold(normalized)),
            ascii_query=fold(normalized),
        )


@pytest.fixture
def api_app(tmp_path: Path, fixtures_dir: Path):
    client = QdrantClient(url=QDRANT_URL)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    assert (
        main(
            ["--source-file", str(fixtures_dir / "bible_small.xml")],
            qdrant_url=QDRANT_URL,
            lemmatizer=FakeLemmatizer(),
            embedder=FakeEmbedder(),
            logs_dir=tmp_path / "logs",
        )
        == 0
    )
    config = SearchConfig()
    service = SearchService(
        repo=SearchRepository(client),
        embedder=FakeQueryEmbedder(),
        reranker=NullReranker(),
        config=config,
    )
    yield create_app(service=service, config=config, static_dir=tmp_path)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


def _get(app: Any, path: str, **params: str | int) -> dict[str, Any]:
    environ = {
        "REQUEST_METHOD": "GET",
        "PATH_INFO": path,
        "QUERY_STRING": urlencode(params) if params else "",
        "SERVER_NAME": "localhost",
        "SERVER_PORT": "80",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(b""),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    captured: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]], exc_info: Any = None) -> None:
        captured["status"] = status

    body = b"".join(app(environ, start_response))
    assert captured["status"] == "200 OK"
    return json.loads(body.decode("utf-8"))


def test_acceptance_search_oba_real_qdrant(api_app) -> None:
    result = _get(api_app, "/api/search", q="łaska", mode="oba")

    assert result["status"] == "ok"
    assert result["type"] == "results"
    assert result["counts"] == {"verses": 4, "fragments": 1}
    assert result["paging"] == {"page": 1, "total_pages": 1}
    item = result["items"][0]
    assert item["label"] == "Ap 22 · 1 trafienie"
    verse = item["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert verse["badge"] == "oba"
    assert [u["style"] for u in verse["underlines"]] == ["full"]


def test_acceptance_ascii_fallback_and_dotted_underline(api_app) -> None:
    result = _get(api_app, "/api/search", q="laska", mode="słowa")

    assert result["status"] == "ok"
    verse = result["items"][0]["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert verse["badge"] == "słowa"
    assert [
        (u["style"], verse["text"][u["start"] : u["start"] + u["length"]])
        for u in verse["underlines"]
    ] == [("dotted", "Łaska")]


def test_acceptance_reference_view_ignores_filters(api_app) -> None:
    result = _get(
        api_app, "/api/search", q="Rdz 1,2", mode="oba", testament="Nowy Testament", book=66
    )

    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] == 2
    assert result["notice"] is None
    assert result["chapter"]["book_abbr"] == "Rdz"
    assert [v["verse"] for v in result["chapter"]["verses"]] == [1, 2]


def test_acceptance_invalid_and_out_of_range_references(api_app) -> None:
    assert _get(api_app, "/api/search", q="Rdz 200,1")["status"] == "invalid_ref"

    result = _get(api_app, "/api/search", q="Rdz 1,999")
    assert result["type"] == "chapter_view"
    assert result["highlight"] is None
    assert result["notice"] == "w tym rozdziale nie ma takiego wersetu"


def test_acceptance_filter_parity_and_chapter_endpoint(api_app) -> None:
    old = _get(api_app, "/api/search", q="była", mode="słowa", testament="Stary Testament")
    assert old["counts"] == {"verses": 2, "fragments": 1}
    assert old["items"][0]["verses"][0]["reference"] == "Rdz 1,2"

    chapter = _get(api_app, "/api/chapter", book=66, chapter=22)
    assert chapter["status"] == "ok"
    assert [v["verse"] for v in chapter["chapter"]["verses"]] == [20, 21]
    assert _get(api_app, "/api/chapter", book=66, chapter=99)["status"] == "invalid_ref"


def test_acceptance_determinism_and_no_matches(api_app) -> None:
    first = _get(api_app, "/api/search", q="słowo", mode="oba")
    second = _get(api_app, "/api/search", q="słowo", mode="oba")
    assert first == second
    assert first["items"][0]["verses"][0]["reference"] == "Rdz 1,1"

    empty = _get(api_app, "/api/search", q="nieobecneysłowo", mode="słowa")
    assert empty["status"] == "no_matches"
    assert empty["suggestions"]
