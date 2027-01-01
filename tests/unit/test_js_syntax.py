"""JS syntax gate: every GUI script must pass `node --check` (plan S2).

Catches syntax errors before deployment; behavioral bugs are covered by the
jsdom suite in tests/ui/ (see AGENTS.md, GUI rules). Skips when node is not
installed (e.g. plain venv environments).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

STATIC_DIR = Path(__file__).resolve().parents[2] / "app" / "search" / "static"


def _node() -> str | None:
    return shutil.which("node")


@pytest.mark.parametrize("script", sorted(STATIC_DIR.glob("*.js")), ids=lambda p: p.name)
def test_js_script_passes_node_check(script: Path) -> None:
    # Given
    node = _node()
    if node is None:
        pytest.skip("node is not installed")
    # When
    result = subprocess.run(
        [node, "--check", str(script)], capture_output=True, text=True, timeout=30
    )
    # Then
    assert result.returncode == 0, f"node --check failed:\n{result.stderr}"


def test_static_dir_contains_scripts() -> None:
    # Given / When / Then
    # Guard against the gate silently passing on an empty/moved directory.
    assert list(STATIC_DIR.glob("*.js")), f"no JS files found in {STATIC_DIR}"
