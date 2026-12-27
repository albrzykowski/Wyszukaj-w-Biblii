"""Development server entrypoint: `python -m app.search`."""

from __future__ import annotations

import os
from wsgiref.simple_server import make_server

from app.search.api import create_app


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    app = create_app()
    with make_server(host, port, app) as server:
        print(f"search server listening on http://{host}:{port}")
        server.serve_forever()


if __name__ == "__main__":
    main()
