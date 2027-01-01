"""Runs the e2e behavior suite (tests/e2e/) inside the standard pytest gate.

CR-33: the new UI test suite (node:test + jsdom, black-box) runs alongside
the legacy jsdom suite (test_js_dom.py) until the migration is accepted;
both suites must stay green (the old one is not weakened). Skips when node
or jsdom is missing, like the rest of the JS gates.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_e2e_suite() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    if not (REPO_ROOT / "node_modules" / "jsdom").exists():
        pytest.skip("jsdom is not installed (run: npm install)")

    # Node's `--test <dir>` form is unreliable across versions: pass files.
    test_files = sorted(
        str(p.relative_to(REPO_ROOT)) for p in (REPO_ROOT / "tests" / "e2e").glob("*/*.test.js")
    )
    if not test_files:
        pytest.skip("no e2e tests found")
    result = subprocess.run(
        [node, "--test", *test_files],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, f"e2e suite failed:\n{result.stdout}\n{result.stderr}"
