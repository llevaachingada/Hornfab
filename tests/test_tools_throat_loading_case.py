"""Tests for the WP0 ``bb_h`` throat-loading case tool.

These tests are CPU-only and solver-free. They exercise the real replay path
(``objective.replay.replay_run_dir``), the historical study rule, the exact-900 Hz interpolation
support flag, and both the v11 objective and ``gate_audit`` loading policies.
"""
from __future__ import annotations

import ast
import builtins
import importlib.util
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOL_PATH = REPO / "tools" / "analysis" / "throat_loading_case.py"

H065_J = 4.6755183089792665
H065_TH025_J = 4.678685677764932
CONTROL_J = 8.120908895342117
H065_MIN_R = 0.8638432119292511
H065_MIN_HZ = 896.28
CONTROL_MIN_R = 0.9908789007709835
STUDY_FLOOR = 0.8908789007709835
H065_MARGIN = 0.0270356888417324
H065_R900 = 0.8743265431342389
H065_TH025_R900 = 1.0990930520881694
H065_V11_MIN = 0.9948894300149006
H065_LFP20 = 540.2390163088302

FORBIDDEN_SOLVER_MODULES = (
    "hornlab_search.solve.beat",
    "hornlab_search.solve.bempp",
    "hornlab_search.solve.worker",
    "hornlab_beat_bem",
    "hornlab_bempp_bem",
    "hornlab_mesher",
    "gmsh",
)


def _load_tool():
    name = "wp0_throat_loading_case_under_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tool():
    return _load_tool()


@pytest.fixture(scope="module")
def report(tool):
    return tool.compute_report(REPO)


@pytest.fixture(scope="module")
def rows(report):
    return {row["job"]: row for row in report["rows"]}


# ------------------------------------------------------------------ exact replay parity


def test_exact_replay_j_for_primary_rows(rows):
    assert rows["h065"]["j"] == H065_J
    assert rows["h065_th025"]["j"] == H065_TH025_J
    assert rows["control"]["j"] == CONTROL_J
    for job in ("h065", "h065_th025", "control"):
        assert rows[job]["status"] == "exact_complete"
        assert rows[job]["parity_delta_computed"] == 0.0
        assert rows[job]["expected_j"] == rows[job]["j"]
    # The control has no stored target to verify against; its replay parity_delta is null, not 0.
    assert rows["control"]["parity_delta"] is None
    assert rows["control"]["brief_source"] == "reconstructed_from_matched_run"


def test_all_manifest_rows_reproduce_frozen_j(rows):
    assert len(rows) == 16
    for job, row in rows.items():
        assert row["status"] == "exact_complete", job
        assert row["j"] == row["expected_j"], job


def test_manifest_has_no_duplicate_physical_solves(report):
    ids = [row["physical_id"] for row in report["rows"]]
    assert len(ids) == len(set(ids)) == 16
    assert report["duplicate_groups"] == []


# ------------------------------------------------------------------ study rule


def test_study_rule_h065_fails_at_896_28(rows):
    study = rows["h065"]["study_rule"]
    assert study["filter_hz"] == 880.0
    assert study["upper_cap_hz"] is None
    assert study["min_R_hz"] == H065_MIN_HZ
    assert study["min_R"] == H065_MIN_R
    assert study["control_min_R"] == CONTROL_MIN_R
    assert study["floor"] == STUDY_FLOOR
    assert math.isclose(study["margin"], H065_MARGIN, rel_tol=0.0, abs_tol=1e-15)
    assert study["verdict"] == "fail"
    assert study["deficient_sample_count"] == 1
    assert study["deficient_band_width_hz"] == 0.0


def test_study_rule_h065_th025_passes(rows):
    study = rows["h065_th025"]["study_rule"]
    assert study["verdict"] == "pass"
    assert study["min_R"] == 0.9928263650473254
    assert study["min_R_hz"] == 2677.73
    assert study["margin"] < 0.0


# ------------------------------------------------------------------ exact 900 Hz support


def test_exact_900_is_interpolated_not_measured(rows):
    exact = rows["h065"]["exact_900"]
    assert exact["frequency_hz"] == 900.0
    assert exact["support"] == "interpolated"
    assert exact["support"] != "measured"
    assert exact["R"] == H065_R900
    assert exact["R"] < rows["h065"]["study_rule"]["floor"]
    lo, hi = exact["bracket_hz"]
    assert lo < 900.0 < hi
    assert (lo, hi) == (896.28, 1027.68)

    exact_th025 = rows["h065_th025"]["exact_900"]
    assert exact_th025["support"] == "interpolated"
    assert exact_th025["R"] == H065_TH025_R900


def test_missing_values_are_null_with_a_reason(rows):
    allowed = {"measured", "interpolated", "missing"}
    for job, row in rows.items():
        exact = row["exact_900"]
        assert exact["support"] in allowed, job
        if exact["support"] == "missing":
            assert exact["R"] is None and exact["X"] is None and exact["reason"], job
        else:
            assert exact["R"] is not None and exact["X"] is not None, job
        assert row["LFP20_support"] in {
            "interpolated_between_samples", "grid_start_upper_bound", "missing"
        }, job
        if row["LFP20"] is None:
            assert row["LFP20_reason"], job
        else:
            # No extrapolation: the crossing bracket is inside the stored grid.
            bracket = row["LFP20_bracket_hz"]
            assert bracket and bracket[0] < bracket[-1], job


# ------------------------------------------------------------------ the three policies


def test_v11_objective_and_gate_audit_pass_h065(rows):
    row = rows["h065"]
    v11 = row["v11_objective"]
    assert v11["passed"] is True
    assert v11["window_hz"] == [900.0, 5600.0]
    assert v11["min_R"] == H065_V11_MIN
    assert v11["load_raw"] == 0.0

    gate = row["gate_audit"]
    assert gate["passed"] is True
    assert gate["unresolved"] is False
    assert gate["window_hz"] == [900.0, 5600.0]
    assert gate["min_R"] == H065_V11_MIN
    assert math.isclose(gate["lfp20_hz"], H065_LFP20, rel_tol=0.0, abs_tol=1e-9)
    assert gate["lfp20_x_ratio_hz"] <= row["fX"]


def test_three_policies_disagree_on_h065(rows):
    row = rows["h065"]
    assert row["study_rule"]["verdict"] == "fail"
    assert row["v11_objective"]["passed"] is True
    assert row["gate_audit"]["passed"] is True
    assert row["policies_agree"] is False
    # The binding study sample sits below F_X, outside both [900, ...] windows.
    assert row["study_rule"]["min_R_hz"] < row["f_actual_xo"] == 900.0


def test_h065_ri022_has_lower_j_but_fails_study_loading(rows):
    assert rows["h065_ri022"]["j"] < rows["h065"]["j"]
    assert rows["h065_ri022"]["study_rule"]["verdict"] == "fail"


def test_j_minus_load_is_diagnostic_and_load_is_zero(rows):
    for job, row in rows.items():
        assert row["terms"]["load"] == 0.0, job
        assert row["J_minus_load"] == row["j"], job


# ------------------------------------------------------------------ solver / write hygiene


def _imported_names(source: str) -> set[str]:
    """Every module name named by an ``import`` / ``from ... import`` statement."""
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
    return imported


def test_no_solver_import(tool, report):
    """The tool must not import a solver/mesher, independent of test order.

    The shared pytest process may already have imported solver modules for other tests, so a
    global ``name not in sys.modules`` assertion is order-dependent and wrong.  Check the tool's
    own source and its fresh-process import closure instead.
    """
    imported = _imported_names(TOOL_PATH.read_text(encoding="utf-8"))
    for name in FORBIDDEN_SOLVER_MODULES:
        assert not any(
            module == name or module.startswith(name + ".")
            for module in imported
        ), f"forbidden solver import {name} in tool source: {sorted(imported)}"

    script = (
        "import importlib.util, sys\n"
        f"path = {str(TOOL_PATH)!r}\n"
        "spec = importlib.util.spec_from_file_location('wp0_import_probe', path)\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(module)\n"
        f"forbidden = {FORBIDDEN_SOLVER_MODULES!r}\n"
        "bad = [name for name in forbidden if name in sys.modules]\n"
        "print('\\n'.join(bad))\n"
        "raise SystemExit(1 if bad else 0)\n"
    )
    env = dict(os.environ)
    for key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    ):
        env.setdefault(key, "1")
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(REPO),
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, (
        "fresh-process tool import pulled forbidden solver modules: "
        f"{proc.stdout!r} {proc.stderr!r}"
    )


def test_no_writes_outside_out(tool, tmp_path, monkeypatch):
    out = (tmp_path / "out").resolve()
    recorded: list[Path] = []

    orig_path_open = Path.open
    orig_mkdir = Path.mkdir
    orig_builtin_open = builtins.open
    orig_replace = os.replace
    orig_rename = os.rename

    def rec_path_open(self, mode="r", *args, **kwargs):
        if any(flag in mode for flag in "wax+"):
            recorded.append(Path(self).resolve())
        return orig_path_open(self, mode, *args, **kwargs)

    def rec_builtin_open(file, mode="r", *args, **kwargs):
        if not isinstance(file, int) and any(flag in mode for flag in "wax+"):
            recorded.append(Path(file).resolve())
        return orig_builtin_open(file, mode, *args, **kwargs)

    def rec_mkdir(self, *args, **kwargs):
        recorded.append(Path(self).resolve())
        return orig_mkdir(self, *args, **kwargs)

    def rec_replace(src, dst, *args, **kwargs):
        recorded.append(Path(dst).resolve())
        return orig_replace(src, dst, *args, **kwargs)

    def rec_rename(src, dst, *args, **kwargs):
        recorded.append(Path(dst).resolve())
        return orig_rename(src, dst, *args, **kwargs)

    monkeypatch.setattr(Path, "open", rec_path_open)
    monkeypatch.setattr(Path, "mkdir", rec_mkdir)
    monkeypatch.setattr(builtins, "open", rec_builtin_open)
    monkeypatch.setattr(os, "replace", rec_replace)
    monkeypatch.setattr(os, "rename", rec_rename)
    monkeypatch.setenv("MPLCONFIGDIR", str(out / ".mplconfig"))

    assert tool.main(["--out", str(out)]) == 0

    outside = [path for path in recorded
               if not (path == out or out in path.parents)]
    assert outside == [], outside
    for name in ("candidates.csv", "case.json", "manifest.json", "README.md", "z_rx.png"):
        assert (out / name).is_file(), name


def test_csv_and_json_are_byte_identical_on_rerun(tool, tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    assert tool.main(["--out", str(first)]) == 0
    assert tool.main(["--out", str(second)]) == 0
    for name in ("candidates.csv", "case.json", "manifest.json", "README.md"):
        assert (first / name).read_bytes() == (second / name).read_bytes(), name
    # The CSV/JSON carry no run-varying timestamps.
    for name in ("case.json", "manifest.json"):
        payload = json.loads((first / name).read_text(encoding="utf-8"))
        text = json.dumps(payload)
        assert "timestamp" not in text.lower()
        assert "generated_at" not in text.lower()
