from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def doc_hash(path: str | Path) -> str:
    return sha256_hex(Path(path).read_bytes())


def verse_hash(reference: str, text: str) -> str:
    # Canonical form: reference + newline + text (UTF-8). Locked by tests.
    return sha256_hex(f"{reference}\n{text}".encode())
