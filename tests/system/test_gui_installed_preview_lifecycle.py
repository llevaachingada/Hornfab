from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "tests" / "gui_installed_preview_lifecycle.mjs"


def test_gui_installed_preview_lifecycle():
    """The component-preview panel is additive: zero requests on mount, no jobs path, latest-only
    debounce/coalescing, no POST when the independent cabinet field is absent, and null->gap
    rendering without inventing zeros."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/gui_installed_preview_lifecycle.mjs`")
    result = subprocess.run(
        [node, str(HARNESS)],
        capture_output=True, text=True, timeout=180, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "hw installed preview lifecycle ok" in result.stdout
