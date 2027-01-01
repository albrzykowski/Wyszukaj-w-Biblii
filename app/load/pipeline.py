"""CR-19 pipeline (lexical only): hash, parse, embed sparse, upsert."""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.load.ascii_fold import fold
from app.load.bibles import Bible, get_bible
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


@dataclass(frozen=True, slots=True)
class VersePayloadInput:
    testament: str
    book_number: int
    chapter: int
    verse: int
    text: str
    text_lemma: str
    doc_hash: str
    verse_hash_value: str
    bible: str  # CR-26: translation id, provenance next to doc_hash


@dataclass(frozen=True, slots=True)
class _FoldContext:
    book_abbr: str
    chapter: int
    verse: int


def _validate_fold_length(*, field_name: str, value: str, ctx: _FoldContext) -> None:
    folded = fold(value)
    if len(folded) != len(value):
        ref = f"{ctx.book_abbr} {ctx.chapter},{ctx.verse}"
        raise ValueError(
            f"fold() does not preserve length for {field_name} ({ref}): {value!r} -> {folded!r}"
        )


def build_payload(data: VersePayloadInput) -> dict[str, Any]:
    number, book_name, book_abbr = get_book(data.book_number)
    # CR-21: fold() MUST preserve string length — verification matches on
    # text_ascii / text_lemma_ascii and maps offsets back 1:1 onto
    # text / text_lemma. A violation means the offset guarantee is broken:
    # abort the load loudly (W-9) instead of corrupting underlines.
    ctx = _FoldContext(book_abbr=book_abbr, chapter=data.chapter, verse=data.verse)
    for field_name, value in (("text", data.text), ("text_lemma", data.text_lemma)):
        _validate_fold_length(field_name=field_name, value=value, ctx=ctx)
    return {
        "testament": TESTAMENT_MAP[data.testament],
        "book_number": number,
        "book_name": book_name,
        "book_abbr": book_abbr,
        "chapter": data.chapter,
        "verse": data.verse,
        "reference": make_reference(book_abbr, data.chapter, data.verse),
        "text": data.text,
        "text_lemma": data.text_lemma,
        "text_ascii": fold(data.text),
        "doc_hash": data.doc_hash,
        "verse_hash": data.verse_hash_value,
        "bible": data.bible,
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


@dataclass(frozen=True, slots=True)
class _LoadDeps:
    client: Any = None
    qdrant_url: str | None = None
    lemmatizer: Lemmatizer | None = None
    embedder: Embedder | None = None
    logs_dir: str | Path = "logs"
    # Test/override hook; default: the registry collection of --bible (CR-26).
    collection: str | None = None


def _load_deps(kwargs: dict[str, Any]) -> _LoadDeps:
    allowed = {"client", "qdrant_url", "lemmatizer", "embedder", "logs_dir", "collection"}
    unknown = sorted(set(kwargs) - allowed)
    if unknown:
        raise TypeError(f"unexpected keyword argument(s): {', '.join(unknown)}")
    return _LoadDeps(**kwargs)


@dataclass(frozen=True, slots=True)
class _LoadContext:
    log: Any
    source: Path
    doc_hash: str
    qdrant: Any
    started: float
    collection: str
    bible: str  # CR-26: translation id (payload + log provenance)


@dataclass(frozen=True, slots=True)
class _BuildContext:
    doc_hash: str
    lemmatizer: Lemmatizer
    embedder: Embedder
    log: Any
    started: float
    bible: str


def _skip_result(ctx: _LoadContext) -> LoadResult:
    size = collection_count(ctx.qdrant, collection=ctx.collection)
    ctx.log.event(
        "skipped",
        doc_hash=ctx.doc_hash,
        bible=ctx.bible,
        source_file=str(ctx.source),
        reason="doc_hash unchanged",
        verses=size,
    )
    elapsed = time.perf_counter() - ctx.started
    print(f"skipped (pominięto): doc_hash unchanged ({size} verses)")
    print_summary(size, elapsed, size)
    return LoadResult("skipped", 0, ctx.doc_hash, ctx.log.path, elapsed, collection_size=size)


def _point_for(v: Any, text_lemma: str, vectors: dict[str, Any], ctx: _BuildContext) -> Any:
    _, _, abbr = get_book(v.book_number)
    reference = make_reference(abbr, v.chapter, v.verse)
    vhash = verse_hash(reference, v.text)
    payload = build_payload(
        VersePayloadInput(
            v.testament,
            v.book_number,
            v.chapter,
            v.verse,
            v.text,
            text_lemma,
            ctx.doc_hash,
            vhash,
            ctx.bible,
        )
    )
    return build_point(verse_hash=vhash, payload=payload, vectors=vectors)


def _log_progress(ctx: _BuildContext, *, done: int, total: int) -> None:
    elapsed = time.perf_counter() - ctx.started
    ctx.log.event("progress", doc_hash=ctx.doc_hash, verses_done=done, verses_total=total)
    eta_s = elapsed / done * (total - done)
    print(f"loaded {done}/{total} verses ({done / total:.0%}), eta_s: {eta_s:.0f}")


def _build_points(verses: list[Any], ctx: _BuildContext) -> list[Any]:
    total = len(verses)
    points: list[Any] = []
    for start in range(0, total, 128):
        batch = verses[start : start + 128]
        lemmas = [ctx.lemmatizer.lemmatize(v.text) for v in batch]
        vectors_list = ctx.embedder.embed_many([v.text for v in batch], lemmas)
        for v, text_lemma, vectors in zip(batch, lemmas, vectors_list, strict=True):
            points.append(_point_for(v, text_lemma, vectors, ctx))
        _log_progress(ctx, done=len(points), total=total)
    return points


def run_load(
    source_file: str | Path, *, bible: str, force: bool = False, **kwargs: Any
) -> LoadResult:
    source = Path(source_file)
    started = time.perf_counter()
    deps = _load_deps(kwargs)
    # CR-26: the bible id picks the target collection (no silent default).
    bible_meta: Bible = get_bible(str(bible).strip().lower())
    if not source.exists():
        raise FileNotFoundError(f"File not found: {source}")
    dhash = doc_hash(source)
    qdrant = _make_client(deps.client, qdrant_url=deps.qdrant_url)
    ctx = _LoadContext(
        log=new_load_log(deps.logs_dir),
        source=source,
        doc_hash=dhash,
        qdrant=qdrant,
        started=started,
        collection=deps.collection or bible_meta.collection,
        bible=bible_meta.id,
    )
    decision = load_decision(
        existing_doc_hash=get_existing_doc_hash(qdrant, collection=ctx.collection),
        new_doc_hash=dhash,
        force=force,
    )
    return _run_decision(ctx, deps, decision)


def _run_decision(ctx: _LoadContext, deps: _LoadDeps, decision: str) -> LoadResult:
    if decision == "skip":
        return _skip_result(ctx)
    points = _build_all_points(ctx, deps)
    _apply_points(ctx.qdrant, points, ctx.collection, decision)
    return _loaded_result(ctx, points)


def _build_all_points(ctx: _LoadContext, deps: _LoadDeps) -> list[Any]:
    verses = parse_bible_xml(ctx.source)
    lem = deps.lemmatizer or Lemmatizer()
    emb = deps.embedder or Embedder()
    build = _BuildContext(ctx.doc_hash, lem, emb, ctx.log, ctx.started, ctx.bible)
    return _build_points(verses, build)


def _apply_points(qdrant: Any, points: list[Any], collection: str, decision: str) -> None:
    if decision == "rebuild":
        recreate_collection(qdrant, collection=collection)
    else:
        ensure_collection(qdrant, collection=collection)
    upsert_points(qdrant, points, collection=collection)


def _loaded_result(ctx: _LoadContext, points: list[Any]) -> LoadResult:
    elapsed = time.perf_counter() - ctx.started
    size = collection_count(ctx.qdrant, collection=ctx.collection)
    ctx.log.event(
        "loaded",
        doc_hash=ctx.doc_hash,
        bible=ctx.bible,
        source_file=str(ctx.source),
        verses=len(points),
        seconds=round(elapsed, 3),
        collection_size=size,
    )
    print_summary(len(points), elapsed, size)
    return LoadResult("loaded", len(points), ctx.doc_hash, ctx.log.path, elapsed, size)


def print_summary(verses: int, seconds: float, collection_size: int | None) -> None:
    print(f"verses: {verses}")
    print(f"elapsed_s: {seconds:.3f}")
    print(f"collection_size: {collection_size}")
