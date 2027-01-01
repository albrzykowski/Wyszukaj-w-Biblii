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
            ["--source-file", str(fixtures_dir / "bible_small.xml"), "--bible", "snp"],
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
        collections={"snp": COLLECTION},  # CR-26: test collections, not the real ones
    )
    yield create_app(service=service, config=config, static_dir=tmp_path)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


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


def _get_json(app: Any, path: str, **params: str | int) -> dict[str, Any]:
    _, _, body = _get(app, path, **params)
    return json.loads(body.decode("utf-8"))


def test_acceptance_search_lexical_real_qdrant(api_app) -> None:
    # When
    result = _get_json(api_app, "/api/search", q="Łąka", match="exact")

    # Then
    assert result["status"] == "ok"
    assert result["type"] == "results"
    # D-S-9: the counter describes the same set as the list (1 matching verse).
    assert result["counts"] == {"verses": 1, "fragments": 1}
    assert result["paging"] == {"page": 1, "total_pages": 1}
    item = result["items"][0]
    assert item["label"] == "Ap 22 · 1 trafienie"
    verse = item["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert "badge" not in verse  # CR-21: badges removed
    assert verse["underlines"]  # CR-34: no style field
    assert all(set(u) == {"start", "length"} for u in verse["underlines"])
    # diacritics are significant in exact mode: plain L does not match "Łąka"
    # When
    lower = _get_json(api_app, "/api/search", q="Laka", match="exact")
    # Then
    assert lower["status"] == "no_matches"
    # ...unless ignore_case=true? No: ignore_case relaxes CASE, not ogonki.
    # A query with ogonki but different case works:
    # When
    ic = _get_json(api_app, "/api/search", q="ŁĄKA", match="exact", ignore_case="true")
    # Then
    assert ic["status"] == "ok"
    assert [v["reference"] for i in ic["items"] for v in i["verses"]] == ["Ap 22,21"]
    # the same query WITHOUT ignore_case does not match (case significant)
    # When
    strict = _get_json(api_app, "/api/search", q="ŁĄKA", match="exact")
    # Then
    assert strict["status"] == "no_matches"


def test_acceptance_ascii_match_via_exact_ascii_mode(api_app) -> None:
    # CR-21: the CR-1 asymmetry is gone; folding is a hard, symmetric mode.
    # When
    result = _get_json(api_app, "/api/search", q="Laka", match="exact", ignore_diacritics="true")

    # Then
    assert result["status"] == "ok"
    verse = result["items"][0]["verses"][0]
    assert verse["reference"] == "Ap 22,21"
    assert "badge" not in verse  # CR-21: badges removed
    assert [
        verse["text"][u["start"] : u["start"] + u["length"]]
        for u in verse["underlines"]
    ] == ["Łąka"]
    # case stays significant in exact_ascii: lowercase l does not match
    # When
    cap = _get_json(api_app, "/api/search", q="laska", match="exact", ignore_diacritics="true")
    # Then
    assert cap["status"] == "no_matches"


def test_acceptance_reference_view_ignores_filters(api_app) -> None:
    # When
    result = _get_json(
        api_app, "/api/search", q="Rdz 1,2", match="exact", testament="Nowy Testament", book=66
    )

    # Then
    assert result["status"] == "ok"
    assert result["type"] == "chapter_view"
    assert result["highlight"] == 2
    assert result["notice"] is None
    assert result["chapter"]["book_abbr"] == "Rdz"
    assert [v["verse"] for v in result["chapter"]["verses"]] == [1, 2]


def test_acceptance_invalid_and_out_of_range_references(api_app) -> None:
    # When
    result = _get_json(api_app, "/api/search", q="Rdz 200,1", match="exact")
    # Then
    assert result["status"] == "invalid_ref"

    # When
    result = _get_json(api_app, "/api/search", q="Rdz 1,999", match="exact")
    # Then
    assert result["type"] == "chapter_view"
    assert result["highlight"] is None
    assert result["notice"] == "w tym rozdziale nie ma takiego wersetu"


def test_acceptance_filter_parity_and_chapter_endpoint(api_app) -> None:
    # When
    old = _get_json(
        api_app, "/api/search", q="czysta", match="exact", testament="Stary Testament"
    )
    # Then
    assert old["counts"] == {"verses": 1, "fragments": 1}
    assert old["items"][0]["verses"][0]["reference"] == "Rdz 1,2"

    # When
    chapter = _get_json(api_app, "/api/chapter", book=66, chapter=22)
    # Then
    assert chapter["status"] == "ok"
    assert [v["verse"] for v in chapter["chapter"]["verses"]] == [20, 21]
    assert _get_json(api_app, "/api/chapter", book=66, chapter=99)["status"] == "invalid_ref"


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


def test_cr26_bible_required_on_search_and_chapter(api_app) -> None:
    # CR-26: missing or unknown `bible` -> HTTP 400 (like `match`, CR-23).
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


def test_acceptance_determinism_and_no_matches(api_app) -> None:
    # When
    first = _get_json(api_app, "/api/search", q="życia", match="exact")
    second = _get_json(api_app, "/api/search", q="życia", match="exact")
    # Then
    assert first == second
    assert first["items"][0]["verses"][0]["reference"] == "Rdz 1,1"

    # When
    empty = _get_json(api_app, "/api/search", q="nieobecnesłowo", match="exact")
    # Then
    assert empty["status"] == "no_matches"
    assert empty["suggestions"]


def test_acceptance_cr13_wordless_query_returns_no_matches(api_app) -> None:
    # Given / When / Then
    for query in ("  ,,  ", "---", "???"):
        result = _get_json(api_app, "/api/search", q=query, match="exact")
        assert result["status"] == "no_matches"
        assert result["suggestions"]

    # Punctuation alongside a real word still searches normally — the query
    # "życia." matches the literal "życia." in the fixture (exact is literal).
    # When
    result = _get_json(api_app, "/api/search", q="życia.", match="exact")
    # Then
    assert result["status"] == "ok"


def test_cr19_mode_parameter_rejected_with_http_400(api_app) -> None:
    # When
    status, headers, body = _get(api_app, "/api/search", q="słowo", mode="oba")

    # Then
    assert status == "400 Bad Request"
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "bad_request"
    assert "mode" in data["message"]


def test_cr21_match_parameter_matrix(api_app) -> None:
    # Wzorcowy 9: missing/empty/unknown match and bad ignore_case -> 400.
    # When
    status, _, body = _get(api_app, "/api/search", q="słowo")
    # Then
    assert status == "400 Bad Request"
    assert json.loads(body.decode("utf-8"))["status"] == "bad_request"

    # When / Then
    for bad in ("", "words", "abc"):
        status, _, _ = _get(api_app, "/api/search", q="słowo", match=bad)
        assert status == "400 Bad Request"

    # When / Then
    status, _, _ = _get(api_app, "/api/search", q="słowo", match="forms", ignore_case="true")
    assert status == "400 Bad Request"
    status, _, _ = _get(api_app, "/api/search", q="słowo", match="exact", ignore_case="moze")
    assert status == "400 Bad Request"

    # valid: both modes return 200; options included
    # When / Then
    for mode in ("exact", "forms"):
        status, _, _ = _get(api_app, "/api/search", q="słowo", match=mode)
        assert status == "200 OK"
    status, _, _ = _get(
        api_app, "/api/search", q="słowo", match="exact",
        ignore_case="true", ignore_diacritics="true",
    )
    assert status == "200 OK"
