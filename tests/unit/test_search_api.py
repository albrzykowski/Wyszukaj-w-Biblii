from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest

bottle = pytest.importorskip("bottle")

from app.search.api import create_app  # noqa: E402
from app.search.service import book_list  # noqa: E402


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


class _StubService:
    def __init__(self) -> None:
        self.search_calls: list[dict[str, Any]] = []
        self.chapter_calls: list[dict[str, Any]] = []
        self.crash = False

    def search(self, **kwargs: Any) -> dict[str, Any]:
        self.search_calls.append(kwargs)
        # Mirror the real service contract (ISSUE-1): invalid parameters raise.
        if "mode" in kwargs:
            raise AssertionError("mode must not reach the service (CR-19)")
        testament = kwargs.get("testament")
        if testament and testament not in {"Stary Testament", "Nowy Testament"}:
            raise ValueError(f"unknown testament filter: {testament}")
        page = str(kwargs.get("page", "1") or "1")
        if not page.isdigit() or int(page) < 1:
            raise ValueError(f"invalid page number: {kwargs.get('page')}")
        if self.crash:
            raise RuntimeError("unhandled")
        if "Rdz" in kwargs["query"]:
            return {
                "status": "ok",
                "type": "chapter_view",
                "chapter": {
                    "book_abbr": "Rdz",
                    "chapter": 1,
                    "verses": [{"verse": 3, "text": "światłość"}],
                },
                "highlight": 3,
                "notice": None,
            }
        return {
            "status": "ok",
            "type": "results",
            "items": [],
            "counts": {"verses": 0, "fragments": 0},
            "paging": {"page": 1, "total_pages": 1},
        }

    def chapter(self, **kwargs: Any) -> dict[str, Any]:
        self.chapter_calls.append(kwargs)
        return {"status": "ok", "chapter": {"book_number": 1, "chapter": 1, "verses": []}}

    def books(self) -> list[dict[str, Any]]:
        return book_list()


def _app(tmp_path: Path):
    service = _StubService()
    (tmp_path / "index.html").write_text("<html>GUI</html>", encoding="utf-8")
    (tmp_path / "app.js").write_text("console.log('ok');", encoding="utf-8")
    return create_app(service=service, static_dir=tmp_path), service


def test_ds1_get_search_passes_params_and_returns_utf8_json(tmp_path: Path) -> None:
    app, service = _app(tmp_path)

    status, headers, body = _get(
        app,
        "/api/search",
        q="Rdz 1,3",
        testament="Stary Testament",
        book=1,
        page=2,
    )

    assert status == "200 OK"
    assert "application/json" in headers["Content-Type"]
    assert "światłość".encode() in body
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "ok"
    assert data["type"] == "chapter_view"
    assert service.search_calls == [
        {
            "query": "Rdz 1,3",
            "testament": "Stary Testament",
            "book": "1",
            "page": "2",
        }
    ]


def test_ds1_get_chapter_and_error_states_stay_http_200(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    status, _, body = _get(app, "/api/chapter", book=1, chapter=1)
    assert status == "200 OK"
    assert json.loads(body.decode("utf-8"))["status"] == "ok"
    assert service.chapter_calls == [{"book": "1", "chapter": "1"}]


def test_ds1_unhandled_crash_is_http_500_json(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    service.crash = True

    status, headers, body = _get(app, "/api/search", q="światło")

    assert status == "500 Internal Server Error"
    assert "application/json" in headers["Content-Type"]
    assert json.loads(body.decode("utf-8"))["status"] == "error"


def test_q3_static_gui_served_from_same_app(tmp_path: Path) -> None:
    app, _ = _app(tmp_path)

    status, headers, body = _get(app, "/")
    assert status == "200 OK"
    assert b"<html>GUI</html>" in body
    # BUG-1: an updated GUI must never come from the browser cache.
    assert headers.get("Cache-Control") == "no-cache"

    status, headers, body = _get(app, "/static/app.js")
    assert status == "200 OK"
    assert b"console.log" in body
    assert headers.get("Cache-Control") == "no-cache"


def test_books_endpoint_serves_book_table(tmp_path: Path) -> None:
    app, service = _app(tmp_path)

    status, _, body = _get(app, "/api/books")

    assert status == "200 OK"
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "ok"
    assert len(data["books"]) == 66
    assert data["books"][0]["abbr"] == "Rdz"


def test_issue1_invalid_params_return_http_400_json(tmp_path: Path) -> None:
    app, _ = _app(tmp_path)

    status, _, body = _get(app, "/api/search", q="x", testament="nieznany")
    assert status == "400 Bad Request"
    assert json.loads(body.decode("utf-8"))["status"] == "bad_request"


def test_cr19_mode_parameter_is_rejected_with_http_400(tmp_path: Path) -> None:
    # CR-19: the mode switch is gone; stale links fail loudly (no silent
    # remapping), and the request never reaches the service.
    app, service = _app(tmp_path)

    for mode in ("oba", "sens", "SŁOWA", "bogus"):
        status, headers, body = _get(app, "/api/search", q="x", mode=mode)
        assert status == "400 Bad Request"
        assert "application/json" in headers["Content-Type"]
        data = json.loads(body.decode("utf-8"))
        assert data["status"] == "bad_request"
        assert data["message"]
    assert service.search_calls == []


def test_issue3_overlong_query_returns_http_400(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    long_query = "a" * 501

    status, headers, body = _get(app, "/api/search", q=long_query)

    assert status == "400 Bad Request"
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "bad_request"
    assert "500" in data["message"]
    assert service.search_calls == []  # rejected before the service runs

    status, _, _ = _get(app, "/api/search", q="a" * 500)
    assert status == "200 OK"  # the limit is inclusive


def test_issue4_invalid_page_returns_http_400(tmp_path: Path) -> None:
    app, service = _app(tmp_path)

    status, _, body = _get(app, "/api/search", q="x", page="abc")
    assert status == "400 Bad Request"
    assert json.loads(body.decode("utf-8"))["status"] == "bad_request"

    status, _, _ = _get(app, "/api/search", q="x", page="0")
    assert status == "400 Bad Request"

    status, _, _ = _get(app, "/api/search", q="x", page="2")
    assert status == "200 OK"
    assert service.search_calls[-1]["page"] == "2"


def test_issue5_page_links_an_inline_favicon(tmp_path: Path) -> None:
    app, _ = _app(tmp_path)
    (tmp_path / "index.html").write_text(
        (Path(__file__).resolve().parents[2] / "app/search/static/index.html").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )

    _, _, body = _get(app, "/")

    assert b'rel="icon"' in body
    assert b"data:image/svg+xml" in body  # no /favicon.ico request -> no 404
