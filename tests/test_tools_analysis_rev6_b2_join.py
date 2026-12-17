"""B2 installed dry join: the ledger refuses or blocks every control the packet names."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from conftest import requires_local_path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "analysis" / "rev6_b2_join.py"
PACKETS = ROOT / "system_runs" / "stage_plans_2026-11-30"

# The stage-plan packets are gitignored machine-local data (system_runs/). Both tests assert
# against the real packets, so they run in full where those exist and skip in a clean checkout;
# the assertions themselves are unchanged.
pytestmark = requires_local_path("system_runs/stage_plans_2026-11-30")


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                          cwd=str(ROOT))


def test_ledger_rows_and_controls(tmp_path: Path) -> None:
    assert PACKETS.is_dir(), f"missing fixtures: {PACKETS}"
    out = tmp_path / "ledger"
    res = _run("--packets", str(PACKETS), "--out", str(out), "--selftest")
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.loads((out / "join_ledger.json").read_text(encoding="utf-8"))
    assert data["schema"] == "hornlab.system.b2_join_ledger.v1"

    plans = [row for row in data["rows"] if row.get("evidence_sha256")]
    assert len(plans) == 3, data["rows"]
    for row in plans:
        assert row["dispatch_allowed"] is False
        assert row["evidence_sha256"]
        assert len(row["evidence_sha256"]) == 64
        assert row["files"] and all(len(item["sha256"]) == 64 for item in row["files"])
        assert "NO_DISPATCH_GRANT" in row["blockers"]
        assert "DRY_EVIDENCE_ONLY" in row["blockers"]

    controls = {c["control"]: c for c in data["controls"]}
    assert len(controls) == 7
    assert all(c["ok"] for c in controls.values()), controls
    assert "stale stage spec" in controls["stale spec: declared spec_id does not match the body"]["result"]
    assert "mesh mismatch" in controls["missing mesh evidence"]["result"]
    assert "NO_CASE_FOR_PLAN" in controls["replay miss: no case dir"]["result"]


def test_only_real_packets_are_read(tmp_path: Path) -> None:
    """A directory holding other JSON must not be read as a stage plan."""
    res = _run("--packets", str(PACKETS))
    rows = [r for r in res.stdout.splitlines() if r.startswith("| `")]
    assert "asset_mesh_summary" not in res.stdout
    assert len([r for r in rows if "BL_CAPABILITY" in r]) == 3
