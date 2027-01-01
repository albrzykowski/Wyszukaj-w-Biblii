"""Bottle HTTP API + static GUI (SPEC-SEARCH D-S-1, Q1/Q3).

One process serves JSON endpoints under /api/* and the vanilla-JS GUI at /.
All application states return HTTP 200 with a `status` field; 500 is reserved
for an unhandled server crash (D-S-1).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.search.config import SearchConfig, load_config
from app.search.service import DB_ERROR_MESSAGE, SearchService

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _default_service(
    cfg: SearchConfig, qdrant_url: str | None, embedder: Any | None
) -> SearchService:
    from qdrant_client import QdrantClient

    from app.search.embedding import QueryEmbedder
    from app.search.repository import SearchRepository

    url = qdrant_url or os.environ.get("QDRANT_URL", "http://localhost:6333")
    return SearchService(
        repo=SearchRepository(QdrantClient(url=url)),
        embedder=embedder or QueryEmbedder(),
        config=cfg,
    )


def _respond(data: dict[str, Any], *, status: int = 200) -> str:
    from bottle import response

    response.content_type = "application/json; charset=UTF-8"
    response.status = status
    return json.dumps(data, ensure_ascii=False)


def _bad_request(message: str) -> str:
    return _respond({"status": "bad_request", "message": message}, status=400)


def _search_rejection(params: Any, max_query_length: int) -> str | None:
    if len(params.get("q", "")) > max_query_length:
        # ISSUE-3: a huge query would blow the D-S-7 time budget on CPU.
        return f"Zapytanie jest zbyt długie (limit {max_query_length} znaków)."
    # CR-19: the mode switch was removed together with the semantic path;
    # stale links with mode=sens/oba must fail loudly, not silently change.
    if params.get("mode"):
        return "Parametr mode nie jest już obsługiwany (tryb sens/oba został czasowo wycofany)."
    return None


def _search_handler(service: SearchService, cfg: SearchConfig) -> Any:
    def api_search() -> str:
        from bottle import request

        # WSGI query strings arrive latin-1 decoded; decode() restores UTF-8 (Polish).
        params = request.query.decode()
        rejection = _search_rejection(params, cfg.max_query_length)
        if rejection is not None:
            return _bad_request(rejection)
        try:
            payload = service.search(
                query=params.get("q", ""),
                match=params.get("match"),
                ignore_case=params.get("ignore_case", False),
                ignore_diacritics=params.get("ignore_diacritics", False),
                testament=params.get("testament"),
                book=params.get("book"),
                page=params.get("page", "1"),
                bible=params.get("bible"),
            )
        except ValueError as exc:
            # Invalid request parameters (ISSUE-1/3/4) are input errors,
            # not application states (D-S-1 states stay HTTP 200).
            return _bad_request(str(exc))
        return _respond(payload)

    return api_search


def _chapter_handler(service: SearchService) -> Any:
    def api_chapter() -> str:
        from bottle import request

        params = request.query.decode()
        try:
            # CR-26: `bible` is required here too; a missing/unknown id is
            # an input error -> HTTP 400 (consistent with /api/search).
            payload = service.chapter(
                book=params.get("book", ""),
                chapter=params.get("chapter", ""),
                bible=params.get("bible"),
            )
        except ValueError as exc:
            return _bad_request(str(exc))
        return _respond(payload)

    return api_chapter


def _books_handler(service: SearchService) -> Any:
    def api_books() -> str:
        return _respond({"status": "ok", "books": service.books()})

    return api_books


def _bibles_handler(service: SearchService) -> Any:
    def api_bibles() -> str:
        # CR-26: Bible (translation) list for the GUI filters.
        return _respond({"status": "ok", "bibles": service.bibles()})

    return api_bibles


def _compare_handler(service: SearchService) -> Any:
    def api_compare() -> str:
        from bottle import request

        params = request.query.decode()
        try:
            payload = service.compare(
                bible1=params.get("bible1"),
                bible2=params.get("bible2"),
                book=params.get("book", ""),
                chapter=params.get("chapter", ""),
            )
        except ValueError as exc:
            # CR-32: unknown/missing bibles or a bad book/chapter are input
            # errors -> HTTP 400 (consistent with search/chapter).
            return _bad_request(str(exc))
        return _respond(payload)

    return api_compare


def _static_handler(root: str, *filenames: str) -> Any:
    from bottle import static_file

    def serve(filename: str | None = None) -> Any:
        # no-cache: an updated GUI must never be served from browser cache.
        return static_file(
            filenames[0] if filenames else filename,
            root=root,
            headers={"Cache-Control": "no-cache"},
        )

    return serve


def _server_error(error: Any) -> str:
    return _respond({"status": "error", "message": DB_ERROR_MESSAGE}, status=500)


def _register_page_routes(app: Any, root: str) -> None:
    # Pages: extensionless addresses (CR-36); the *.html routes are gone
    # (development phase: no redirects, no backward compatibility).
    # CR-37: /bibles and /help are English info pages.
    app.get("/")(_static_handler(root, "index.html"))
    app.get("/compare")(_static_handler(root, "compare.html"))
    app.get("/bibles")(_static_handler(root, "bibles.html"))
    app.get("/help")(_static_handler(root, "help.html"))
    app.get("/static/<filename>")(_static_handler(root))


def _register_routes(
    app: Any, service: SearchService, cfg: SearchConfig, root: str
) -> None:
    app.get("/api/search")(_search_handler(service, cfg))
    app.get("/api/chapter")(_chapter_handler(service))
    app.get("/api/books")(_books_handler(service))
    app.get("/api/bibles")(_bibles_handler(service))
    app.get("/api/compare")(_compare_handler(service))
    _register_page_routes(app, root)
    app.error(500)(_server_error)


def create_app(
    *,
    service: SearchService | None = None,
    config: SearchConfig | None = None,
    qdrant_url: str | None = None,
    static_dir: str | Path | None = None,
    embedder: Any | None = None,
) -> Any:
    from bottle import Bottle

    cfg = config or load_config()
    svc = service if service is not None else _default_service(cfg, qdrant_url, embedder)
    root = str(Path(static_dir) if static_dir is not None else STATIC_DIR)
    app = Bottle()
    _register_routes(app, svc, cfg, root)
    return app
