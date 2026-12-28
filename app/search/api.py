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


def create_app(
    *,
    service: SearchService | None = None,
    config: SearchConfig | None = None,
    qdrant_url: str | None = None,
    static_dir: str | Path | None = None,
    embedder: Any | None = None,
) -> Any:
    from bottle import Bottle, request, response, static_file

    cfg = config or load_config()
    if service is None:
        from qdrant_client import QdrantClient

        from app.search.embedding import QueryEmbedder
        from app.search.repository import SearchRepository

        url = qdrant_url or os.environ.get("QDRANT_URL", "http://localhost:6333")
        service = SearchService(
            repo=SearchRepository(QdrantClient(url=url)),
            embedder=embedder or QueryEmbedder(),
            config=cfg,
        )
    root = str(Path(static_dir) if static_dir is not None else STATIC_DIR)
    app = Bottle()

    def _json(data: dict[str, Any]) -> str:
        response.content_type = "application/json; charset=UTF-8"
        return json.dumps(data, ensure_ascii=False)

    @app.get("/api/search")
    def api_search() -> str:
        # WSGI query strings arrive latin-1 decoded; decode() restores UTF-8 (Polish).
        params = request.query.decode()
        query = params.get("q", "")
        if len(query) > cfg.max_query_length:
            # ISSUE-3: a huge query would blow the D-S-7 time budget on CPU.
            response.status = 400
            return _json(
                {
                    "status": "bad_request",
                    "message": f"Zapytanie jest zbyt długie (limit {cfg.max_query_length} znaków).",
                }
            )
        # CR-19: the mode switch was removed together with the semantic path;
        # stale links with mode=sens/oba must fail loudly, not silently change.
        if params.get("mode"):
            response.status = 400
            return _json(
                {
                    "status": "bad_request",
                    "message": "Parametr mode nie jest już obsługiwany "
                    "(tryb sens/oba został czasowo wycofany).",
                }
            )
        try:
            payload = service.search(
                query=query,
                match=params.get("match"),
                ignore_case=params.get("ignore_case", False),
                ignore_diacritics=params.get("ignore_diacritics", False),
                testament=params.get("testament"),
                book=params.get("book"),
                page=params.get("page", "1"),
            )
        except ValueError as exc:
            # Invalid request parameters (ISSUE-1/3/4) are input errors,
            # not application states (D-S-1 states stay HTTP 200).
            response.status = 400
            return _json({"status": "bad_request", "message": str(exc)})
        return _json(payload)

    @app.get("/api/chapter")
    def api_chapter() -> str:
        params = request.query.decode()
        return _json(
            service.chapter(
                book=params.get("book", ""),
                chapter=params.get("chapter", ""),
            )
        )

    @app.get("/api/books")
    def api_books() -> str:
        return _json({"status": "ok", "books": service.books()})

    @app.get("/")
    def index() -> Any:
        # no-cache: an updated GUI must never be served from browser cache.
        return static_file("index.html", root=root, headers={"Cache-Control": "no-cache"})

    @app.get("/static/<filename>")
    def assets(filename: str) -> Any:
        return static_file(filename, root=root, headers={"Cache-Control": "no-cache"})

    @app.error(500)
    def server_error(error: Any) -> str:
        response.status = 500
        return _json({"status": "error", "message": DB_ERROR_MESSAGE})

    return app
