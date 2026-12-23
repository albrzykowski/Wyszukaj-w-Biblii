import json

from app.load.log import LoadLog, new_load_log


def test_new_load_log_name_and_event(tmp_path) -> None:
    from datetime import UTC, datetime

    now = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    log = new_load_log(tmp_path, now=now)
    assert log.path.name == "load-20260102T030405Z.jsonl"
    rec = log.event("loaded", doc_hash="abc", verses=2)
    assert rec["event"] == "loaded"
    assert rec["doc_hash"] == "abc"
    assert rec["timestamp"].endswith("+00:00")
    lines = log.path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["verses"] == 2


def test_load_log_appends_lines(tmp_path) -> None:
    log = LoadLog(tmp_path / "x.jsonl")
    log.event("a")
    log.event("b")
    lines = log.path.read_text(encoding="utf-8").strip().splitlines()
    assert [json.loads(line)["event"] for line in lines] == ["a", "b"]
