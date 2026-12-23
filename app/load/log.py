from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


def ts_slug(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%SZ")


@dataclass
class LoadLog:
    path: Path

    def event(self, event_type: str, **fields: Any) -> dict[str, Any]:
        rec = {"timestamp": utc_now().isoformat(), "event": event_type, **fields}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec


def new_load_log(logs_dir: str | Path = "logs", *, now: datetime | None = None) -> LoadLog:
    dt = now or utc_now()
    return LoadLog(Path(logs_dir) / f"load-{ts_slug(dt)}.jsonl")
