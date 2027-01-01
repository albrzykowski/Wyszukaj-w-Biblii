import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import app.load.store as store
from app.load.cli import main


class FakeClient:
    def __init__(self):
        self.exists = False
        self.deleted = False
        self.upserts = []
        self.indexes = []
        self.points_count = 0
        self.doc_hash = None

    def collection_exists(self, name):
        return self.exists

    def create_collection(self, **kwargs):
        self.exists = True

    def create_payload_index(self, **kwargs):
        self.indexes.append(kwargs)

    def delete_collection(self, name):
        self.deleted = True
        self.exists = False

    def get_collection(self, name):
        return type("Info", (), {"points_count": self.points_count})()

    def scroll(self, **kwargs):
        if not self.exists or self.doc_hash is None:
            return ([], None)
        return ([type("P", (), {"payload": {"doc_hash": self.doc_hash}})()], None)

    def upsert(self, **kwargs):
        self.upserts.append(kwargs)
        self.points_count = len(kwargs["points"])
        self.doc_hash = kwargs["points"][0].payload["doc_hash"]
        self.exists = True


class FakeLemmatizer:
    def __init__(self):
        self.calls = []

    def lemmatize(self, text):
        self.calls.append(text)
        return text.lower()


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def embed(self, text, lemma):
        self.calls.append(text)
        return {"bm25_raw": {"text": text}, "bm25_lemma": {"lemma": lemma}}

    def embed_many(self, texts, lemmas, *, batch_size=128):
        return [self.embed(t, lm) for t, lm in zip(texts, lemmas, strict=True)]


def _run(
    tmp_path: Path,
    source: Path,
    *,
    force=False,
    bible="snp",
    client=None,
    lem=None,
    emb=None,
    monkeypatch=None,
):
    if monkeypatch:
        monkeypatch.setattr(
            store,
            "_qm",
            SimpleNamespace(
                PointStruct=lambda **kw: SimpleNamespace(**kw),
                SparseVectorParams=lambda **kw: ("SparseVectorParams", kw),
                Modifier=SimpleNamespace(IDF="IDF"),
                TextIndexParams=lambda **kw: ("TextIndexParams", kw),
                TextIndexType=SimpleNamespace(TEXT="text"),
                TokenizerType=SimpleNamespace(WORD="word"),
            ),
        )
    logs = tmp_path / "logs"
    return main(
        ["--source-file", str(source), "--bible", bible] + (["--force"] if force else []),
        client=client,
        lemmatizer=lem,
        embedder=emb,
        logs_dir=logs,
    )


def test_cli_missing_file_returns_1(tmp_path: Path, capsys) -> None:
    # Given / When
    code = _run(tmp_path, tmp_path / "missing.xml")
    # Then
    assert code == 1
    err = capsys.readouterr().err
    assert "error:" in err.lower()


class _FakeClientCR26(FakeClient):
    """Same as FakeClient but records collection names on upsert."""

    def __init__(self):
        super().__init__()
        self.collections = []

    def upsert(self, **kwargs):
        self.collections.append(kwargs["collection_name"])
        super().upsert(**kwargs)


def test_cr26_bible_goes_to_its_registry_collection_and_payload(
    tmp_path: Path, monkeypatch
) -> None:
    # Given
    source = tmp_path / "one_verse.xml"
    source.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><bible><testament name="Old">'
        '<book number="1"><chapter number="1">'
        '<verse number="1">Próba</verse>'
        "</chapter></book></testament></bible>",
        encoding="utf-8",
    )

    # --bible bg1875 -> the registry collection bible_bg1875 (no override)
    client = _FakeClientCR26()
    # When
    code = _run(
        tmp_path, source, bible="bg1875", client=client,
        lem=FakeLemmatizer(), emb=FakeEmbedder(), monkeypatch=monkeypatch,
    )
    # Then
    assert code == 0
    assert client.upserts[0]["collection_name"] == "bible_bg1875"
    assert client.upserts[0]["points"][0].payload["bible"] == "bg1875"


def test_cr26_unknown_bible_exits_1_without_db_writes(
    tmp_path: Path, fixtures_dir: Path, capsys
) -> None:
    # Given / When
    code = _run(
        tmp_path, fixtures_dir / "bible_small.xml", bible="nieznana",
        client=FakeClient(), lem=FakeLemmatizer(), emb=FakeEmbedder(),
    )
    # Then
    assert code == 1
    assert "unknown bible: nieznana" in capsys.readouterr().err


def test_cr26_missing_bible_argument_is_an_argparse_error() -> None:
    # Given / When / Then
    with pytest.raises(SystemExit):
        main(["--source-file", "x.xml"])


def test_cli_loads_and_skips_without_model_calls_on_repeat(
    tmp_path: Path, fixtures_dir: Path, capsys, monkeypatch
) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    client = FakeClient()
    lem = FakeLemmatizer()
    emb = FakeEmbedder()

    # When
    code = _run(tmp_path, source, client=client, lem=lem, emb=emb, monkeypatch=monkeypatch)
    # Then
    out = capsys.readouterr().out
    assert code == 0
    assert "verses: 4" in out
    assert len(client.upserts) == 1
    assert len(lem.calls) == 4

    # When
    code2 = _run(
        tmp_path,
        source,
        client=client,
        lem=FakeLemmatizer(),
        emb=FakeEmbedder(),
        monkeypatch=monkeypatch,
    )
    # Then
    out2 = capsys.readouterr().out
    assert code2 == 0
    assert "pominięto" in out2
    assert len(client.upserts) == 1


def test_progress_lines_and_events(tmp_path: Path, fixtures_dir: Path, capsys, monkeypatch) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    # When
    code = _run(
        tmp_path,
        source,
        client=FakeClient(),
        lem=FakeLemmatizer(),
        emb=FakeEmbedder(),
        monkeypatch=monkeypatch,
    )
    # Then
    out = capsys.readouterr().out
    assert code == 0

    # stdout progress lines: one per batch (1 batch for 4 verses), before final summary
    assert "loaded 4/4 verses (100%)" in out
    assert "eta_s:" in out
    assert out.index("loaded 4/4") < out.index("verses: 4")

    # JSONL log: progress event then loaded event, with counts
    logs = list((tmp_path / "logs").glob("load-*.jsonl"))
    events = [
        json.loads(line)["event"] for line in logs[0].read_text(encoding="utf-8").splitlines()
    ]
    assert "progress" in events
    assert events[-1] == "loaded"


def test_cli_force_rebuilds(tmp_path: Path, fixtures_dir: Path, monkeypatch) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    client = FakeClient()
    # When
    assert (
        _run(
            tmp_path,
            source,
            client=client,
            lem=FakeLemmatizer(),
            emb=FakeEmbedder(),
            monkeypatch=monkeypatch,
        )
        == 0
    )
    assert (
        _run(
            tmp_path,
            source,
            force=True,
            client=client,
            lem=FakeLemmatizer(),
            emb=FakeEmbedder(),
            monkeypatch=monkeypatch,
        )
        == 0
    )
    # Then
    assert client.deleted is True
    assert len(client.upserts) == 2


def test_model_error_no_db_mutation(
    tmp_path: Path, fixtures_dir: Path, capsys, monkeypatch
) -> None:
    # Given
    source = fixtures_dir / "bible_small.xml"
    client = FakeClient()

    class BoomEmbedder:
        def embed_many(self, texts, lemmas, *, batch_size=128):
            raise RuntimeError("model down")

    # When
    code = _run(
        tmp_path,
        source,
        client=client,
        lem=FakeLemmatizer(),
        emb=BoomEmbedder(),
        monkeypatch=monkeypatch,
    )
    # Then
    err = capsys.readouterr().err
    assert code == 1
    assert "model down" in err
    assert client.upserts == []
    assert client.exists is False


def test_cr1_ascii_fields_are_folded_and_cr21_lemma_ascii_added(
    tmp_path: Path, fixtures_dir: Path, monkeypatch
) -> None:
    # Given
    source = tmp_path / "diacritics.xml"
    source.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><bible><testament name="Old">'
        '<book number="1"><chapter number="1">'
        '<verse number="1">Łąka i żubr</verse>'
        "</chapter></book></testament></bible>",
        encoding="utf-8",
    )
    client = FakeClient()
    emb = FakeEmbedder()

    # When
    assert (
        _run(
            tmp_path,
            source,
            client=client,
            lem=FakeLemmatizer(),
            emb=emb,
            monkeypatch=monkeypatch,
        )
        == 0
    )
    # Then
    assert emb.calls == ["Łąka i żubr"]  # no separate ascii embedding call
    payload = client.upserts[0]["points"][0].payload
    assert payload["text_ascii"] == "Laka i zubr"


def test_qdrant_url_env_is_honored_for_docker(monkeypatch) -> None:
    # ADR-15: inside Docker the CLI must reach Qdrant via QDRANT_URL.
    # Given
    import sys
    import types

    import app.load.pipeline as pipeline

    calls = {}

    class FakeQdrantClient:
        def __init__(self, url=None):
            calls["url"] = url

    monkeypatch.setitem(
        sys.modules, "qdrant_client", types.SimpleNamespace(QdrantClient=FakeQdrantClient)
    )

    monkeypatch.setenv("QDRANT_URL", "http://qdrant:6333")
    # When
    pipeline._make_client()
    # Then
    assert calls["url"] == "http://qdrant:6333"

    # When
    monkeypatch.delenv("QDRANT_URL")
    pipeline._make_client()
    # Then
    assert calls["url"] is None  # host default (qdrant-client localhost)

    # When
    pipeline._make_client(qdrant_url="http://explicit:6333")
    # Then
    assert calls["url"] == "http://explicit:6333"  # explicit argument wins
