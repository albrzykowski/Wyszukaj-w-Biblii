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


def _parse_stub_bool(value: Any, name: str) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text not in ("true", "false"):
        raise ValueError(f"invalid {name} value: {value}")
    return text == "true"


class _StubService:
    def __init__(self) -> None:
        self.search_calls: list[dict[str, Any]] = []
        self.chapter_calls: list[dict[str, Any]] = []
        self.compare_calls: list[dict[str, Any]] = []
        self.crash = False
        self.known_bibles = {"snp", "bg1875"}

    def _validate_bible(self, kwargs: dict[str, Any]) -> str:
        bible = (kwargs.get("bible") or "").strip().lower()
        if not bible:
            raise ValueError("missing required parameter: bible")
        if bible not in self.known_bibles:
            raise ValueError(f"unknown bible: {kwargs.get('bible')}")
        return bible

    def _validate_match(self, kwargs: dict[str, Any]) -> str:
        if "mode" in kwargs:
            raise AssertionError("mode must not reach the service (CR-19)")
        match = (kwargs.get("match") or "").strip().lower()
        if match not in {"exact", "forms"}:
            raise ValueError(f"unknown match mode: {kwargs.get('match')}")
        return match

    def _validate_opts(self, kwargs: dict[str, Any], match: str) -> None:
        ignore_case = _parse_stub_bool(kwargs.get("ignore_case", False), "ignore_case")
        if ignore_case and match != "exact":
            raise ValueError("ignore_case is only allowed with match=exact")
        ignore_diacritics = _parse_stub_bool(
            kwargs.get("ignore_diacritics", False), "ignore_diacritics"
        )
        if ignore_diacritics and match != "exact":
            raise ValueError("ignore_diacritics is only allowed with match=exact")

    def _validate_filters(self, kwargs: dict[str, Any]) -> None:
        testament = kwargs.get("testament")
        if testament and testament not in {"Stary Testament", "Nowy Testament"}:
            raise ValueError(f"unknown testament filter: {testament}")
        page = str(kwargs.get("page", "1") or "1")
        if not page.isdigit() or int(page) < 1:
            raise ValueError(f"invalid page number: {kwargs.get('page')}")

    def _search_result(self, query: str) -> dict[str, Any]:
        if self.crash:
            raise RuntimeError("unhandled")
        if "Rdz" in query:
            return {
                "status": "ok",
                "type": "chapter_view",
                "chapter": {
                    "book_abbr": "Rdz",
                    "chapter": 1,
                    "verses": [{"verse": 3, "text": "deszcz"}],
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

    def search(self, **kwargs: Any) -> dict[str, Any]:
        self.search_calls.append(kwargs)
        match = self._validate_match(kwargs)
        self._validate_opts(kwargs, match)
        self._validate_bible(kwargs)
        self._validate_filters(kwargs)
        return self._search_result(str(kwargs["query"]))

    def chapter(self, **kwargs: Any) -> dict[str, Any]:
        self.chapter_calls.append(kwargs)
        self._validate_bible(kwargs)
        return {"status": "ok", "chapter": {"book_number": 1, "chapter": 1, "verses": []}}

    def compare(
        self, *, bible1: str | None, bible2: str | None, book: int | str, chapter: int | str
    ) -> dict[str, Any]:
        self.compare_calls.append(
            {"bible1": bible1, "bible2": bible2, "book": book, "chapter": chapter}
        )
        self._validate_bible({"bible": bible1})
        self._validate_bible({"bible": bible2})
        if not str(book).isdigit() or not str(chapter).isdigit():
            raise ValueError(f"invalid book or chapter: {book}, {chapter}")
        return {"status": "ok", "compare": {"verses": []}}

    def books(self) -> list[dict[str, Any]]:
        return book_list()

    def bibles(self) -> list[dict[str, str]]:
        return [
            {"id": "snp", "name": "Biblia SNP 2018"},
            {"id": "bg1875", "name": "Biblia Gdańska 1875"},
        ]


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
        match="exact",
        testament="Stary Testament",
        book=1,
        page=2,
    )

    assert status == "200 OK"
    assert "application/json" in headers["Content-Type"]
    assert b"deszcz" in body
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "ok"
    assert data["type"] == "chapter_view"
    assert service.search_calls == [
        {
            "query": "Rdz 1,3",
            "match": "exact",
            "ignore_case": False,
            "ignore_diacritics": False,
            "testament": "Stary Testament",
            "book": "1",
            "page": "2",
            "bible": "snp",
        }
    ]


def test_ds1_get_chapter_and_error_states_stay_http_200(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    status, _, body = _get(app, "/api/chapter", book=1, chapter=1)
    assert status == "200 OK"
    assert json.loads(body.decode("utf-8"))["status"] == "ok"
    assert service.chapter_calls == [{"book": "1", "chapter": "1", "bible": "snp"}]


def test_ds1_unhandled_crash_is_http_500_json(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    service.crash = True

    status, headers, body = _get(app, "/api/search", q="deszcz", match="exact")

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


def test_cr36_extensionless_pages_and_dead_html_routes(tmp_path: Path) -> None:
    # CR-36: /compare serves the comparison page; the *.html routes are gone
    # (development phase: no redirects, no backward compatibility).
    (tmp_path / "compare.html").write_text("<html>Porównaj</html>", encoding="utf-8")
    app, _ = _app(tmp_path)

    status, headers, body = _get(app, "/compare")
    assert status == "200 OK"
    assert "Porównaj".encode() in body
    assert headers.get("Cache-Control") == "no-cache"

    status, _, _ = _get(app, "/compare.html")
    assert status == "404 Not Found"

    status, _, _ = _get(app, "/index.html")
    assert status == "404 Not Found"


def test_cr37_info_pages_served_extensionless(tmp_path: Path) -> None:
    # CR-37: the English info pages live at /bibles and /help (no-cache
    # like every page).
    (tmp_path / "bibles.html").write_text("<html>Translations</html>", encoding="utf-8")
    (tmp_path / "help.html").write_text("<html>How to search</html>", encoding="utf-8")
    app, _ = _app(tmp_path)

    for path, marker in [("/bibles", b"Translations"), ("/help", b"How to search")]:
        status, headers, body = _get(app, path)
        assert status == "200 OK"
        assert marker in body
        assert headers.get("Cache-Control") == "no-cache"


def test_books_endpoint_serves_book_table(tmp_path: Path) -> None:
    app, _service = _app(tmp_path)

    status, _, body = _get(app, "/api/books")

    assert status == "200 OK"
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "ok"
    assert len(data["books"]) == 66
    assert data["books"][0]["abbr"] == "Rdz"


def test_cr26_bibles_endpoint_serves_the_registry(tmp_path: Path) -> None:
    app, _service = _app(tmp_path)

    status, headers, body = _get(app, "/api/bibles")

    assert status == "200 OK"
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "ok"
    assert data["bibles"] == [
        {"id": "snp", "name": "Biblia SNP 2018"},
        {"id": "bg1875", "name": "Biblia Gdańska 1875"},
    ]


def test_cr26_bible_required_on_search_and_chapter(tmp_path: Path) -> None:
    # CR-26: missing or unknown `bible` -> HTTP 400 (like `match`, CR-23).
    app, service = _app(tmp_path)

    for path, params in (
        ("/api/search", {"q": "x", "match": "exact", "bible": None}),
        ("/api/chapter", {"book": 1, "chapter": 1, "bible": None}),
        ("/api/search", {"q": "x", "match": "exact", "bible": "nieznana"}),
        ("/api/chapter", {"book": 1, "chapter": 1, "bible": "nieznana"}),
    ):
        status, headers, body = _get(app, path, **params)
        assert status == "400 Bad Request", (path, params)
        assert "application/json" in headers["Content-Type"]
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"

    # the stub mirrors the real service: validation happens INSIDE the
    # service, so rejected calls are recorded there (API returned 400)
    assert [call.get("bible") for call in service.search_calls] == [None, "nieznana"]
    assert [call.get("bible") for call in service.chapter_calls] == [None, "nieznana"]


def test_issue1_invalid_params_return_http_400_json(tmp_path: Path) -> None:
    app, _ = _app(tmp_path)

    status, _, body = _get(app, "/api/search", q="x", match="exact", testament="nieznany")
    assert status == "400 Bad Request"
    assert json.loads(body.decode("utf-8"))["status"] == "bad_request"


def test_cr21_match_parameter_matrix(tmp_path: Path) -> None:
    # Wzorcowy 9: match is REQUIRED; ignore_case only with literal modes.
    app, service = _app(tmp_path)

    for bad in (None, "", "words", "abc"):
        kwargs = {"q": "x", "match": bad} if bad is not None else {"q": "x"}
        status, headers, body = _get(app, "/api/search", **kwargs)
        assert status == "400 Bad Request", (bad, body)
        assert "application/json" in headers["Content-Type"]
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"

    # ignore_case with forms modes and with invalid values -> 400
    status, _, _ = _get(app, "/api/search", q="x", match="forms", ignore_case="true")
    assert status == "400 Bad Request"
    status, _, _ = _get(app, "/api/search", q="x", match="exact", ignore_case="moze")
    assert status == "400 Bad Request"
    # every rejected request got JSON bad_request (asserted above per case)

    # valid requests pass through with the params intact
    status, _, _ = _get(app, "/api/search", q="x", match="exact")
    assert status == "200 OK"
    status, _, _ = _get(
        app, "/api/search", q="x", match="EXACT", ignore_case="TRUE", ignore_diacritics="TRUE"
    )
    assert status == "200 OK"
    assert service.search_calls[-1]["ignore_case"] == "TRUE"  # normalized downstream
    assert service.search_calls[-1]["ignore_diacritics"] == "TRUE"


def test_cr19_mode_parameter_is_rejected_with_http_400(tmp_path: Path) -> None:
    # CR-19: the old mode switch is gone; stale links fail loudly.
    app, service = _app(tmp_path)

    for mode in ("oba", "sens", "SŁOWA", "bogus"):
        status, headers, body = _get(app, "/api/search", q="x", match="exact", mode=mode)
        assert status == "400 Bad Request"
        assert "application/json" in headers["Content-Type"]
        data = json.loads(body.decode("utf-8"))
        assert data["status"] == "bad_request"
        assert data["message"]
    assert service.search_calls == []


def test_cr23_removed_modes_are_rejected_with_http_400(tmp_path: Path) -> None:
    # CR-23: exact_ascii and forms_ascii are gone (no silent remapping).
    app, service = _app(tmp_path)

    for mode in ("exact_ascii", "forms_ascii", "WORDS"):
        status, _headers, body = _get(app, "/api/search", q="x", match=mode)
        assert status == "400 Bad Request"
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"
    # the stub mirrors the real service: validation happens INSIDE search(),
    # so rejected calls are recorded there (the API returned 400 regardless)
    assert [call["match"] for call in service.search_calls] == [
        "exact_ascii", "forms_ascii", "WORDS"
    ]


def test_cr23_ignore_diacritics_only_with_exact(tmp_path: Path) -> None:
    # CR-23: the new option is boolean, allowed only with match=exact.
    app, _ = _app(tmp_path)

    status, _, _ = _get(app, "/api/search", q="x", match="forms", ignore_diacritics="true")
    assert status == "400 Bad Request"
    status, _, _ = _get(app, "/api/search", q="x", match="exact", ignore_diacritics="moze")
    assert status == "400 Bad Request"


def test_issue3_overlong_query_returns_http_400(tmp_path: Path) -> None:
    app, service = _app(tmp_path)
    long_query = "a" * 501

    status, headers, body = _get(app, "/api/search", q=long_query, match="exact")

    assert status == "400 Bad Request"
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body.decode("utf-8"))
    assert data["status"] == "bad_request"
    assert "500" in data["message"]
    assert service.search_calls == []  # rejected before the service runs

    status, _, _ = _get(app, "/api/search", q="a" * 500, match="exact")
    assert status == "200 OK"  # the limit is inclusive


def test_issue4_invalid_page_returns_http_400(tmp_path: Path) -> None:
    app, service = _app(tmp_path)

    status, _, body = _get(app, "/api/search", q="x", match="exact", page="abc")
    assert status == "400 Bad Request"
    assert json.loads(body.decode("utf-8"))["status"] == "bad_request"

    status, _, _ = _get(app, "/api/search", q="x", match="exact", page="0")
    assert status == "400 Bad Request"

    status, _, _ = _get(app, "/api/search", q="x", match="exact", page="2")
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


def test_cr32_compare_endpoint_passes_params(tmp_path: Path) -> None:
    app, service = _app(tmp_path)

    status, headers, body = _get(
        app, "/api/compare", bible1="snp", bible2="bg1875", book=1, chapter=1
    )

    assert status == "200 OK"
    assert "application/json" in headers["Content-Type"]
    assert json.loads(body.decode("utf-8"))["status"] == "ok"
    assert service.compare_calls == [
        {"bible1": "snp", "bible2": "bg1875", "book": "1", "chapter": "1"}
    ]


def test_cr32_compare_invalid_params_return_http_400(tmp_path: Path) -> None:
    app, _service = _app(tmp_path)

    for params in (
        {"bible2": "bg1875", "book": 1, "chapter": 1},  # bible1 missing
        {"bible1": "snp", "book": 1, "chapter": 1},  # bible2 missing
        {"bible1": "zla", "bible2": "bg1875", "book": 1, "chapter": 1},
        {"bible1": "snp", "bible2": "bg1875", "book": "x", "chapter": 1},
        # note: the out-of-range chapter (99) is NOT asserted here — the
        # stub does not model chapter ranges; the real-service range check
        # is covered in test_compare.py and in the acceptance suite.
    ):
        status, _, body = _get(app, "/api/compare", **params)
        assert status == "400 Bad Request", params
        assert json.loads(body.decode("utf-8"))["status"] == "bad_request"
