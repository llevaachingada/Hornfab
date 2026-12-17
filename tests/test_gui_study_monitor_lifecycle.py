from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HARNESS = Path(__file__).with_name("gui_study_monitor_lifecycle.mjs")


def test_study_monitor_lifecycle_dom_stub():
    """Stage 1 UI: paginated monitor list, root-qualified links, filter preservation, manual
    refresh, and a Results metadata poll that detects a worker/status change without re-fetching
    observations for a stale recorded runner."""
    result = subprocess.run(
        ["node", str(HARNESS)],
        capture_output=True, text=True, timeout=120, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "study monitor lifecycle ok" in result.stdout
