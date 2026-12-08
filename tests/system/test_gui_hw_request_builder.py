"""P6b: ``data_hw_stage.build_request`` — recorded grids only, explicit missing support.

The builder assembles a Boundary Lab request overlay for one GUI simulation mode.  These tests
pin the four acceptance points: no invented frequency grid, coverage that lists what a recorded
run in this store actually contains, probes reused from a recorded ``smoke_request.json``, and an
authorization snapshot that never flips.

Everything runs on throwaway stores (run manifests and request JSON are test wiring, not a
solve) plus one read-only check against the canonical repository's readiness registry.  No
Boundary Lab staging, no solve, no GPU.
"""
from __future__ import annotations

import datetime
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw_stage as HWS  # noqa: E402
from hornlab_search.gui.data import clean  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
STORE = REPO / "system_runs"

#: The five keys a BL headless request overlay documents (reference.load_request).
REQUEST_KEYS = {"schema_version", "frequencies_hz", "excitation_port_ids",
                "include_project_observations"}


# --------------------------------------------------------------------------- fixtures


def _write_run(case_dir: Path, freqs: list[float], seconds: float = 30.0) -> Path:
    run = case_dir / "run"
    run.mkdir(parents=True)
    started = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    finished = started + datetime.timedelta(seconds=seconds)
    (run / "manifest.json").write_text(json.dumps({
        "status": "complete", "frequencies_hz": freqs,
        "started_at_utc": started.isoformat(),
        "finished_at_utc": finished.isoformat(),
    }), encoding="utf-8")
    return run


def _write_probes(case_dir: Path, probes: list[dict]) -> Path:
    case_dir.mkdir(parents=True, exist_ok=True)
    path = case_dir / "smoke_request.json"
    path.write_text(json.dumps({"schema_version": 1, "frequencies_hz": [700.0],
                                "probes": probes}), encoding="utf-8")
    return path


PROBES = [
    {"coordinate_frame": "project", "id": "on_axis_2m", "points_m": [[0.0, 0.0, 2.0]]},
    {"coordinate_frame": "project", "id": "up30_2m", "points_m": [[0.0, 1.0, 1.7320508]]},
]


def _store(tmp_path: Path, *, smoke: bool = True, wide: bool = True,
           low: bool = False) -> tuple[Path, Path]:
    root = tmp_path / "repo"
    store = root / "system_runs"
    base = store / "system"
    base.mkdir(parents=True)
    if smoke:
        _write_run(base / "proj_smoke" / "case_a", [250.0, 700.0, 1100.0], 12.0)
    if wide:
        _write_run(base / "proj_wide" / "case_b", HWS._log_grid(200.0, 2500.0, 25), 150.0)
    if low:
        _write_run(base / "proj_low" / "case_c", HWS._log_grid(20.0, 200.0, 12), 900.0)
    return root, store


# --------------------------------------------------------------------------- recorded grids


def test_diagnostic_smoke_reuses_the_recorded_smoke_grid(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    out = HWS.build_request(root, store, mode="diagnostic_smoke")
    assert out["mode"] == "diagnostic_smoke"
    request = out["request"]
    assert REQUEST_KEYS <= set(request)
    assert request["backend"] == "beat_cpu" and request["time_budget_s"] is None
    assert request["schema_version"] == 1
    assert request["frequencies_hz"] == [250.0, 700.0, 1100.0]
    assert request["excitation_port_ids"] == list(HWS._REFERENCE_PORTS)
    assert request["include_project_observations"] is True
    assert out["coverage"]["requested_frequencies"] == 3
    assert out["coverage"]["supported_frequencies"] == 3
    assert out["coverage"]["missing_frequencies"] == []
    assert out["estimate_text"].startswith("about 12 s")
    assert any("recorded run grid" in note for note in out["coverage"]["notes"])
    assert not any("no recorded frequency grid" in w for w in out["warnings"])
    json.dumps(clean(out), allow_nan=False)          # exactly what the server's _json writes


def test_wideband_merges_only_recorded_grids(tmp_path: Path) -> None:
    root, store = _store(tmp_path, low=True)
    out = HWS.build_request(root, store, mode="wideband_verification")
    grid = out["request"]["frequencies_hz"]
    assert grid == sorted(set(HWS._log_grid(20.0, 200.0, 12)) |
                          set(HWS._log_grid(200.0, 2500.0, 25)))
    assert grid[0] == 20.0 and grid[-1] == 2500.0
    assert len(grid) == out["coverage"]["requested_frequencies"] == 36   # 200 Hz is shared
    assert out["coverage"]["missing_frequencies"] == []
    assert "estimate unavailable" in out["estimate_text"]                # nothing on this exact grid


def test_an_empty_store_never_invents_a_grid(tmp_path: Path) -> None:
    root, store = _store(tmp_path, smoke=False, wide=False, low=False)
    before = sorted(p.relative_to(store).as_posix() for p in store.rglob("*"))
    out = HWS.build_request(root, store, mode="bass_alignment",
                            band_hz=[20.0, 200.0], sample_step_oct=1 / 12)
    after = sorted(p.relative_to(store).as_posix() for p in store.rglob("*"))
    assert before == after                                  # read-only: nothing was written
    assert out["request"]["frequencies_hz"] is None
    assert out["coverage"]["requested_frequencies"] is None
    assert out["coverage"]["supported_frequencies"] == 0
    assert any("no recorded frequency grid" in w for w in out["warnings"])
    assert any("no grid is synthesised" in w for w in out["warnings"])
    assert out["estimate_text"].startswith("estimate unavailable")


def test_documented_lowband_grid_is_not_used_as_a_request_grid(tmp_path: Path) -> None:
    """solve_presets still DISPLAYS the documented R3 grid; the builder must not request it."""
    root, store = _store(tmp_path, smoke=False, wide=False, low=False)
    displayed = next(p for p in HWS.solve_presets(root, store)["presets"]
                     if p["id"] == "lowband12")
    assert displayed["frequencies_hz"] is not None          # unchanged display behaviour
    assert displayed["recorded_runs"] == []
    out = HWS.build_request(root, store, mode="bass_alignment")
    assert out["request"]["frequencies_hz"] is None
    assert any("documented grid, not a recorded run" in note
               for note in out["coverage"]["notes"])


def test_recorded_lowband_grid_is_used_when_one_exists(tmp_path: Path) -> None:
    root, store = _store(tmp_path, smoke=False, wide=False, low=True)
    out = HWS.build_request(root, store, mode="bass_alignment", exact_xo_hz=180.0)
    grid = out["request"]["frequencies_hz"]
    assert grid == HWS._log_grid(20.0, 200.0, 12)
    assert out["coverage"]["missing_frequencies"] == []
    assert out["estimate_text"].startswith("about 900 s")
    # 180 Hz is inside the band but not on the grid: it is reported, never inserted.
    assert 180.0 not in grid
    assert any("exact_xo_hz 180 is not a requested frequency" in w
               for w in out["warnings"])


# --------------------------------------------------------------------------- coverage


def test_explicit_grid_reports_missing_support(tmp_path: Path) -> None:
    root, store = _store(tmp_path, low=False)
    out = HWS.build_request(root, store, mode="diagnostic_smoke",
                            frequencies_hz=[5000.0, 700.0, 20.0])
    request = out["request"]
    assert request["frequencies_hz"] == [20.0, 700.0, 5000.0]      # ascending, caller's points
    assert out["coverage"]["requested_frequencies"] == 3
    assert out["coverage"]["supported_frequencies"] == 1
    assert out["coverage"]["missing_frequencies"] == [20.0, 5000.0]
    assert any("caller-supplied" in note for note in out["coverage"]["notes"])
    assert any("not a solvability or accuracy claim" in note
               for note in out["coverage"]["notes"])


def test_band_filter_and_step_never_resample(tmp_path: Path) -> None:
    root, store = _store(tmp_path, smoke=False, wide=False, low=True)
    recorded = HWS._log_grid(20.0, 200.0, 12)
    # The recorded R3 grid is 12 log-spaced points over a decade: ~0.3029 octave per step.
    step = math.log2(200.0 / 20.0) / 11
    matching = HWS.build_request(root, store, mode="bass_alignment",
                                 band_hz=[20.0, 100.0], sample_step_oct=step)
    inside = [f for f in recorded if 20.0 <= f <= 100.0]
    assert matching["request"]["frequencies_hz"] == inside
    assert len(inside) < len(recorded)
    assert not any("sample_step_oct" in w for w in matching["warnings"])

    coarse = HWS.build_request(root, store, mode="bass_alignment", sample_step_oct=1.0)
    assert coarse["request"]["frequencies_hz"] == recorded       # unchanged, not resampled
    assert any("sample_step_oct" in w and "unchanged" in w for w in coarse["warnings"])

    outside = HWS.build_request(root, store, mode="bass_alignment", band_hz=[900.0, 1000.0])
    assert outside["request"]["frequencies_hz"] is None
    assert any("no grid is invented" in w for w in outside["warnings"])


def test_wideband_reports_the_low_band_gap(tmp_path: Path) -> None:
    root, store = _store(tmp_path, smoke=False, wide=True, low=False)
    out = HWS.build_request(root, store, mode="wideband_verification")
    assert out["request"]["frequencies_hz"] == HWS._log_grid(200.0, 2500.0, 25)
    assert out["coverage"]["missing_frequencies"] == []          # every requested point recorded
    assert not any("below the recorded wide-band top" in w for w in out["warnings"])
    out2 = HWS.build_request(root, store, mode="wideband_verification",
                             frequencies_hz=[20.0, 200.0, 2500.0])
    assert out2["coverage"]["missing_frequencies"] == [20.0]
    assert any("no recorded support" in note for note in out2["coverage"]["notes"])


# --------------------------------------------------------------------------- probes & inputs


def test_observation_ids_filter_recorded_probes_and_report_unknown(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    _write_probes(store / "system" / "proj_smoke" / "case_a", PROBES)
    out = HWS.build_request(root, store, mode="diagnostic_smoke",
                            observation_ids=["on_axis_2m", "ghost_probe"])
    assert out["request"]["probes"] == [PROBES[0]]
    assert any("ghost_probe" in w for w in out["warnings"])
    everything = HWS.build_request(root, store, mode="diagnostic_smoke")
    assert everything["request"]["probes"] == PROBES             # recorded set reused in full
    none = HWS.build_request(root, store, mode="diagnostic_smoke",
                             observation_ids=["ghost_probe"])
    assert "probes" not in none["request"]
    assert any("probes omitted" in w for w in none["warnings"])


def test_an_unrecorded_probe_set_is_reported_not_invented(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    out = HWS.build_request(root, store, mode="diagnostic_smoke")
    assert "probes" not in out["request"]
    assert any("no recorded probe set" in w for w in out["warnings"])


def test_source_ids_may_only_name_recorded_ports(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    out = HWS.build_request(root, store, mode="diagnostic_smoke",
                            source_ids=["excitation:horn"])
    assert out["request"]["excitation_port_ids"] == ["excitation:horn"]
    # A port recorded by a run manifest is accepted even when it is not a reference port.
    run = store / "system" / "proj_smoke" / "case_a" / "run" / "manifest.json"
    body = json.loads(run.read_text(encoding="utf-8"))
    body["excitation_port_ids"] = ["vented/voltage", "excitation:horn", "bl_motor12pr/voltage"]
    run.write_text(json.dumps(body), encoding="utf-8")
    recorded = HWS.build_request(root, store, mode="diagnostic_smoke",
                                 source_ids=["bl_motor12pr/voltage"])
    assert recorded["request"]["excitation_port_ids"] == ["bl_motor12pr/voltage"]
    with pytest.raises(HWS.StageArgError, match="not a recorded excitation port"):
        HWS.build_request(root, store, mode="diagnostic_smoke", source_ids=["excitation:bogus"])


def test_unknown_modes_and_backends_are_refused(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    with pytest.raises(HWS.StageArgError, match="mode"):
        HWS.build_request(root, store, mode="free_form_sweep")
    with pytest.raises(HWS.StageArgError, match="beat_cpu"):
        HWS.build_request(root, store, mode="diagnostic_smoke", backend="beat_cuda")
    with pytest.raises(HWS.StageArgError, match="time_budget_s"):
        HWS.build_request(root, store, mode="diagnostic_smoke", time_budget_s=-5)
    with pytest.raises(HWS.StageArgError, match="sample_step_oct"):
        HWS.build_request(root, store, mode="diagnostic_smoke", sample_step_oct=0)
    with pytest.raises(HWS.StageArgError, match="frequencies must be unique"):
        HWS.build_request(root, store, mode="diagnostic_smoke",
                          frequencies_hz=[700.0, 700.0])
    assert HWS.REQUEST_MODES == ("diagnostic_smoke", "crossover_development",
                                 "bass_alignment", "wideband_verification")


def test_time_budget_is_compared_never_enforced(tmp_path: Path) -> None:
    root, store = _store(tmp_path)
    out = HWS.build_request(root, store, mode="diagnostic_smoke", time_budget_s=5.0)
    assert out["request"]["frequencies_hz"] == [250.0, 700.0, 1100.0]
    assert any("below the recorded run time 12 s" in w for w in out["warnings"])
    assert out["estimate_text"].endswith("requested budget 5 s")


# --------------------------------------------------------------------------- authorization


def test_authorization_is_read_only_and_never_flipped(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root, store = _store(tmp_path)
    monkeypatch.setenv(HWS.ENV_ALLOW_SOLVE, "1")               # the flag alone is never enough
    before = HWS.authorization_state(root)
    out = HWS.build_request(root, store, mode="crossover_development",
                            exact_xo_hz=1100.0)
    after = HWS.authorization_state(root)
    assert before == after
    assert out["authorization"]["state"] == after
    assert out["authorization"]["allowed"] is False
    assert out["authorization"]["submit_locked"] is True
    assert "decision 6" in out["authorization"]["state"]["reason"]
    assert after["decision_recorded"] is False


def test_the_real_registry_still_refuses_the_solve(
        monkeypatch: pytest.MonkeyPatch) -> None:
    if not (REPO / HWS.READINESS_REL).is_file():
        pytest.skip("readiness registry absent")
    monkeypatch.setenv(HWS.ENV_ALLOW_SOLVE, "1")
    out = HWS.build_request(REPO, STORE, mode="diagnostic_smoke")
    assert out["authorization"]["allowed"] is False
    assert out["authorization"]["state"]["decision_recorded"] is False
    assert out["authorization"]["submit_locked"] is True
