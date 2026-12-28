"""CLI: python -m app.convert --input=<module> --output=<file.xml>"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.convert.convert import convert_module
from app.convert.errors import ConversionError


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.convert")
    p.add_argument("--input", required=True, help="MyBible/MySword SQLite module")
    p.add_argument("--output", required=True, help="Output Bible XML file")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = convert_module(args.input, args.output)
    except (ConversionError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(report.summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
