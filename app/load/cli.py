from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.load.pipeline import run_load


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.load")
    p.add_argument("--source-file", required=True, help="Ścieżka do pliku XML Biblii")
    p.add_argument("--force", action="store_true", help="Przebuduj indeks (ignoruj doc_hash)")
    return p


def main(argv: Sequence[str] | None = None, **kwargs) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        run_load(args.source_file, force=args.force, **kwargs)
        return 0
    except Exception as e:
        print(f"błąd: {e}", file=sys.stderr)
        return 1
