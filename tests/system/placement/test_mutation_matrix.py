"""WP7a 6.3 (Phase 4 slice): mutation harness for the implemented placement surface.

The full WP7a matrix pins 22 mutants across select, phase, entry and admission.  Those
modules are later work packages (7a-4/7a-5); this slice pins the eight mutants that target
the code delivered in Phase 4.1-4.5: signed depth, coarse-only dz, v1 clearance, AABB
substitution, support removal, absolute-y spacing, the demo woofer diameter and the phase
seed sign.  A surviving mutant fails this test; there is no "known survivor" allowance.

The report is written to ``runs/junit/placement_mutation_matrix.json`` (gitignored).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.system import crossover_study as X
from hornlab_search.system.boundarylab import collision as K
from hornlab_search.system.placement import (
    Cabinet,
    DEFAULT_POLICY,
    DriverGeometry,
    FrontierRequest,
    PASS,
    PredicateResult,
    SupportGeometry,
    UNPROVEN,
    VIOLATION,
    evaluate_f1,
    evaluate_f3,
    run_frontier,
)
from hornlab_search.system.placement import feasibility, frontier

from placement_fixtures import frustum_surface, home_surface

CABINET = Cabinet(width_mm=420.0, height_mm=620.0, depth_mm=420.0)
DRIVER = DriverGeometry(driver_id="faitalpro_12pr300", frame_od_mm=315.2, cutout_mm=283.0,
                        depth_mm=140.6, moving_diameter_mm=260.5, xmax_mm=4.92,
                        port_position="rear")
SUPPORT = SupportGeometry(model="support_unverified")


def _home_request() -> FrontierRequest:
    return FrontierRequest(horn=home_surface("A"), cabinet=CABINET, driver=DRIVER,
                           compression=None, support=SUPPORT, clearance="v2",
                           dz_mm=(-300.0,), y_w_mm=(140.0,), include_frame=False,
                           include_motor=False, include_compression=False)


def _placed(dy: float) -> K.Surface:
    return K.transform_surface(frustum_surface(), translation_mm=(0.0, dy, 0.0))


# --------------------------------------------------------------------------- killers

def _kill_ignore_rearward_dz() -> None:
    lo, _hi = frontier.dz_bounds(_home_request())
    assert lo < -300.0


def _kill_coarse_only() -> None:
    import dataclasses

    policy = dataclasses.replace(DEFAULT_POLICY, forward_projection_mm=250.0)
    request = FrontierRequest(horn=frustum_surface(), cabinet=CABINET, driver=DRIVER,
                              compression=None, support=SUPPORT, policy=policy,
                              clearance="v2", dz_mm=(-200.0, -190.0), y_w_mm=(140.0,),
                              include_frame=False, include_motor=False,
                              include_compression=False)
    result = run_frontier(request)
    assert any(abs(c.pose["dz_mm"] + 197.0) <= 0.5 for c in result.candidates)


def _kill_v1_clearance() -> None:
    report = evaluate_f1(_placed(273.0),
                         [("cabinet", Cabinet(width_mm=320.0, height_mm=500.0,
                                              depth_mm=360.0).box(), 3e-3)],
                         method="v2")
    assert report.status == VIOLATION


def _kill_aabb_pass() -> None:
    report = feasibility.evaluate_f1(_placed(273.0),
                                     [("cabinet", Cabinet(width_mm=320.0, height_mm=500.0,
                                                          depth_mm=360.0).box(), 3e-3)],
                                     method="v2")
    assert report.status == VIOLATION


def _kill_drop_support() -> None:
    horn = frustum_surface()
    result = feasibility.evaluate_f3(horn, cabinet=Cabinet(width_mm=320.0, height_mm=500.0,
                                                          depth_mm=360.0),
                                     driver=DRIVER, compression=None,
                                     support=SupportGeometry(model="unmodeled_cantilever"),
                                     dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                                     policy=DEFAULT_POLICY)
    assert result.status == UNPROVEN


def _kill_absolute_y() -> None:
    request = FrontierRequest(horn=frustum_surface(),
                              cabinet=Cabinet(width_mm=320.0, height_mm=500.0,
                                              depth_mm=360.0),
                              driver=DRIVER, compression=None,
                              support=SupportGeometry(model="unmodeled_cantilever"),
                              clearance="v2", dz_mm=(-300.0,), y_w_mm=(100.0,),
                              include_frame=False, include_motor=False,
                              include_compression=False)
    result = run_frontier(request)
    candidate = result.candidates[0]
    dy, y_w = candidate.pose["dy_mm"], candidate.pose["y_w_mm"]
    assert candidate.pose["s_y_mm"] == pytest.approx(abs(dy - y_w), abs=1e-9)
    assert candidate.pose["s_y_mm"] != pytest.approx(dy, abs=1e-6)


def _kill_demo_diameter() -> None:
    assert _home_request().max_legal_y_w_mm() == pytest.approx(149.4, abs=1e-9)


def _kill_seed_sign() -> None:
    fc, tau = 1000.0, 0.2
    freqs = np.array([fc])
    horn = np.exp(+2j * np.pi * freqs * tau * 1e-3)
    curve = X._Curve(label="on_axis", domain_id="mutation", azimuth_deg=0.0,
                     elevation_deg=0.0,
                     fields={"horn": horn[:, None], "woofer": np.ones((1, 1),
                                                                     dtype=np.complex128)},
                     bases={}, per_input={})
    seeded = X._phase_alignment_seed(freqs=freqs, curve=curve, fc=fc)
    assert seeded["relative_delay_ms"] == pytest.approx(tau, abs=1e-9)


# --------------------------------------------------------------------------- mutants

def _mut_ignore_rearward_dz(monkeypatch: pytest.MonkeyPatch) -> None:
    original = frontier.dz_bounds

    def clamped(request):
        lo, hi = original(request)
        return max(0.0, lo), hi

    monkeypatch.setattr(frontier, "dz_bounds", clamped)


def _mut_coarse_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(frontier, "_refine_dz_rows", lambda *a, **k: ([], {}))


def _mut_v1_clearance(monkeypatch: pytest.MonkeyPatch) -> None:
    original = feasibility._solid_distance

    def force_v1(surface, solid, method, cutoff):
        return original(surface, solid, "v1", cutoff)

    monkeypatch.setattr(feasibility, "_solid_distance", force_v1)


def _mut_aabb_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        feasibility, "evaluate_f1",
        lambda *a, **k: PredicateResult(predicate="F1_solid_clearance", status=PASS,
                                        witness={"mutant": "aabb"}))
    monkeypatch.setattr(
        frontier.F, "evaluate_f1",
        lambda *a, **k: PredicateResult(predicate="F1_solid_clearance", status=PASS,
                                        witness={"mutant": "aabb"}))


def _mut_drop_support(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        feasibility, "evaluate_f3",
        lambda *a, **k: PredicateResult(predicate="F3_support", status=PASS,
                                        witness={"mutant": "drop_support"}))


def _mut_absolute_y(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(frontier, "_spacing_mm", lambda horn_y, woofer_y: float(horn_y))


def _mut_demo_diameter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(feasibility.DriverGeometry, "frame_radius_mm",
                        property(lambda self: 130.5))


def _mut_seed_sign(monkeypatch: pytest.MonkeyPatch) -> None:
    original = X._phase_alignment_seed

    def flipped(**kwargs):
        out = original(**kwargs)
        if out.get("status") == "MEASURED":
            out = dict(out)
            out["relative_delay_ms"] = -out["relative_delay_ms"]
        return out

    monkeypatch.setattr(X, "_phase_alignment_seed", flipped)


MUTANTS = {
    "M03_ignore_rearward_dz": (_mut_ignore_rearward_dz, _kill_ignore_rearward_dz),
    "M04_coarse_only": (_mut_coarse_only, _kill_coarse_only),
    "M05_v1_clearance": (_mut_v1_clearance, _kill_v1_clearance),
    "M06_aabb_pass": (_mut_aabb_pass, _kill_aabb_pass),
    "M07_drop_support": (_mut_drop_support, _kill_drop_support),
    "M14_absolute_y": (_mut_absolute_y, _kill_absolute_y),
    "M15_demo_diameter": (_mut_demo_diameter, _kill_demo_diameter),
    "M10_seed_sign": (_mut_seed_sign, _kill_seed_sign),
}
PINNED_MUTANTS = 8


def test_every_mutant_is_killed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert len(MUTANTS) == PINNED_MUTANTS, (
        f"pinned mutant count {PINNED_MUTANTS}, collected {len(MUTANTS)}; a new mutant "
        "needs a new pin and a killer test")
    matrix: dict[str, dict] = {}
    survivors: list[str] = []
    for name, (apply, killer) in MUTANTS.items():
        with monkeypatch.context() as patch:
            apply(patch)
            try:
                killer()
            except AssertionError:
                matrix[name] = {"killed": True}
            else:
                matrix[name] = {"killed": False}
                survivors.append(name)
    report = Path("runs/junit/placement_mutation_matrix.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({"mutants": matrix, "survivors": survivors}, indent=2),
                      encoding="utf-8")
    assert not survivors, f"surviving mutants: {survivors}"
