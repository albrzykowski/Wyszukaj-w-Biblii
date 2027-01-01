from pathlib import Path

import pytest

from app.search.config import SearchConfig, load_config


def test_defaults_when_file_missing(tmp_path: Path) -> None:
    # Given / When
    config = load_config(tmp_path / "search.toml")
    # Then
    assert config == SearchConfig()
    assert config.results_per_page == 25
    assert config.search_time_budget_s == 2
    assert config.search_time_target_ms == 500


def test_loads_values_from_file(tmp_path: Path) -> None:
    # Given
    file = tmp_path / "search.toml"
    file.write_text(
        "results_per_page = 10\n",
        encoding="utf-8",
    )
    # When
    config = load_config(file)
    # Then
    assert config.results_per_page == 10


def test_unknown_key_raises(tmp_path: Path) -> None:
    # Given
    file = tmp_path / "search.toml"
    file.write_text("results_per_pge = 10\n", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="unknown config keys"):
        load_config(file)


def test_wrong_type_raises(tmp_path: Path) -> None:
    # Given
    file = tmp_path / "search.toml"
    file.write_text("results_per_page = 'many'\n", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="results_per_page"):
        load_config(file)


def test_bool_for_int_raises(tmp_path: Path) -> None:
    # Given
    # bool is a subclass of int in Python; the loader must reject it anyway.
    file = tmp_path / "search.toml"
    file.write_text("results_per_page = true\n", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="results_per_page"):
        load_config(file)


def test_nonpositive_value_raises(tmp_path: Path) -> None:
    # Given
    file = tmp_path / "search.toml"
    file.write_text("results_per_page = 0\n", encoding="utf-8")
    # When / Then
    with pytest.raises(ValueError, match="results_per_page"):
        load_config(file)


def test_repo_config_file_loads_and_matches_deployment() -> None:
    # Given
    # config/search.toml is the DEPLOYMENT config (mounted into the container);
    # it may deliberately differ from the code defaults. Assert it parses and
    # holds the tuned values (CR-19: no reranker/dense keys anymore).
    repo_config = Path(__file__).resolve().parents[2] / "config" / "search.toml"
    # When
    config = load_config(repo_config)
    # Then
    assert config.results_per_page == 25
    assert config.search_time_budget_s == 2
    assert config.search_time_target_ms == 500


def test_issue3_max_query_length_is_part_of_the_deployment_config() -> None:
    # Given
    repo_config = Path(__file__).resolve().parents[2] / "config" / "search.toml"
    # When
    config = load_config(repo_config)
    # Then
    assert config.max_query_length == 500


def test_cr19_removed_keys_are_unknown(tmp_path: Path) -> None:
    # Given
    # CR-19/CR-21 removed knobs; a stale config must fail loudly.
    file = tmp_path / "search.toml"
    # When / Then
    file.write_text("reranker_enabled = false\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config keys"):
        load_config(file)
    file.write_text("min_dense_score = 0.45\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config keys"):
        load_config(file)
    file.write_text("ascii_fallback_threshold = 10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config keys"):
        load_config(file)
