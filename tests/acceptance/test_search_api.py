"""API-level acceptance tests: real Bottle app + real Qdrant, fixture corpus."""

import io
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest

qdrant_client = pytest.importorskip("qdrant_client")

from qdrant_client import QdrantClient  # noqa: E402

from app.load.cli import main  # noqa: E402
from app.search.api import create_app  # noqa: E402
from app.search.config import SearchConfig  # noqa: E402
from app.search.repository import SearchRepository  # noqa: E402
from app.search.service import SearchService  # noqa: E402
from tests.acceptance.conftest import TEST_COLLECTION as COLLECTION  # noqa: E402
from tests.acceptance.fakes import (  # noqa: E402
    FakeEmbedder,
    FakeLemmatizer,
    FakeQueryEmbedder,
)

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"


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
            collection=COLLECTION,
            logs_dir=tmp_path / "logs",
        )
        == 0
    )
    config = SearchConfig()
    service = SearchService(
        repo=SearchRepository(client, collection=COLLECTION),
        embedder=FakeQueryEmbedder(),
        config=config,
    )
    yield create_app(service=service, config=config, static_dir=tmp_path)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


def _get(app: Any, path: str, **params: str | int) -> tuple[str, dict[str, str], bytes]:
    query = urlencode(params) if params else ""
    environ = {
        "REQUEST_METHOD": "GET",
        "PATH_INFO": path,
        "QUERY_STRING": query,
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
        captured["headers"] = dict(headers)

    body = b"".join(app(environ, start_response))
    return captured["status"], captured["headers"], body


def _get_json(app: Any, path: str, **params: str | int) -> dict[str, Any]:
    _, _, body = _get(app, path, **params)
    return json.loads(body.decode("utf-8"))


def test_acceptance_search_lexical_real_qdrant(api_app) -> None:
    result = _get_json(api_app, "/api/search", q="łaska")

    assert result["status"] == "ok"
    assert result["type"] == "results"
    # D-S-9: the counter describes the same set as the list (1 matching verse).
    assert result["counts"] == {"verses": 1, "fragments": 1}
    assert result["paging"] == {"page": 1, "total_pages": 1}
    item = result["items"][0]
    assert item["label"] == "Ap 22 · 1 trafienie"
    verse = item["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert verse["badge"] == "słowa"
    assert [u["style"] for u in verse["underlines"]] == ["full"]


def test_acceptance_ascii_fallback_and_dotted_underline(api_app) -> None:
    result = _get_json(api_app, "/api/search", q="laska")

    assert result["status"] == "ok"
    verse = result["items"][0]["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert verse["badge"] == "słowa"
    assert [
        (u["style"], verse["text"][u["start"] : u["start"] + u["length"]])
        for u in verse["underlines"]
    ] == [("dotted", "Łaska")]


def test_acceptance_reference_view_ignores_filters(api_app) -> None:
    result = _get_json(
        api_app, "/api/search", q="Rdz 1,2", testament="Nowy Testament", book=66
    )

    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] == 2
    assert result["notice"] is None
    assert result["chapter"]["book_abbr"] == "Rdz"
    assert [v["verse"] for v in result["chapter"]["verses"]] == [1, 2]


def test_acceptance_invalid_and_out_of_range_references(api_app) -> None:
    assert _get_json(api_app, "/api/search", q="Rdz 200,1")["status"] == "invalid_ref"

    result = _get_json(api_app, "/api/search", q="Rdz 1,999")
    assert result["type"] == "chapter_view"
    assert result["highlight"] is None
    assert result["notice"] == "w tym rozdziale nie ma takiego wersetu"


def test_acceptance_filter_parity_and_chapter_endpoint(api_app) -> None:
    old = _get_json(api_app, "/api/search", q="była", testament="Stary Testament")
    assert old["counts"] == {"verses": 1, "fragments": 1}
    assert old["items"][0]["verses"][0]["reference"] == "Rdz 1,2"

    chapter = _get_json(api_app, "/api/chapter", book=66, chapter=22)
    assert chapter["status"] == "ok"
    assert [v["verse"] for v in chapter["chapter"]["verses"]] == [20, 21]
    assert _get_json(api_app, "/api/chapter", book=66, chapter=99)["status"] == "invalid_ref"


def test_acceptance_determinism_and_no_matches(api_app) -> None:
    first = _get_json(api_app, "/api/search", q="słowo")
    second = _get_json(api_app, "/api/search", q="słowo")
    assert first == second
    assert first["items"][0]["verses"][0]["reference"] == "Rdz 1,1"

    empty = _get_json(api_app, "/api/search", q="nieobecneysłowo")
    assert empty["status"] == "no_matches"
    assert empty["suggestions"]


def test_acceptance_cr13_wordless_query_returns_no_matches(api_app) -> None:
    for query in ("  ,,  ", "---", "???"):
        result = _get_json(api_app, "/api/search", q=query)
        assert result["status"] == "no_matches"
        assert result["suggestions"]

    # Punctuation alongside a real word still searches normally.
    result = _get_json(api_app, "/api/search", q="słowo!")
    assert result["status"] == "ok"


def test_cr19_mode_parameter_rejected_with_http_400(api_app) -> None:
    status, headers, body = _get(api_app, "/api/search", q="słowo", mode="oba")

    assert status == "400 Bad Request"
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "bad_request"
    assert "mode" in data["message"]
