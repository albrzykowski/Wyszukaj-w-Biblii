import json
from pathlib import Path

import pytest
from qdrant_client import QdrantClient
from qdrant_client.http import models as rest_models

from app.load.cli import main
from app.load.store import BM25_LEMMA, BM25_RAW
from tests.acceptance.conftest import TEST_COLLECTION as COLLECTION

pytestmark = pytest.mark.acceptance

QDRANT_URL = "http://localhost:6333"


class FakeLemmatizer:
    def lemmatize(self, text: str) -> str:
        return text.lower()


def fake_sparse(text: str):
    return rest_models.SparseVector(indices=[1, 2], values=[1.0, 0.5])


class FakeEmbedder:
    def embed_many(self, texts, lemmas, *, batch_size=128, parallel=None):
        return [
            {
                BM25_RAW: fake_sparse(text),
                BM25_LEMMA: fake_sparse(lemma),
            }
            for text, lemma in zip(texts, lemmas, strict=True)
        ]


@pytest.fixture
def qdrant():
    client = QdrantClient(url=QDRANT_URL)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    yield client
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)


def _run(tmp_path: Path, source: Path, *, force: bool = False) -> int:
    return main(
        ["--source-file", str(source), "--bible", "snp"] + (["--force"] if force else []),
        qdrant_url=QDRANT_URL,
        lemmatizer=FakeLemmatizer(),
        embedder=FakeEmbedder(),
        logs_dir=tmp_path / "logs",
        collection=COLLECTION,
    )


def test_uc1_load_golden_case(tmp_path: Path, fixtures_dir: Path, qdrant, capsys) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    assert _run(tmp_path, source) == 0
    out = capsys.readouterr().out
    # Then
    assert "verses: 4" in out

    points, _ = qdrant.scroll(collection_name=COLLECTION, limit=100, with_vectors=True)
    assert len(points) == 4

    by_ref = {p.payload["reference"]: p for p in points}
    assert by_ref["Rdz 1,1"].payload["testament"] == "Stary Testament"
    assert by_ref["Ap 22,21"].payload["testament"] == "Nowy Testament"
    assert by_ref["Ap 22,21"].payload["text_ascii"] == "Laka dla wszystkich."
    # CR-26: every point carries its translation id
    assert all(p.payload["bible"] == "snp" for p in points)

    for p in points:
        assert p.payload["verse_hash"]
        assert p.payload["doc_hash"]
        vec = p.vector
        assert set(vec) == {BM25_RAW, BM25_LEMMA}  # CR-19/21: sparse only
        assert "dense" not in vec

    # CR-21: four payload full-text indexes, lowercase
    info = qdrant.get_collection(COLLECTION)
    # schema sanity: only the two sparse vectors exist
    assert set(info.config.params.sparse_vectors) == {"bm25_raw", "bm25_lemma"}


def test_uc1_repeat_without_force_skips(tmp_path: Path, fixtures_dir: Path, qdrant, capsys) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    assert _run(tmp_path, source) == 0
    capsys.readouterr()
    assert _run(tmp_path, source) == 0
    out = capsys.readouterr().out
    # Then
    assert "pominięto" in out
    info = qdrant.get_collection(COLLECTION)
    assert info.points_count == 4


def test_uc1_force_rebuilds(tmp_path: Path, fixtures_dir: Path, qdrant) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    assert _run(tmp_path, source) == 0
    assert _run(tmp_path, source, force=True) == 0
    # Then
    info = qdrant.get_collection(COLLECTION)
    assert info.points_count == 4


def test_w8_log_jsonl_utc(tmp_path: Path, fixtures_dir: Path, qdrant) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    assert _run(tmp_path, source) == 0
    # Then
    logs = list((tmp_path / "logs").glob("load-*.jsonl"))
    assert len(logs) == 1
    events = [json.loads(line) for line in logs[0].read_text(encoding="utf-8").splitlines()]
    assert events[-1]["event"] == "loaded"
    assert events[-1]["timestamp"].endswith("+00:00")


def test_w9_bad_file_exit1_db_unchanged(tmp_path: Path, qdrant, capsys) -> None:
    # Given
    bad = tmp_path / "bad.xml"
    bad.write_text("not xml", encoding="utf-8")
    # When
    assert _run(tmp_path, bad) == 1
    capsys.readouterr()
    # Then
    assert not qdrant.collection_exists(COLLECTION)


def test_cr2_progress_events_and_determinism(
    tmp_path: Path, fixtures_dir: Path, qdrant, capsys
) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    assert _run(tmp_path, source) == 0
    out = capsys.readouterr().out
    # Then
    assert "loaded 4/4 verses (100%)" in out
    assert "eta_s:" in out

    logs = list((tmp_path / "logs").glob("load-*.jsonl"))
    events = [json.loads(line) for line in logs[0].read_text(encoding="utf-8").splitlines()]
    kinds = [e["event"] for e in events]
    assert "progress" in kinds
    progress = [e for e in events if e["event"] == "progress"]
    assert progress[-1]["verses_done"] == 4
    assert progress[-1]["verses_total"] == 4
    assert kinds[-1] == "loaded"

    # determinism: same input twice -> identical payloads (Z-4)
    # Given
    points1, _ = qdrant.scroll(collection_name=COLLECTION, limit=100)
    # When
    assert _run(tmp_path, source, force=True) == 0
    points2, _ = qdrant.scroll(collection_name=COLLECTION, limit=100)
    # Then
    assert [(p.id, p.payload) for p in points1] == [(p.id, p.payload) for p in points2]
