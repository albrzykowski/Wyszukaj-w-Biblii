"""CR-19 pipeline (lexical only): hash, parse, embed sparse, upsert."""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.load.ascii_fold import fold
from app.load.books import get_book
from app.load.embeddings import Embedder
from app.load.lemmatize import Lemmatizer
from app.load.log import new_load_log
from app.load.store import (
    build_point,
    collection_count,
    ensure_collection,
    get_existing_doc_hash,
    load_decision,
    recreate_collection,
    upsert_points,
)
from app.load.xml_parser import parse_bible_xml


@dataclass
class LoadResult:
    status: str
    verses: int
    doc_hash: str
    log_path: Path
    seconds: float
    collection_size: int | None = None


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def doc_hash(path: str | Path) -> str:
    return sha256_hex(Path(path).read_bytes())


def verse_hash(reference: str, text: str) -> str:
    return sha256_hex(f"{reference}\n{text}".encode())


def make_reference(book_abbr: str, chapter: int, verse: int) -> str:
    return f"{book_abbr} {chapter},{verse}"


def build_payload(
    *,
    testament: str,
    book_number: int,
    chapter: int,
    verse: int,
    text: str,
    text_lemma: str,
    doc_hash: str,
    verse_hash_value: str,
) -> dict[str, Any]:
    number, book_name, book_abbr = get_book(book_number)
    # CR-21: fold() MUST preserve string length — verification matches on
    # text_ascii / text_lemma_ascii and maps offsets back 1:1 onto
    # text / text_lemma. A violation means the offset guarantee is broken:
    # abort the load loudly (W-9) instead of corrupting underlines.
    for field_name, value in (("text", text), ("text_lemma", text_lemma)):
        folded = fold(value)
        if len(folded) != len(value):
            raise ValueError(
                f"fold() does not preserve length for {field_name} "
                f"({book_abbr} {chapter},{verse}): {value!r} -> {folded!r}"
            )
    return {
        "testament": TESTAMENT_MAP[testament],
        "book_number": number,
        "book_name": book_name,
        "book_abbr": book_abbr,
        "chapter": chapter,
        "verse": verse,
        "reference": make_reference(book_abbr, chapter, verse),
        "text": text,
        "text_lemma": text_lemma,
        "text_ascii": fold(text),
        "text_lemma_ascii": fold(text_lemma),
        "doc_hash": doc_hash,
        "verse_hash": verse_hash_value,
    }


TESTAMENT_MAP = {"Old": "Stary Testament", "New": "Nowy Testament"}


def _make_client(client: Any = None, *, qdrant_url: str | None = None) -> Any:
    if client is not None:
        return client
    from qdrant_client import QdrantClient

    # QDRANT_URL keeps the CLI usable inside Docker (ADR-15); None keeps
    # the qdrant-client default (localhost) for host runs.
    url = qdrant_url or os.environ.get("QDRANT_URL")
    return QdrantClient(url=url) if url else QdrantClient()


def run_load(
    source_file: str | Path,
    *,
    force: bool = False,
    client: Any = None,
    qdrant_url: str | None = None,
    lemmatizer: Lemmatizer | None = None,
    embedder: Embedder | None = None,
    logs_dir: str | Path = "logs",
    collection: str = "bible_snp",
) -> LoadResult:
    source = Path(source_file)
    started = time.perf_counter()
    log = new_load_log(logs_dir)

    if not source.exists():
        raise FileNotFoundError(f"File not found: {source}")
    dhash = doc_hash(source)

    qdrant = _make_client(client, qdrant_url=qdrant_url)
    existing = get_existing_doc_hash(qdrant, collection=collection)
    decision = load_decision(existing_doc_hash=existing, new_doc_hash=dhash, force=force)

    if decision == "skip":
        size = collection_count(qdrant, collection=collection)
        log.event(
            "skipped",
            doc_hash=dhash,
            source_file=str(source),
            reason="doc_hash unchanged",
            verses=size,
        )
        elapsed = time.perf_counter() - started
        print(f"skipped (pominięto): doc_hash unchanged ({size} verses)")
        print_summary(size, elapsed, size)
        return LoadResult("skipped", 0, dhash, log.path, elapsed, collection_size=size)

    verses = parse_bible_xml(source)

    lem = lemmatizer or Lemmatizer()
    emb = embedder or Embedder()

    total = len(verses)
    batch_size = 128
    points: list[Any] = []
    for start in range(0, total, batch_size):
        batch = verses[start : start + batch_size]
        texts = [v.text for v in batch]
        lemmas = [lem.lemmatize(t) for t in texts]
        vectors_list = emb.embed_many(texts, lemmas)

        chunk_points: list[Any] = []
        for v, text_lemma, vectors in zip(batch, lemmas, vectors_list, strict=True):
            _, _, abbr = get_book(v.book_number)
            reference = make_reference(abbr, v.chapter, v.verse)
            vhash = verse_hash(reference, v.text)
            payload = build_payload(
                testament=v.testament,
                book_number=v.book_number,
                chapter=v.chapter,
                verse=v.verse,
                text=v.text,
                text_lemma=text_lemma,
                doc_hash=dhash,
                verse_hash_value=vhash,
            )
            chunk_points.append(build_point(verse_hash=vhash, payload=payload, vectors=vectors))
        points.extend(chunk_points)

        done = len(points)
        elapsed = time.perf_counter() - started
        log.event("progress", doc_hash=dhash, verses_done=done, verses_total=total)
        print(
            f"loaded {done}/{total} verses ({done / total:.0%}), "
            f"eta_s: {elapsed / done * (total - done):.0f}"
        )

    if decision == "rebuild":
        recreate_collection(qdrant, collection=collection)
    else:
        ensure_collection(qdrant, collection=collection)
    upsert_points(qdrant, points, collection=collection)

    elapsed = time.perf_counter() - started
    size = collection_count(qdrant, collection=collection)
    log.event(
        "loaded",
        doc_hash=dhash,
        source_file=str(source),
        verses=len(points),
        seconds=round(elapsed, 3),
        collection_size=size,
    )
    print_summary(len(points), elapsed, size)
    return LoadResult("loaded", len(points), dhash, log.path, elapsed, collection_size=size)


def print_summary(verses: int, seconds: float, collection_size: int | None) -> None:
    print(f"verses: {verses}")
    print(f"elapsed_s: {seconds:.3f}")
    print(f"collection_size: {collection_size}")
