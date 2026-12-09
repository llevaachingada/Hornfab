"""Live-index strip contract (WP2 GUI): wording for each state, and display-only behaviour."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
HARNESS = Path(__file__).with_name("explorer_live_strip.mjs")


def test_explorer_live_strip_contract():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/explorer_live_strip.mjs` where it is")
    result = subprocess.run([node, str(HARNESS)], capture_output=True, text=True, timeout=180,
                            cwd=str(ROOT))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "explorer live strip ok" in result.stdout
