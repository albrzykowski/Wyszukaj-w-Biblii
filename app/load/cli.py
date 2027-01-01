from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.load.pipeline import run_load


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.load")
    p.add_argument("--source-file", required=True, help="Path to Bible XML file")
    # CR-26: the bible id picks the target collection (registry: app/load/bibles.py).
    p.add_argument("--bible", required=True, help="Bible id from the registry (app/load/bibles.py)")
    p.add_argument("--force", action="store_true", help="Rebuild index even if doc_hash matches")
    return p


def main(argv: Sequence[str] | None = None, **kwargs) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        run_load(args.source_file, bible=args.bible, force=args.force, **kwargs)
        return 0
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
