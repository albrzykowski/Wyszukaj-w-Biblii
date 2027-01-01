"""Runs the jsdom GUI suite (tests/ui/) inside the standard pytest gate.

Plan S3: when node and the jsdom package are installed (nix-shell + one-time
`npm install`), the GUI suite runs with the rest of the tests; otherwise it
skips, so plain venv environments stay green.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_js_dom_suite() -> None:
    # Given
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    if not (REPO_ROOT / "node_modules" / "jsdom").exists():
        pytest.skip("jsdom is not installed (run: npm install)")

    # Node's `--test <dir>` form is unreliable across versions: pass files.
    test_files = sorted(
        str(p.relative_to(REPO_ROOT)) for p in (REPO_ROOT / "tests" / "ui").glob("*.test.js")
    )
    if not test_files:
        pytest.skip("no JS DOM tests found")
    # When
    result = subprocess.run(
        [node, "--test", *test_files],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    # Then
    assert result.returncode == 0, f"jsdom suite failed:\n{result.stdout}\n{result.stderr}"
