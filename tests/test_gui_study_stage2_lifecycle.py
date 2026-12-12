from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HARNESS = Path(__file__).with_name("gui_study_stage2_lifecycle.mjs")


def test_stage2_learning_and_setup_tabs():
    """Stage 2 Results tabs: Learning composes existing recorded diagnostics; Setup exposes the
    recorded spec/policy/fitness/cohort/budget without any authoring action."""
    result = subprocess.run(
        ["node", str(HARNESS)],
        capture_output=True, text=True, timeout=120, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "stage 2 results tabs ok" in result.stdout
