"""CR-32 acceptance: /api/compare over real Qdrant (two test collections).

The two collections hold DIFFERENT verse sets for the same address, so the
merge semantics (both / only-in-1 / only-in-2) are provable; consistency
with /api/chapter and determinism are checked against the real backend.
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

# verse 3 exists only in "snp", verse 4 only in "bg1875"
SNP_XML = (
    '<?xml version="1.0" encoding="UTF-8"?><bible>'
    '<testament name="Old"><book number="1"><chapter number="1">'
    '<verse number="1">Ziemia snp wers jeden.</verse>'
    '<verse number="3">Ziemia snp wers trzy.</verse>'
    "</chapter></book></testament></bible>"
)
BG_XML = (
    '<?xml version="1.0" encoding="UTF-8"?><bible>'
    '<testament name="Old"><book number="1"><chapter number="1">'
    '<verse number="1">Ziemia bg wers jeden.</verse>'
    '<verse number="4">Ziemia bg wers cztery.</verse>'
    "</chapter></book></testament></bible>"
)


@pytest.fixture
def api_app(tmp_path: Path):
    client = QdrantClient(url=QDRANT_URL)
    for collection in (SNP_COLLECTION, BG_COLLECTION):
        if client.collection_exists(collection):
            client.delete_collection(collection)
    snp_xml = tmp_path / "snp.xml"
    snp_xml.write_text(SNP_XML, encoding="utf-8")
    bg_xml = tmp_path / "bg.xml"
    bg_xml.write_text(BG_XML, encoding="utf-8")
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
        collections={"snp": SNP_COLLECTION, "bg1875": BG_COLLECTION},
    )
    yield create_app(service=service, config=config, static_dir=tmp_path)
    for collection in (SNP_COLLECTION, BG_COLLECTION):
        if client.collection_exists(collection):
            client.delete_collection(collection)


def _get(app: Any, path: str, **params: str | int | None) -> tuple[str, dict[str, str], bytes]:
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


def test_cr32_compare_merges_missing_and_shared_verses(api_app) -> None:
    # When
    result = _get_json(api_app, "/api/compare", bible1="snp", bible2="bg1875", book=1, chapter=1)

    # Then
    assert result["status"] == "ok"
    compare = result["compare"]
    assert compare["book_abbr"] == "Rdz"
    assert compare["bible1"] == "snp"
    assert compare["bible2"] == "bg1875"
    # union sorted by verse; per-verse presence flags
    assert [(v["verse"], v["in1"], v["in2"]) for v in compare["verses"]] == [
        (1, True, True),
        (3, True, False),
        (4, False, True),
    ]
    by_verse = {v["verse"]: v for v in compare["verses"]}
    assert by_verse[1]["text1"] == "Ziemia snp wers jeden."
    assert by_verse[1]["text2"] == "Ziemia bg wers jeden."
    assert by_verse[3]["text2"] is None
    assert by_verse[4]["text1"] is None


def test_cr32_compare_is_deterministic_and_matches_chapter(api_app) -> None:
    # When
    first = _get_json(api_app, "/api/compare", bible1="snp", bible2="bg1875", book=1, chapter=1)
    second = _get_json(api_app, "/api/compare", bible1="snp", bible2="bg1875", book=1, chapter=1)
    # Then
    assert first == second  # determinism (Z-S-4)

    # consistency with /api/chapter: text1/text2 come from the same collections
    # When
    chapter_snp = _get_json(api_app, "/api/chapter", book=1, chapter=1, bible="snp")
    chapter_bg = _get_json(api_app, "/api/chapter", book=1, chapter=1, bible="bg1875")
    by_verse = {v["verse"]: v for v in first["compare"]["verses"]}
    # Then
    for verse in chapter_snp["chapter"]["verses"]:
        assert by_verse[verse["verse"]]["text1"] == verse["text"]
    for verse in chapter_bg["chapter"]["verses"]:
        assert by_verse[verse["verse"]]["text2"] == verse["text"]


def test_cr32_bibles_endpoint_lists_all_nine(api_app) -> None:
    # When
    result = _get_json(api_app, "/api/bibles")

    # Then
    assert result["status"] == "ok"
    assert [bible["id"] for bible in result["bibles"]] == [
        "snp", "bg1875", "wujek1599", "poznanska", "tysiaclecia",
        "warszawska", "warszawsko-praska", "nbg", "pubg",
    ]


def test_cr32_books_endpoint_carries_chapter_counts(api_app) -> None:
    # CR-32: the comparison page builds its chapter select from this.
    # When
    result = _get_json(api_app, "/api/books")

    # Then
    by_number = {book["number"]: book for book in result["books"]}
    assert by_number[1]["chapters"] == 50
    assert by_number[19]["chapters"] == 150


def test_cr32_compare_invalid_params_http_400(api_app) -> None:
    # Given / When / Then
    for params in (
        {"bible2": "bg1875", "book": 1, "chapter": 1},  # bible1 missing
        {"bible1": "snp", "bible2": "zla", "book": 1, "chapter": 1},
        {"bible1": "snp", "bible2": "bg1875", "book": 1, "chapter": 99},
        {"bible1": "snp", "bible2": "bg1875", "book": "x", "chapter": 1},
    ):
        status, _, body = _get(api_app, "/api/compare", **params)
        assert status == "400 Bad Request", params
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"
