"""Bounded CPU alignment refinement: the grid/margin logic, the bound, and no solver calls.

Everything here is offline. The grid logic is exercised through an injected metric surface (so a
coarse miss and a fine pass can be constructed exactly); the stored-field adapter is exercised on
a synthetic in-memory ``inst`` (never a ``system_runs`` case, so no field fixture is required).
"""
from __future__ import annotations

import inspect
import math

import numpy as np
import pytest

from hornlab_search.system import alignment_refinement as ar
from hornlab_search.system import speaker_score as ss


# --------------------------------------------------------------------------- the bound itself

def test_coarse_grid_is_the_senior_replay_grid():
    delays = np.asarray(ar.COARSE_DELAY_OFFSETS_MS, float)
    gains = np.asarray(ar.COARSE_GAIN_DB, float)
    assert delays.size == 57 and gains.size == 37
    assert delays[0] == pytest.approx(-0.7) and delays[-1] == pytest.approx(0.7)
    assert np.diff(delays) == pytest.approx(0.025, abs=1e-12)
    assert gains[0] == pytest.approx(-4.5) and gains[-1] == pytest.approx(4.5)
    assert np.diff(gains) == pytest.approx(0.25, abs=1e-12)


def test_tolerance_footprint_is_the_exact_25_point_grid():
    off_d, off_g = ar.tolerance_offsets()
    assert off_d.size == off_g.size == ar.TOLERANCE_POINTS == 5
    assert off_d[[0, -1]] == pytest.approx([-0.05, 0.05])
    assert off_g[[0, -1]] == pytest.approx([-0.5, 0.5])
    # The coarse window (2 grid steps) and the fine window (40 delay / 20 gain steps) are the same
    # 25 points; that is why each estimate is an exact verification, not an approximation.
    assert ar.COARSE_FOOTPRINT_DELAY_HALF * 0.025 == pytest.approx(ar.TOLERANCE_DELAY_MS)
    assert ar.COARSE_FOOTPRINT_GAIN_HALF * 0.25 == pytest.approx(ar.TOLERANCE_GAIN_DB)
    assert ar.FINE_FOOTPRINT_DELAY_HALF * ar.FINE_DELAY_STEP_MS == pytest.approx(ar.TOLERANCE_DELAY_MS)
    assert ar.FINE_FOOTPRINT_GAIN_HALF * ar.FINE_GAIN_STEP_DB == pytest.approx(ar.TOLERANCE_GAIN_DB)


def test_robust_field_takes_the_worst_over_the_footprint_and_crops_edges():
    """Brute force over the footprint offsets must equal the filtered field."""
    rng = np.random.default_rng(7)
    lim = rng.normal(size=(9, 8))
    robust, (half_d, half_g) = ar.robust_field(lim, half_delay=2, half_gain=2)
    assert robust.shape == (9 - 4, 8 - 4)
    for i in range(robust.shape[0]):
        for j in range(robust.shape[1]):
            window = lim[i:i + 2 * half_d + 1, j:j + 2 * half_g + 1]
            assert robust[i, j] == pytest.approx(window.max())


def test_subsampled_footprint_visits_only_every_20th_delay_and_every_10th_gain():
    lim = np.zeros((145, 81))
    lim[40, 20] = 5.0                                    # a visited node
    robust, _ = ar.robust_field(lim, half_delay=40, half_gain=20,
                                stride_delay=20, stride_gain=10)
    assert robust[0, 0] == pytest.approx(5.0)
    lim[41, 20] = 7.0                                    # one index off: not visited
    robust, _ = ar.robust_field(lim, half_delay=40, half_gain=20,
                                stride_delay=20, stride_gain=10)
    assert robust[0, 0] == pytest.approx(5.0)
    lim[40, 29] = 9.0                                    # gain stride 10, so 29 is not visited
    robust, _ = ar.robust_field(lim, half_delay=40, half_gain=20,
                                stride_delay=20, stride_gain=10)
    assert robust[0, 0] == pytest.approx(5.0)
    lim[60, 30] = 4.0                                    # (40, 20) -> (60, 30) is a visited node
    robust, _ = ar.robust_field(lim, half_delay=40, half_gain=20,
                                stride_delay=20, stride_gain=10)
    assert robust[0, 0] == pytest.approx(5.0)


def test_limits_and_close_miss_default_are_the_senior_values():
    assert (ar.LIMIT_SEATED_LOSS_DB, ar.LIMIT_ON_AXIS_RIPPLE_DB,
            ar.LIMIT_VERTICAL_DROP_DB) == (3.0, 3.0, 6.0)
    assert ar.CLOSE_MISS_DB == 0.55
    assert ar.FCS_HZ == (850.0, 875.0, 900.0, 1000.0)
    assert ar.FINE_DELAY_STEP_MS == 0.00125 and ar.FINE_DELAY_HALF_STEPS == 72
    assert ar.FINE_GAIN_STEP_DB == 0.025 and ar.FINE_GAIN_HALF_STEPS == 40
    assert ar.FINE_GAIN_ABS_MAX_DB == 4.5


def test_the_module_calls_no_solver_and_imports_no_installed_builder():
    source = inspect.getsource(ar)
    assert "speaker_solve" not in source
    assert "build_installed" not in source
    assert "solve_case" not in source
    # The refinement reads its fields through the score module, which it imports read-only.
    assert "speaker_score as ss" in source
    assert ss.SPEAKER_SCORE_ID not in source


# --------------------------------------------------------------------------- injected surface

class _WellSurface:
    """A synthetic tolerance surface: ``lim = (dd/wd)^2 + (dg/wg)^2 - b`` for one slope list.

    ``metrics`` and ``exact`` read the SAME function, so the module's margin-agreement check is
    meaningful; the coarse grid steps (0.025 ms / 0.25 dB) straddle the well while the fine grid
    (0.00125 ms / 0.025 dB) can land on it. That is exactly a close miss that refinement rescues.
    """

    def __init__(self, *, bias_db: float, seed_ms: float = 0.5, delay_centre_ms: float | None = None,
                 gain_centre_db: float = 0.125, width_ms: float = 0.08, width_db: float = 0.7071,
                 support: str = "SUPPORTED", metric_split=(1.0, 1.0, 1.0)):
        self.bias_db = float(bias_db)
        self.seed_ms = float(seed_ms)
        self.delay_centre_ms = (self.seed_ms + 0.0125 if delay_centre_ms is None
                                else float(delay_centre_ms))
        self.gain_centre_db = float(gain_centre_db)
        self.width_ms = float(width_ms)
        self.width_db = float(width_db)
        self.support = support
        self.split = metric_split
        self.calls: list[tuple[str, str, np.ndarray, np.ndarray]] = []

    def delay_seed_ms(self, fc):
        return self.seed_ms

    def _limiting(self, delays, gains):
        dd, gg = np.meshgrid(np.asarray(delays, float), np.asarray(gains, float), indexing="ij")
        return (((dd - self.delay_centre_ms) / self.width_ms) ** 2
                + ((gg - self.gain_centre_db) / self.width_db) ** 2 - self.bias_db)

    def metrics(self, fc, slope, delays_ms, gains_db):
        self.calls.append(("metrics", slope, np.asarray(delays_ms, float),
                           np.asarray(gains_db, float)))
        lim = self._limiting(delays_ms, gains_db)
        a, b, c = self.split
        return {"loss": ar.LIMIT_SEATED_LOSS_DB + a * lim,
                "ripple": ar.LIMIT_ON_AXIS_RIPPLE_DB + b * lim,
                "drop": ar.LIMIT_VERTICAL_DROP_DB + c * lim}

    def exact(self, fc, slope, delays_ms, gains_db):
        self.calls.append(("exact", slope, np.asarray(delays_ms, float),
                           np.asarray(gains_db, float)))
        lim = self._limiting(delays_ms, gains_db).ravel()
        a, b, c = self.split
        return {"loss": ar.LIMIT_SEATED_LOSS_DB + a * lim,
                "ripple": ar.LIMIT_ON_AXIS_RIPPLE_DB + b * lim,
                "drop": ar.LIMIT_VERTICAL_DROP_DB + c * lim,
                "support": [self.support] * lim.size,
                "verdict": ["PASS"] * lim.size}

    def fine_calls(self):
        return [c for c in self.calls if c[0] == "metrics" and c[2].size == 145]


def test_coarse_search_reports_its_winner_and_margin():
    surface = _WellSurface(bias_db=1.0)
    row = ar.coarse_search(900.0, surface)
    assert row["slope"] == ss.CROSSOVER_TYPES[0]
    assert row["woofer_delay_ms"] == pytest.approx(0.5)
    assert row["horn_gain_db"] == pytest.approx(0.0)
    assert row["margin_db"] == pytest.approx(-0.3916165471, abs=1e-9)
    coarse = [c for c in surface.calls if c[2].size == 57]
    assert [c[1] for c in coarse] == list(ss.CROSSOVER_TYPES)


def test_a_close_miss_is_refined_into_a_pass_and_keeps_the_coarse_row():
    surface = _WellSurface(bias_db=1.0)
    row = ar.refine_fc(900.0, surface)
    assert row["status"] == ar.REFINED_PASS
    assert row["coarse"]["margin_db"] == pytest.approx(-0.3916165471, abs=1e-9)
    assert row["refined"]["margin_db"] == pytest.approx(0.1093654098, abs=1e-9)
    assert row["margin_db"] == pytest.approx(row["refined"]["margin_db"])
    assert row["refined"]["woofer_delay_ms"] == pytest.approx(0.5125, abs=1e-12)
    assert row["refined"]["horn_gain_db"] == pytest.approx(0.125, abs=1e-12)
    assert row["slope"] == ss.CROSSOVER_TYPES[0]
    assert row["reason"] == ""


def test_a_close_miss_that_does_not_pass_reports_refined_miss():
    surface = _WellSurface(bias_db=0.85)
    row = ar.refine_fc(900.0, surface)
    assert row["status"] == ar.REFINED_MISS
    assert -0.55 <= row["coarse"]["margin_db"] < 0.0
    assert row["coarse"]["margin_db"] < row["refined"]["margin_db"] < 0.0
    assert row["margin_db"] == pytest.approx(row["refined"]["margin_db"])


def test_a_far_miss_is_not_refined_and_keeps_its_coarse_margin():
    surface = _WellSurface(bias_db=0.2)
    row = ar.refine_fc(900.0, surface)
    assert row["status"] == ar.COARSE_MISS_FAR
    assert row["refined"] is None
    assert row["margin_db"] == pytest.approx(-1.1916165471, abs=1e-9)
    assert "outside the 0.55 dB close-miss window" in row["reason"]
    assert surface.fine_calls() == []


def test_a_coarse_pass_is_not_refined_unless_forced():
    surface = _WellSurface(bias_db=2.0)
    row = ar.refine_fc(900.0, surface)
    assert row["status"] == ar.COARSE_ROBUST_PASS
    assert row["refined"] is None and row["reason"] == ""
    assert surface.fine_calls() == []
    forced_surface = _WellSurface(bias_db=2.0)
    forced = ar.refine_fc(900.0, forced_surface, force=True)
    assert forced["status"] == ar.REFINED_PASS
    assert forced["refined"]["margin_db"] > forced["coarse"]["margin_db"]
    assert len(forced_surface.fine_calls()) == 1


def test_the_close_miss_window_is_a_parameter_not_a_new_threshold():
    surface = _WellSurface(bias_db=0.2)          # coarse margin -1.19 dB: a far miss by default
    row = ar.refine_fc(900.0, surface, close_miss_db=1.5)
    assert row["refined"] is not None
    assert row["status"] in (ar.REFINED_PASS, ar.REFINED_MISS)


def test_refined_report_names_the_limiting_metric_and_each_worst_column():
    surface = _WellSurface(bias_db=1.0)
    row = ar.refine_fc(900.0, surface)
    assert row["limiting_metric"] in ("seated_loss", "on_axis_ripple", "vertical_drop")
    # worst is the per-column maximum over the 25 points, not the values at the binding point.
    delays = row["refined"]["woofer_delay_ms"] + np.linspace(-0.05, 0.05, 5)
    gains = row["refined"]["horn_gain_db"] + np.linspace(-0.5, 0.5, 5)
    lim = surface._limiting(delays, gains)
    assert row["worst"]["loss_db"] == pytest.approx(3.0 + lim.max(), abs=1e-9)
    assert row["worst"]["ripple_db"] == pytest.approx(3.0 + lim.max(), abs=1e-9)
    assert row["worst"]["drop_db"] == pytest.approx(6.0 + lim.max(), abs=1e-9)
    assert row["margin_db"] == pytest.approx(-lim.max(), abs=1e-9)


def test_worst_point_names_the_binding_metric_and_keeps_each_column_maximum():
    """The margin is set by the residual that is closest to its own limit; the columns are maxima."""
    worst = ar._worst_point(loss=[1.0, 3.2], ripple=[2.0, 1.0], drop=[4.0, 7.5])
    assert worst["margin_db"] == pytest.approx(-1.5)
    assert worst["limiting_metric"] == "vertical_drop"
    assert worst["worst"] == {"loss_db": 3.2, "ripple_db": 2.0, "drop_db": 7.5}
    seated = ar._worst_point(loss=[3.4], ripple=[0.0], drop=[0.0])
    assert (seated["margin_db"], seated["limiting_metric"]) == (
        pytest.approx(-0.4), "seated_loss")
    ripple = ar._worst_point(loss=[0.0], ripple=[2.9], drop=[0.0])
    assert (ripple["margin_db"], ripple["limiting_metric"]) == (
        pytest.approx(0.1), "on_axis_ripple")


def test_selected_nominal_metrics_are_read_at_the_winner_only():
    surface = _WellSurface(bias_db=1.0)
    row = ar.refine_fc(900.0, surface)
    lim = surface._limiting([row["refined"]["woofer_delay_ms"]], [row["refined"]["horn_gain_db"]])
    assert row["selected_nominal"]["seated_loss_db"] == pytest.approx(3.0 + lim[0, 0], abs=1e-9)
    assert row["selected_nominal"]["ripple_db"] == pytest.approx(3.0 + lim[0, 0], abs=1e-9)
    assert row["selected_nominal"]["drop_db"] == pytest.approx(6.0 + lim[0, 0], abs=1e-9)


def test_unsupported_support_is_not_a_miss_and_never_raises():
    surface = _WellSurface(bias_db=1.0, support="INSUFFICIENT_SUPPORT")
    row = ar.refine_fc(900.0, surface)
    assert row["status"] == ar.UNSUPPORTED
    assert row["margin_db"] == pytest.approx(-0.3916165471, abs=1e-9)
    assert "INSUFFICIENT_SUPPORT" in row["reason"]
    assert row["refined"] is None and surface.fine_calls() == []


def test_grid_and_exact_disagreement_raises_instead_of_reporting():
    class _Inconsistent(_WellSurface):
        def exact(self, fc, slope, delays_ms, gains_db):
            out = super().exact(fc, slope, delays_ms, gains_db)
            out["drop"] = out["drop"] + 0.05
            return out

    with pytest.raises(ar.RefinementInconsistent, match="disagree"):
        ar.refine_fc(900.0, _Inconsistent(bias_db=1.0))


def test_a_missing_case_is_unsupported_rows_not_an_exception(tmp_path):
    out = ar.refine_case(tmp_path / "absent", (850.0, 900.0))
    assert len(out["rows"]) == 2
    assert {r["status"] for r in out["rows"]} == {ar.UNSUPPORTED}
    assert all(r["reason"] for r in out["rows"])
    assert all(r["coarse"] is None for r in out["rows"])


# --------------------------------------------------------------------------- stored-field adapter

class _Obs:
    def __init__(self, horizontal, vertical):
        self.horizontal = horizontal
        self.vertical = vertical


def _synthetic_ctx(nf: int = 61):
    """A minimal in-memory installed grid (no case directory): 73 stored angles, 2 cuts."""
    freqs = np.geomspace(450.0, 1800.0, nf)
    angles = np.linspace(-90.0, 90.0, 73)
    na = angles.size
    obs = _Obs(np.arange(na), np.arange(na, 2 * na))
    i0 = int(np.argmin(np.abs(angles)))
    ramp = 0.6 * np.sin(np.linspace(0.0, 2.0 * np.pi, nf))[:, None]
    columns = np.arange(2 * na)[None, :]
    phase_h = np.exp(1j * 0.013 * np.arange(nf))[:, None]
    phase_w = np.exp(-1j * 0.021 * np.arange(nf))[:, None]
    inst = {"freqs": freqs, "angles": angles, "obs": obs, "i0": i0,
            "p_horn": 2.0e-5 * 10.0 ** ((90.0 + ramp + 0.0 * columns) / 20.0) * phase_h,
            "p_woofer": 2.0e-5 * 10.0 ** ((86.0 + ramp + 0.0 * columns) / 20.0) * phase_w}
    return {"inst": inst}


def test_field_surface_grid_and_exact_agree_on_the_same_points():
    """The vectorised band metrics and the production primitives must read the same surface."""
    surface = ar.FieldSurface(_synthetic_ctx())
    delays = np.array([0.40, 0.45])
    gains = np.array([0.0, 1.0])
    grid = surface.metrics(900.0, "LR4", delays, gains)
    exact = surface.exact(900.0, "LR4", delays, gains)
    assert exact["support"] == ["SUPPORTED", "SUPPORTED"]
    for key in ("loss", "ripple", "drop"):
        assert grid[key][0][0] == pytest.approx(float(exact[key][0]), abs=1e-9)
        assert grid[key][1][1] == pytest.approx(float(exact[key][1]), abs=1e-9)


def test_field_surface_delay_seed_is_the_phase_rule():
    surface = ar.FieldSurface(_synthetic_ctx())
    inst = surface.ctx["inst"]
    expected = ss.phase_delay_tau(inst["freqs"], inst["p_horn"][:, inst["i0"]],
                                  inst["p_woofer"][:, inst["i0"]], 900.0)["tau_ms"]
    assert surface.delay_seed_ms(900.0) == pytest.approx(expected)


def test_refine_fc_runs_end_to_end_on_the_stored_field_adapter():
    surface = ar.FieldSurface(_synthetic_ctx())
    row = ar.refine_fc(900.0, surface)
    assert row["fc"] == 900.0
    assert row["status"] in (ar.COARSE_ROBUST_PASS, ar.COARSE_MISS_FAR, ar.REFINED_PASS,
                             ar.REFINED_MISS)
    assert row["limiting_metric"] in (None, "seated_loss", "on_axis_ripple", "vertical_drop")
    assert math.isfinite(row["margin_db"])
    assert set(row["worst"]) == {"loss_db", "ripple_db", "drop_db"}
