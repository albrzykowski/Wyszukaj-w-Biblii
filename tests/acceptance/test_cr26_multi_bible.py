"""CR-26 acceptance: multi-Bible search (one Qdrant collection per translation).

Real entrypoints (CLI + Bottle app via create_app) + real Qdrant; ML models
are deterministic fakes. Two small per-test corpora make the isolation
provable: the same verse address holds different text in each collection.
Test collections are used (never the real bible_snp / bible_bg1875).
"""

from __future__ import annotations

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
from tests.acceptance.fakes import (  # noqa: E402
    FakeEmbedder,
    FakeLemmatizer,
    FakeQueryEmbedder,
)

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"
SNP_COLLECTION = "bible_snp_test"
BG_COLLECTION = "bible_bg1875_test"

SNP_XML = (
    '<?xml version="1.0" encoding="UTF-8"?><bible>'
    '<testament name="Old"><book number="1"><chapter number="1">'
    '<verse number="1">Ziemia snp była pusta.</verse>'
    "</chapter></book></testament>"
    '<testament name="New"><book number="66"><chapter number="22">'
    '<verse number="21">Łąka snp.</verse>'
    "</chapter></book></testament></bible>"
)
BG_XML = (
    '<?xml version="1.0" encoding="UTF-8"?><bible>'
    '<testament name="Old"><book number="1"><chapter number="1">'
    '<verse number="1">Ziemia bg1875 była pusta.</verse>'
    "</chapter></book></testament>"
    '<testament name="New"><book number="66"><chapter number="22">'
    '<verse number="21">Łąka bg1875.</verse>'
    "</chapter></book></testament></bible>"
)


def _write(tmp_path: Path, name: str, xml: str) -> Path:
    path = tmp_path / name
    path.write_text(xml, encoding="utf-8")
    return path


@pytest.fixture
def api_app(tmp_path: Path):
    client = QdrantClient(url=QDRANT_URL)
    for collection in (SNP_COLLECTION, BG_COLLECTION):
        if client.collection_exists(collection):
            client.delete_collection(collection)

    snp_xml = _write(tmp_path, "snp.xml", SNP_XML)
    bg_xml = _write(tmp_path, "bg.xml", BG_XML)
    logs = tmp_path / "logs"
    for source, bible, collection in (
        (snp_xml, "snp", SNP_COLLECTION),
        (bg_xml, "bg1875", BG_COLLECTION),
    ):
        assert (
            main(
                ["--source-file", str(source), "--bible", bible],
                qdrant_url=QDRANT_URL,
                lemmatizer=FakeLemmatizer(),
                embedder=FakeEmbedder(),
                collection=collection,
                logs_dir=logs,
            )
            == 0
        )

    config = SearchConfig()
    service = SearchService(
        repo=SearchRepository(client, collection=SNP_COLLECTION),
        embedder=FakeQueryEmbedder(),
        config=config,
        # CR-26 under test: bible id -> its own collection (test instances).
        collections={"snp": SNP_COLLECTION, "bg1875": BG_COLLECTION},
    )
    yield create_app(service=service, config=config, static_dir=tmp_path)
    for collection in (SNP_COLLECTION, BG_COLLECTION):
        if client.collection_exists(collection):
            client.delete_collection(collection)


def _get(app: Any, path: str, **params: str | int | None) -> tuple[str, dict[str, str], bytes]:
    # The GUI always sends `bible` (CR-26); tests pass bible=None to omit it.
    if path in ("/api/search", "/api/chapter") and "bible" not in params:
        params["bible"] = "snp"
    query = urlencode({k: v for k, v in params.items() if v is not None}) if params else ""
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


def _get_json(app: Any, path: str, **params: str | int | None) -> dict[str, Any]:
    _, _, body = _get(app, path, **params)
    return json.loads(body.decode("utf-8"))


def test_cr26_bibles_endpoint_lists_the_registry(api_app) -> None:
    # When
    result = _get_json(api_app, "/api/bibles")

    # Then
    assert result["status"] == "ok"
    # CR-32: the registry lists all nine bibles (snp first)
    assert [bible["id"] for bible in result["bibles"]] == [
        "snp", "bg1875", "wujek1599", "poznanska", "tysiaclecia",
        "warszawska", "warszawsko-praska", "nbg", "pubg",
    ]
    assert result["bibles"][0] == {"id": "snp", "name": "Biblia SNP 2018"}


def test_cr26_load_puts_bible_id_in_every_payload(api_app) -> None:
    # Given
    client = QdrantClient(url=QDRANT_URL)
    # When / Then
    for collection, bible_id in ((SNP_COLLECTION, "snp"), (BG_COLLECTION, "bg1875")):
        points, _ = client.scroll(collection_name=collection, limit=100)
        assert len(points) == 2
        assert all(point.payload["bible"] == bible_id for point in points)


def test_cr26_search_is_isolated_per_bible(api_app) -> None:
    # When
    snp = _get_json(api_app, "/api/search", q="snp", match="exact")
    # Then
    assert snp["status"] == "ok"
    assert snp["counts"] == {"verses": 2, "fragments": 2}
    # RRF may tie; only the SET of hits is deterministic here
    assert sorted(v["reference"] for i in snp["items"] for v in i["verses"]) == [
        "Ap 22,21",
        "Rdz 1,1",
    ]

    # the same query in the other translation finds nothing (own collection)
    # When
    bg = _get_json(api_app, "/api/search", q="snp", match="exact", bible="bg1875")
    # Then
    assert bg["status"] == "no_matches"

    # When
    bg_hit = _get_json(api_app, "/api/search", q="bg1875", match="exact", bible="bg1875")
    # Then
    assert bg_hit["status"] == "ok"
    assert bg_hit["counts"]["verses"] == 2


def test_cr26_chapter_reads_the_selected_collection(api_app) -> None:
    # When
    snp = _get_json(api_app, "/api/chapter", book=1, chapter=1)
    bg = _get_json(api_app, "/api/chapter", book=1, chapter=1, bible="bg1875")

    # Then
    assert snp["chapter"]["verses"][0]["text"] == "Ziemia snp była pusta."
    assert bg["chapter"]["verses"][0]["text"] == "Ziemia bg1875 była pusta."


def test_cr26_reference_view_uses_the_selected_bible(api_app) -> None:
    # When
    snp = _get_json(api_app, "/api/search", q="Rdz 1,1", match="exact")
    bg = _get_json(api_app, "/api/search", q="Rdz 1,1", match="exact", bible="bg1875")

    # Then
    assert snp["type"] == "chapter_view"
    assert snp["chapter"]["verses"][0]["text"] == "Ziemia snp była pusta."
    assert bg["chapter"]["verses"][0]["text"] == "Ziemia bg1875 była pusta."


def test_cr26_bible_required_and_unknown_give_http_400(api_app) -> None:
    # Given / When / Then
    for path, params in (
        ("/api/search", {"q": "słowo", "match": "exact", "bible": None}),
        ("/api/chapter", {"book": 1, "chapter": 1, "bible": None}),
        ("/api/search", {"q": "słowo", "match": "exact", "bible": "nieznana"}),
        ("/api/chapter", {"book": 1, "chapter": 1, "bible": "nieznana"}),
    ):
        status, _, body = _get(api_app, path, **params)
        assert status == "400 Bad Request", (path, params)
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"


def test_cr26_determinism_per_bible(api_app) -> None:
    # When
    first = _get_json(api_app, "/api/search", q="Ziemia", match="exact", bible="bg1875")
    second = _get_json(api_app, "/api/search", q="Ziemia", match="exact", bible="bg1875")
    # Then
    assert first == second
    assert first["status"] == "ok"


def test_cr26_skip_and_rebuild_are_per_bible(api_app, tmp_path: Path, capsys) -> None:
    # Given
    client = QdrantClient(url=QDRANT_URL)
    snp_xml = _write(tmp_path, "snp.xml", SNP_XML)
    logs = tmp_path / "logs2"

    # same source + same bible -> skip (doc_hash unchanged)
    # When / Then
    assert (
        main(
            ["--source-file", str(snp_xml), "--bible", "snp"],
            qdrant_url=QDRANT_URL,
            lemmatizer=FakeLemmatizer(),
            embedder=FakeEmbedder(),
            collection=SNP_COLLECTION,
            logs_dir=logs,
        )
        == 0
    )
    assert "pominięto" in capsys.readouterr().out

    # --force rebuilds ONLY the snp collection; bg1875 stays untouched
    # Given
    before = client.count(BG_COLLECTION, exact=True).count
    # When / Then
    assert (
        main(
            ["--source-file", str(snp_xml), "--bible", "snp", "--force"],
            qdrant_url=QDRANT_URL,
            lemmatizer=FakeLemmatizer(),
            embedder=FakeEmbedder(),
            collection=SNP_COLLECTION,
            logs_dir=logs,
        )
        == 0
    )
    capsys.readouterr()
    assert client.count(SNP_COLLECTION, exact=True).count == 2
    assert client.count(BG_COLLECTION, exact=True).count == before == 2
