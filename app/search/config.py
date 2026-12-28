"""Search tuning parameters (SPEC-SEARCH D-S-10).

Loaded once at server start from one TOML file; missing file means
the code defaults below apply. Unknown keys or wrong types are errors
(a typoed knob must not silently fall back to its default).
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

# Repo root: app/search/config.py -> app/search -> app -> repo root.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "search.toml"


@dataclass(frozen=True, slots=True)
class SearchConfig:
    results_per_page: int = 25
    ascii_fallback_threshold: int = 10
    search_time_budget_s: int = 2
    search_time_target_ms: int = 500
    reranker_enabled: bool = True
    # ISSUE-3: queries longer than this are rejected (HTTP 400) — a huge
    # query would blow the D-S-7 time budget on CPU embedding.
    max_query_length: int = 500
    # CR-3/CR-14: dense-only hits with cosine below this threshold are
    # dropped and the dense source does not count toward mixed-hit badges
    # (BGE-M3 gives >0 cosine for any two texts; without a threshold the
    # sens/oba modes "match" the whole corpus). Lexical hits are never
    # thresholded; 0.0 disables the filtering. Value 0.45 tuned on REAL
    # model measurements (2026-12-28): original-text queries — real words
    # 0.39-0.58, gibberish 0.33-0.40.
    min_dense_score: float = 0.45


_KNOWN_KEYS: dict[str, type] = {
    "results_per_page": int,
    "ascii_fallback_threshold": int,
    "search_time_budget_s": int,
    "search_time_target_ms": int,
    "reranker_enabled": bool,
    "max_query_length": int,
    "min_dense_score": float,
}

_MIN_VALUES = {
    "results_per_page": 1,
    "ascii_fallback_threshold": 0,
    "search_time_budget_s": 1,
    "search_time_target_ms": 1,
    "max_query_length": 1,
    "min_dense_score": 0,
}


def load_config(path: str | Path | None = None) -> SearchConfig:
    file = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if not file.is_file():
        return SearchConfig()
    with file.open("rb") as f:
        data = tomllib.load(f)

    unknown = set(data) - set(_KNOWN_KEYS)
    if unknown:
        raise ValueError(f"unknown config keys: {sorted(unknown)}")
    for key, expected in _KNOWN_KEYS.items():
        if key not in data:
            continue
        value = data[key]
        # bool is a subclass of int; reject it where an int is expected.
        if expected is int and isinstance(value, bool):
            raise ValueError(f"config key {key} must be an integer")
        if not isinstance(value, expected):
            raise ValueError(f"config key {key} must be a {expected.__name__}")

    config = SearchConfig(**{key: data[key] for key in _KNOWN_KEYS if key in data})
    _validate(config)
    return config


def _validate(config: SearchConfig) -> None:
    for name, minimum in _MIN_VALUES.items():
        if getattr(config, name) < minimum:
            raise ValueError(f"config key {name} must be at least {minimum}")
