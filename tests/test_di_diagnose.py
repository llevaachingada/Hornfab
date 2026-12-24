"""Agent A diagnosis tests: every gold fixture of 02_SCIENCE_RULEBOOK.md section 8 (diagnosis
rows), the rule-equality checks the brief requires, and the typed-status vocabulary.

Fixtures are synthetic CPU-only archives built exactly like ``tests/test_explorer.py::repo``
(handoff V-24: ``tests/di_fixtures.py`` may reuse these builders via plain imports once the
parent lands it; until then this module carries its own builders).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.design_intelligence import contracts as C
from hornlab_search.design_intelligence import diagnose as D
from hornlab_search.design_intelligence import mechanisms as M
from hornlab_search.design_intelligence.diagnose import diagnose
from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q
from hornlab_search.metrics.loading import integrated_deficit, sustained_onset_bounded
from hornlab_search.objective.scalar_v9 import _di_roughness
from hornlab_search.solve.cache import save_response
from hornlab_search.types import Response

ANG = np.arange(-90.0, 90.0001, 2.5)          # 73 samples, 0 included, 2.5 deg steps
FREQS = [round(f, 4) for f in np.geomspace(500.0, 8000.0, 13)]   # 0.3333 oct steps
NF = len(FREQS)
FINE = [round(f, 4) for f in np.geomspace(500.0, 8000.0, 49)]    # 1/12 oct steps
PART_FINE = [f for f in FREQS if f < 4000.0] + FINE[36:]         # 1/3 oct below 4 kHz, 1/12 oct above
CONV = {"distance_m": 10.0, "source_motion": "normal",
        "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c)",
        "spl_reference": "axis_at_unit_velocity", "angle_convention": "polar_cw_from_axis",
        "balloon_layout": "theta-major; theta 0..180; phi 0..360; weight sin(theta)"}
BALLOON_GRID = [7, 8]
_THETA = np.linspace(0.0, 180.0, BALLOON_GRID[0])
_PHI = np.linspace(0.0, 360.0, BALLOON_GRID[1], endpoint=False)
_BALLOON_DIRS = np.array([[math.sin(math.radians(t)) * math.cos(math.radians(p)),
                           math.sin(math.radians(t)) * math.sin(math.radians(p)),
                           math.cos(math.radians(t))]
                          for t in _THETA for p in _PHI])
_NP = BALLOON_GRID[1]


# --------------------------------------------------------------------------- response shapes

def _cut_row(axis: float, left_deg: float | None, right_deg: float | None, *,
             tail: str = "drop", bump_db: float | None = None) -> np.ndarray:
    """One polar cut: main-lobe crossings at +-left_deg/+-right_deg (None side = censored).

    ``tail``: "drop" keeps falling past the crossing (no detached lobe); "flat" holds exactly
    -6.0 dB (the declared tie, ADR 11.1.5); a ``bump_db`` raises one angle past the left crossing
    to that level (a detached lobe above the clip).
    """
    row = np.empty(ANG.size, dtype=float)
    step = float(ANG[1] - ANG[0])
    for k, a in enumerate(ANG):
        side = left_deg if a < 0 else right_deg
        if side is None:
            # never crosses -6 dB inside the sampled range: gentle quadratic, -3 dB at the edge
            row[k] = axis - 3.0 * (abs(a) / 90.0) ** 2
            continue
        x = abs(a) / side
        row[k] = axis - 6.0 * x * x
        if abs(a) > side:
            if tail == "flat":
                # dip just below the half-power threshold at the first sample past the crossing
                # (so the lobe closes), then hold exactly -6.0 dB: the declared tie (ADR 11.1.5)
                row[k] = axis - (6.1 if abs(a) <= side + step + 1e-9 else 6.0)
            elif bump_db is not None and abs(a) >= 60.0:
                row[k] = axis + bump_db
    row[ANG == 0.0] = axis
    return row


def _balloon_rows(di_targets) -> np.ndarray:
    """Balloon whose stored DI is exactly ``di_targets`` per frequency (pole row carries the axis)."""
    out = np.empty((len(di_targets), BALLOON_GRID[0] * BALLOON_GRID[1]), dtype=float)
    for i, di in enumerate(di_targets):
        out[i, :] = 100.0 - (di if di is not None else 0.0)
        out[i, :_NP] = 100.0                       # theta = 0 pole row = on axis
    return out


def _write_design(root: Path, run: str, h: str, *, freqs, v_specs, h_cross=40.0, h_tail="drop",
                  di_targets=None, re_z=None, fam="FREEFORM", j=1.0, dims=(400.0, 300.0, 250.0),
                  tier="screen", multilobe=(0, 0), mesh_hash="m0", solve_hash="s0",
                  conv=None, fdi_ok=True, v_axis=90.0, h_axis=90.0, di_db_archived=None):
    """One design directory with a real synthetic ``response.npz`` + metrics.json + ndjson row.

    ``v_specs``: per frequency ``(left_deg, right_deg, tail, bump_db)`` or ``None`` (no V cut).
    ``re_z``: per-frequency Re(z) or None (no impedance). ``di_targets``: per-frequency DI or
    None (no balloon).
    """
    d = root / run / ("" if tier == "screen" else "verify") / "designs" / h
    d.mkdir(parents=True, exist_ok=True)
    v_specs = list(v_specs) + [None] * (len(freqs) - len(v_specs))
    spl_v = np.stack([_cut_row(v_axis, *s[:2], tail=s[2], bump_db=s[3]) if s is not None
                      else np.full(ANG.size, v_axis - 40.0) for s in v_specs])
    spl_h = np.stack([_cut_row(h_axis, h_cross, h_cross, tail=h_tail)] * len(freqs))
    di = di_targets if di_targets is not None else [None] * len(freqs)
    zt = None if re_z is None else np.array([complex(v if v is not None else math.nan, 0.05)
                                             for v in re_z], dtype=complex)
    resp = Response(freqs_hz=np.array(freqs, float), h_angles_deg=ANG.copy(), v_angles_deg=ANG.copy(),
                    spl_h_db=spl_h, spl_v_db=spl_v,
                    balloon_dirs=_BALLOON_DIRS.copy() if fdi_ok else None,
                    spl_balloon_db=_balloon_rows(di) if fdi_ok else None,
                    z_throat=zt, backend="synthetic", n_dof=123,
                    meta={**CONV, **(conv or {}), "balloon_grid": list(BALLOON_GRID)})
    save_response(d / "response.npz", resp)
    (d / "metrics.json").write_text(json.dumps({
        "freqs_hz": freqs, "bw_h_deg": [80.0] * len(freqs), "bw_v_deg": [60.0] * len(freqs),
        "di_db": (di_db_archived if di_db_archived is not None else [6.0] * len(freqs)),
        "scalars": {"n_multilobe_h": multilobe[0], "n_multilobe_v": multilobe[1],
                    "f_load_hz": 600.0, "di_slope_db_per_dec": 1.0, "di_mean_db": 6.0}}))
    if dims:
        row = {"design_hash": h, "mesh_hash": mesh_hash, "solve_hash": solve_hash, "ok": True,
               "objective": j, "family": fam, "quadrants": "1234",
               "bbox_m": [-dims[0] / 2000, -dims[1] / 2000, 0.0,
                          dims[0] / 2000, dims[1] / 2000, dims[2] / 1000]}
    else:
        row = {"design_hash": h, "mesh_hash": mesh_hash, "solve_hash": solve_hash, "ok": True,
               "objective": j, "family": fam, "quadrants": "1234"}
    nd = root / run / "search.ndjson"
    with open(nd, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    return d


def _run(root: Path, rel: str, **rj):
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps({"mode": "screen", "cma_seed": 1, "family": "OSSE", **rj}))
    (d / "designs").mkdir(exist_ok=True)
    return d


# --------------------------------------------------------------------------- the fixture repo

_W = (25.0, 25.0, "drop", None)          # V width 50 -> pass
_N1 = (17.5, 17.5, "drop", None)         # V width 35 -> narrow
_N2 = (15.0, 15.0, "drop", None)         # V width 30 -> narrow
_CENS = (25.0, None, "drop", None)       # left valid at 25, right censored -> width 115 bound


def _v_all(spec):
    return [spec] * NF


@pytest.fixture(scope="module")
def di_repo(tmp_path_factory):
    """One archive covering the gold fixtures (02 section 8) and the equality checks."""
    root = tmp_path_factory.mktemp("di_repo")
    _run(root, "runs/da")
    # a1: two adjacent narrow V bins at the band top (6.3-8 kHz); no impedance (R-LOAD skipped)
    _write_design(root, "runs/da", "a1aaaaaaaaaa", freqs=FREQS,
                  v_specs=_v_all(_W)[:-2] + [_N1, _N2], re_z=None)
    # a2: a single isolated narrow V bin at the top
    _write_design(root, "runs/da", "a2aaaaaaaaaa", freqs=FREQS,
                  v_specs=_v_all(_W)[:-1] + [_N2], re_z=[0.8] * NF)
    # a3: every V bin censored, lower bound 115 inside corridor [40, 120] -> indeterminate
    _write_design(root, "runs/da", "a3aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_CENS),
                  re_z=[0.8] * NF)
    # a4: same shapes, corridor [40, 100]: lower bound 115 above max -> fail_wide (censored)
    _write_design(root, "runs/da", "a4aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_CENS),
                  re_z=[0.8] * NF)
    # a5: episode with one indeterminate inside (fail, indeterminate, fail)
    v5 = [_W, _W, _N1, _CENS, _N1] + [_W] * (NF - 5)
    _write_design(root, "runs/da", "a5aaaaaaaaaa", freqs=FREQS, v_specs=v5, re_z=[0.8] * NF)
    # a6: two consecutive indeterminates break the episode -> two isolated fails + lone indets
    v6 = [_N1, _CENS, _CENS, _N1] + [_W] * (NF - 4)
    _write_design(root, "runs/da", "a6aaaaaaaaaa", freqs=FREQS, v_specs=v6, re_z=[0.8] * NF)
    # a7: outside_peak exactly -6.0 on H (flat tails) -> declared tie, no lobe finding
    _write_design(root, "runs/da", "a7aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_W),
                  h_cross=40.0, h_tail="flat", re_z=[0.8] * NF)
    # a8: a detached V lobe at -4.0 dB in band
    _write_design(root, "runs/da", "a8aaaaaaaaaa", freqs=FREQS,
                  v_specs=_v_all((_W[0], _W[1], "drop", None))[:-1]
                  + [(25.0, 25.0, "drop", -4.0)], re_z=[0.8] * NF)
    # a9: legacy-only row (unreadable response -> features not ok) -> legacy basis + caveat
    d9 = _write_design(root, "runs/da", "a9aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_W),
                       re_z=[0.8] * NF)
    (d9 / "response.npz").write_bytes(b"not-a-real-npz")
    # a10: no response at all -> NO_RESPONSE caveat, legacy basis
    d10 = _write_design(root, "runs/da", "a10aaaaaaaaa", freqs=FREQS, v_specs=_v_all(_W),
                        re_z=None)
    (d10 / "response.npz").unlink()
    # a11: sparse grid with a 0.6-octave internal gap, policy 0.5 -> coverage unsupported
    # (the grid must still SPAN the band for band_support to report the gap numbers)
    sparse = [1000.0, 1515.7166, 2138.7, 3024.4, 4276.2, 6048.5, 8551.0]
    _write_design(root, "runs/da", "a11aaaaaaaaa", freqs=sparse,
                  v_specs=[_W] * len(sparse), re_z=[0.8] * len(sparse))    # a12: archived DI linear in log10(f) (roughness 0) and a jagged variant; balloon-backed
    _run(root, "runs/db")
    lin = [5.0 + 2.0 * math.log10(f / 1000.0) for f in FREQS]
    _write_design(root, "runs/db", "b1aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_W),
                  di_targets=lin, re_z=[0.8] * NF, di_db_archived=lin)
    zig = [0.0, 0.8, -0.7, 0.6, -0.5, 0.4, -0.3, 0.2, 0.0, 0.1, -0.2, 0.3, -0.1]
    jag = [lin[i] + zig[i] for i in range(NF)]
    _write_design(root, "runs/db", "b2aaaaaaaaaa", freqs=FREQS, v_specs=_v_all(_W),
                  di_targets=jag, re_z=[0.8] * NF, di_db_archived=jag)
    # b3: loading analytic fixture (integrated_deficit): const 0.2 vs r_min 0.5 over [100, 800]
    _write_design(root, "runs/db", "b3aaaaaaaaaa", freqs=[100.0, 200.0, 400.0, 800.0],
                  v_specs=[_W] * 4, re_z=[0.2] * 4)
    # b4: gapped impedance -> NaN never bridged: deficit 0.3*ln(2), coverage 1/3
    _write_design(root, "runs/db", "b4aaaaaaaaaa", freqs=[100.0, 200.0, 400.0, 800.0],
                  v_specs=[_W] * 4, re_z=[0.2, 0.2, None, 0.2])
    # b5: onset [F,F,F,T] -> sustained onset not_reached (adjudication onset fixture)
    _write_design(root, "runs/db", "b5aaaaaaaaaa", freqs=[100.0, 200.0, 400.0, 800.0],
                  v_specs=[_W] * 4, re_z=[0.2, 0.2, 0.2, 1.0])
    # c1: recorded source cap radius 18 mm via mesh_meta.json; band reaches 12 kHz
    _run(root, "runs/dc")
    wide = [round(f, 4) for f in np.geomspace(500.0, 12000.0, 15)]
    c1 = _write_design(root, "runs/dc", "c1aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                       re_z=[0.8] * len(wide))
    (c1 / "mesh_meta.json").write_text(json.dumps(
        {"result": {"bbox_m": [-0.2, -0.15, 0.0, 0.2, 0.15, 0.25]},
         "source_cap": {"cap": 18.0, "radius_mm": 18.0, "radius_source": "brief",
                        "auto_angle_deg": 2.0}}))
    # c2: no recorded radius anywhere -> SOURCE_RADIUS_UNKNOWN above 10 kHz
    _write_design(root, "runs/dc", "c2aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  re_z=[0.8] * len(wide))
    # c3: run config records driver.exit_radius_mm 25 (cap auto/0) -> radius 25 from the driver
    _run(root, "runs/dc3")
    (root / "runs/dc3/config.yaml").write_text("driver:\n  exit_radius_mm: 25.0\n"
                                               "  exit_angle_deg: 2.0\nsource:\n  cap: auto\n")
    _write_design(root, "runs/dc3", "c3aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  re_z=[0.8] * len(wide))
    # c4: config records an explicit source.cap 30 -> cap wins over the driver radius
    _run(root, "runs/dc4")
    (root / "runs/dc4/config.yaml").write_text("driver:\n  exit_radius_mm: 25.0\n"
                                               "  exit_angle_deg: 2.0\nsource:\n  cap: 30.0\n")
    _write_design(root, "runs/dc4", "c4aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  re_z=[0.8] * len(wide))
    # c5: mounted scope (status.json surface_scope) - mounting-context fixture
    _write_design(root, "runs/dc", "c5aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  re_z=[0.8] * len(wide))

    # c6/c7 (regression 2026-12-03, real HTTP 500): a JSON-shaped config.yaml stores ``source``
    # as a STRING path (ath_reference shape: mode reference, string source path). A non-dict
    # source/driver counts as ABSENT (D-08): fall back to the recorded driver.exit_radius_mm
    # when present, else SOURCE_RADIUS_UNKNOWN -- never AttributeError. c6: driver is a
    # mapping WITHOUT exit_radius_mm; c7: driver absent entirely.
    _run(root, "runs/dath", mode="reference", family="ath_reference")
    (root / "runs/dath/config.yaml").write_text(
        'mode: reference\nfamily: ath_reference\n'
        r'source: "reference\\ath_benchmark_2026-11\\D254_A01_488_shell"' + '\n'
        "driver:\n  exit_angle_deg: 2.0\n")
    _write_design(root, "runs/dath", "d1aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  fam="ath_reference", re_z=[0.8] * len(wide))
    _run(root, "runs/dath2", mode="reference", family="ath_reference")
    (root / "runs/dath2/config.yaml").write_text(
        'mode: reference\nfamily: ath_reference\n'
        r'source: "reference\\ath_benchmark_2026-11\\D254_A01_488_shell"' + '\n')
    _write_design(root, "runs/dath2", "d2aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  fam="ath_reference", re_z=[0.8] * len(wide))
    # c8: same string source PLUS a recorded driver.exit_radius_mm -> the driver fallback
    # must still win past the non-dict source (this path was unreachable before the fix).
    _run(root, "runs/dath3", mode="reference", family="ath_reference")
    (root / "runs/dath3/config.yaml").write_text(
        'mode: reference\nfamily: ath_reference\n'
        r'source: "reference\\ath_benchmark_2026-11\\D254_A01_488_shell"' + '\n'
        "driver:\n  exit_radius_mm: 25.0\n  exit_angle_deg: 2.0\n")
    _write_design(root, "runs/dath3", "d3aaaaaaaaaa", freqs=wide, v_specs=[_W] * len(wide),
                  fam="ath_reference", re_z=[0.8] * len(wide))

    # r1-r3: throat ripple on sweeps fine enough to show it (1/12 octave), r3 only from 4 kHz up
    _run(root, "runs/dr")
    for h, grid, z in (("r1aaaaaaaaaa", FINE, [0.8 - 0.3 * (k == 30) for k in range(len(FINE))]),
                       ("r2aaaaaaaaaa", FINE, [0.4 + 0.01 * k for k in range(len(FINE))]),
                       ("r3aaaaaaaaaa", PART_FINE, [0.4 + 0.01 * k for k in range(len(PART_FINE))])):
        _write_design(root, "runs/dr", h, freqs=grid, v_specs=[_W] * len(grid), re_z=z)

    # ledger: a9 carries di_source=cuts_estimate; c5 carries size utilisation 1.2
    led = root / "runs/ledgers/di"
    led.mkdir(parents=True)
    rows = [
        {"run": "runs/da", "design_hash": "a9aaaaaaaaaa", "artifact": "runs/da/designs/a9aaaaaaaaaa",
         "row_status": "replayed", "compat_status": "compatible", "grade": "E2",
         "physical_id": "p" + "a9" * 31,
         "fidelity": {"tier": "screen", "di_source": "cuts_estimate"},
         "native": {"brief": "b", "objective_version": 11}},
        {"run": "runs/dc", "design_hash": "c5aaaaaaaaaa", "artifact": "runs/dc/designs/c5aaaaaaaaaa",
         "row_status": "replayed", "compat_status": "compatible", "grade": "E2",
         "physical_id": "p" + "c5" * 31,
         "canonical": {"status": "exact_complete", "j_acoustic": 1.0, "size_utilization": 1.2,
                       "over_ceiling": True},
         "fidelity": {"tier": "screen", "di_source": "balloon"},
         "native": {"brief": "b", "objective_version": 11}},
    ]
    (led / "ledger.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (led / "meta.json").write_text(json.dumps({"generated": "di-test", "briefs": {}}))
    man = B.build(root, Path("runs/ledgers/di"), Path("runs/explorer"))
    snap = Q.Snapshot(Path(man["path"]))
    return root, snap


# --------------------------------------------------------------------------- refs and goals

def _obs_ref(snap, key, **over):
    o = snap.obs[snap.by_key[key]]
    feat = o.get("features") or {}
    payload = {
        "schema": C.SCHEMAS["observation_ref"],
        "generation": snap.generation,
        "snapshot_content_identity": snap.meta["content_identity"],
        "key": key, "run": o["run"], "tier": o["tier"], "family": o.get("family"),
        "method": o.get("method"), "design_hash": o["design_hash"],
        "physical_id": o.get("physical_id"), "metrics_sha256": o.get("metrics_sha256"),
        "response_sha256": None, "dup_of": o.get("dup_of"),
        "resolved_from": over.pop("resolved_from", None),
        "physical_id_conflict": bool(o.get("physical_id_conflict")),
        "conventions": {"conv_key": feat.get("conv_key"), "distance_m": feat.get("distance_m"),
                        "source_motion": feat.get("source_motion"),
                        "z_throat_convention": CONV["z_throat_convention"],
                        "balloon_layout": CONV["balloon_layout"]},
        "feature_status": feat.get("status") or "missing",
    }
    payload.update(over)
    return C.make_observation_ref(payload)


def _goal(band, h_corr=None, v_corr=None, *, onset=None, di=None, loading=None,
          distance=10.0, kind="explicit", mapping=None):
    # The frozen COVERAGE_DERIVATION vocabulary is profile_corridor | target_plus_tolerance |
    # unknown; a selection/explicit flat corridor is anchor-specified, so profile_corridor.
    coverage = {"derivation": "profile_corridor"}
    if onset:
        coverage["onset_hz"] = onset
    for plane, corr in (("h", h_corr), ("v", v_corr)):
        if corr is not None:
            lo, hi = corr
            coverage[f"plane_{plane}"] = {
                "mode": "corridor", "basis": "total_angle",
                "anchors": [[band[0], (lo + hi) / 2.0, lo, hi], [band[1], (lo + hi) / 2.0, lo, hi]]}
    payload = {"schema": C.SCHEMAS["goal_ref"], "kind": kind, "status": "resolved",
               "band_hz": list(band), "coverage": coverage,
               "di": di or {"slope_target_db_per_dec": None, "slope_tolerance": None,
                            "roughness_tolerance": None},
               "loading": loading or {}, "mapping": mapping or {"status": "historical_exact"},
               "observation": {"distance_m": distance, "width_basis_default": "main_lobe"},
               "notes": ["Coverage is TOTAL included angle (KH-011)."]}
    return C.make_goal_ref(payload)


CORR_H, CORR_V = (70.0, 90.0), (40.0, 60.0)
BAND = (500.0, 8000.0)


def _findings_by_code(report, code):
    return [f for f in report["findings"] if f["code"] == code]


def _one(report, code):
    hits = _findings_by_code(report, report and code)
    assert len(hits) == 1, f"expected one {code}, got {len(hits)}: {[f['code'] for f in report['findings']]}"
    return hits[0]


# --------------------------------------------------------------------------- gold fixtures

def test_gold_v_narrow_two_adjacent_bins(di_repo):
    root, snap = di_repo
    key = "runs/da/designs/a1aaaaaaaaaa"
    rep = diagnose(snap, root, _obs_ref(snap, key), _goal(BAND, CORR_H, CORR_V))
    f = _one(rep, "COV_V_NARROW")
    assert f["status"] == "observed" and f["position"] == "band_top"
    assert f["measure"]["n_bins"] == 2 and f["measure"]["n_indeterminate"] == 0
    assert [b["f_hz"] for b in f["bins"]] == [FREQS[-2], FREQS[-1]]
    assert f["method"]["width_basis"] == "main_lobe"
    assert rep["status"] == "findings_present"
    counted = [x for x in rep["findings"] if x["status"] == "observed"
               and x["code"] not in D._NOT_COUNTED_CODES]
    assert [x["code"] for x in counted] == ["COV_V_NARROW"]   # method notes never count


def test_gold_v_narrow_single_bin_isolated(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a2aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    f = _one(rep, "COV_V_NARROW")
    assert f["status"] == "incomplete" and f["missing"] == ["isolated_bins"]
    assert f["measure"]["n_bins"] == 1
    assert rep["status"] == "no_supported_findings"


def test_gold_censored_lower_bound_inside_corridor(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a3aaaaaaaaaa"),
                   _goal(BAND, CORR_H, (40.0, 120.0)))
    f = _one(rep, "COV_V_INDETERMINATE")
    assert f["status"] == "incomplete" and f["missing"] == ["censored_bins_indeterminate"]
    assert len(f["bins"]) == NF and all(b["state"] == "indeterminate" for b in f["bins"])
    assert all(b["censored"] for b in f["bins"])
    assert not [x for x in rep["findings"] if x["code"].startswith("COV_V")
                and x["status"] == "observed"]


def test_gold_censored_lower_bound_above_corridor_max(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a4aaaaaaaaaa"),
                   _goal(BAND, CORR_H, (40.0, 100.0)))
    f = _one(rep, "COV_V_WIDE")
    assert f["status"] == "observed" and f["measure"]["n_bins"] == NF
    assert all(b["censored"] and b["state"] == "fail_wide" for b in f["bins"])
    assert f["position"] == "whole_band"


def test_gold_non_cd_goal_v_not_applicable(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"),
                   _goal(BAND, CORR_H, None))
    f = _one(rep, "COV_V_NOT_APPLICABLE")
    assert f["status"] == "not_applicable"
    h = _one(rep, "COV_H_NO_VIOLATION")
    assert h["status"] == "not_observed"
    blob = json.dumps(rep).lower()
    assert "healthy" not in blob and "good" not in blob and "passes" not in blob
    assert rep["status"] == "no_supported_findings"


def test_gold_sparse_grid_internal_gap_unsupported(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a11aaaaaaaaa"),
                   _goal((1000.0, 8000.0), CORR_H, CORR_V))
    for plane in ("h", "v"):
        f = _one(rep, f"COV_{plane.upper()}_UNSUPPORTED")
        assert f["status"] == "unsupported" and f["missing"] == ["band_support_failed"]
        assert f["measure"]["max_internal_gap_oct"] == pytest.approx(0.6, abs=1e-3)
        assert f["support"]["supported"] is False
    assert rep["inputs"]["max_gap_policy_oct"] == 0.5


def test_gold_goal_2m_horn_10m_loading_refused_coverage_allowed(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a2aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V, distance=2.0,
                         loading={"z_min": 0.7, "band_hz": list(BAND)}))
    load = [c for c in rep["checks"] if c["rule"] == "R-LOAD"]
    assert load and load[-1]["status"] == "skipped" and load[-1]["reason"] == "conv_key_mismatch"
    rip = [c for c in rep["checks"] if c["rule"] == "R-RIPPLE"]
    assert rip and rip[-1]["reason"] == "conv_key_mismatch"
    cov = _one(rep, "COV_V_NARROW")            # coverage still evaluated
    assert cov["status"] == "incomplete"
    codes = {c["code"] for c in rep["caveats"]}
    assert "FINITE_RADIUS" in codes


def test_gold_legacy_only_row(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a9aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    assert rep["inputs"]["width_basis"] == "legacy"
    assert "features not ok" in rep["inputs"]["width_basis_reason"]
    assert {c["code"] for c in rep["caveats"]} >= {"LEGACY_WIDTH_ONLY"}
    f = _one(rep, "COV_V_NO_VIOLATION")
    assert f["method"]["width_basis"] == "legacy"


def test_gold_no_rez_r_load_skipped(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V, loading={"z_min": 0.7, "band_hz": list(BAND)}))
    entry = [c for c in rep["checks"] if c["rule"] == "R-LOAD"]
    assert entry and entry[-1]["status"] == "skipped" and entry[-1]["reason"] == "no_re_z"
    assert not [f for f in rep["findings"] if f["rule"] == "R-LOAD"]


def test_gold_outside_peak_minus6_is_a_tie(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a7aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    f = _one(rep, "LOBE_DETACHED_H")
    assert f["status"] == "not_observed" and f["measure"]["clip_db"] == -6.0


def test_gold_outside_peak_minus4_in_band(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a8aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    f = _one(rep, "LOBE_DETACHED_V")
    assert f["status"] == "observed"
    assert f["measure"]["worst_peak_db"] == pytest.approx(-4.0, abs=1e-9)
    assert f["measure"]["n_bins"] == 1


def test_gold_di_cuts_estimate(di_repo):
    root, snap = di_repo
    di = {"slope_target_db_per_dec": 2.0, "slope_tolerance": 0.5, "roughness_tolerance": 0.5}
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a9aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V, di=di))
    codes = {c["code"] for c in rep["caveats"]}
    assert "DI_CUTS_ESTIMATE" in codes
    di_f = [f for f in rep["findings"] if f["rule"] == "R-DI"]
    assert di_f and all(f["status"] == "incomplete" for f in di_f)
    assert all("di_cuts_estimate" in f["missing"] for f in di_f)


def test_gold_goal_unresolved(di_repo):
    root, snap = di_repo
    goal = _goal(BAND, CORR_H, CORR_V)
    goal = dict(goal)
    goal["status"] = "unresolved"
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"), goal)
    assert rep["status"] == "insufficient_evidence" and rep["findings"] == []


def test_refs_unresolved_goal_shape(di_repo):
    """The exact shape refs._unresolved emits: band [None, None], mode 'none' planes."""
    root, snap = di_repo
    goal = C.make_goal_ref({
        "schema": C.SCHEMAS["goal_ref"], "kind": "historical_brief", "status": "unresolved",
        "source": None, "band_hz": [None, None],
        "coverage": {"plane_h": {"mode": "none", "anchors": [], "basis": "total_angle"},
                     "plane_v": {"mode": "none", "anchors": [], "basis": "total_angle"},
                     "onset_hz": {"h": None, "v": None}, "derivation": "unknown"},
        "di": {"slope_target_db_per_dec": None, "slope_tolerance": None,
               "roughness_tolerance": None},
        "observation": {"distance_m": None, "width_basis_default": "legacy"},
        "mapping": {"status": "unsupported",
                    "note": "goal could not be resolved from stored data"},
        "notes": []})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"), goal)
    assert rep["status"] == "insufficient_evidence" and rep["findings"] == []
    assert all(c.get("reason") in ("no_band_in_goal",) or c["status"] == "skipped"
               for c in rep["checks"])


def test_refs_target_mode_plane_without_tolerance(di_repo):
    """The exact shape refs._historical emits for v1-v8 target-mode coverage: anchors carry
    min/max = None and derivation is 'unknown' -> incomplete, never a violation."""
    root, snap = di_repo
    goal = C.make_goal_ref({
        "schema": C.SCHEMAS["goal_ref"], "kind": "historical_brief", "status": "resolved",
        "source": {"run_config": "runs/x/config.yaml", "objective_version": 7},
        "band_hz": [500.0, 8000.0],
        "coverage": {
            "plane_h": {"mode": "target", "target_deg": 80.0,
                        "anchors": [[500.0, 80.0, None, None], [8000.0, 80.0, None, None]],
                        "basis": "total_angle"},
            "plane_v": {"mode": "target", "target_deg": 50.0,
                        "anchors": [[500.0, 50.0, None, None], [8000.0, 50.0, None, None]],
                        "basis": "total_angle"},
            "onset_hz": {"h": 500.0, "v": 500.0}, "derivation": "unknown"},
        "di": {"slope_target_db_per_dec": None, "slope_tolerance": None,
               "roughness_tolerance": None},
        "loading": {}, "mapping": {"status": "historical_exact"},
        "observation": {"distance_m": 10.0, "width_basis_default": "main_lobe"},
        "notes": []})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"), goal)
    for plane in ("h", "v"):
        f = _one(rep, f"COV_{plane.upper()}_NO_TOLERANCE")
        assert f["status"] == "incomplete"
        assert f["missing"] == ["no_coverage_tolerance_in_goal"]
    assert rep["status"] == "no_supported_findings"


def test_gold_folded_mirror_caveat(di_repo):
    root, snap = di_repo
    ref = _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa",
                   resolved_from="runs/da/designs/zzzz folded")
    rep = diagnose(snap, root, ref, _goal(BAND, CORR_H, CORR_V))
    codes = {c["code"] for c in rep["caveats"]}
    assert "FOLDED_MIRROR" in codes


# --------------------------------------------------------------------------- corridor equality

def _arr_or_none(seq):
    if seq is None:
        return None
    return np.array([np.nan if x is None else float(x) for x in seq], float)


def _agg_from_bins(bins, sup):
    """Reconstruct the corridor-v2 aggregates from typed bins (in-band, no missing values)."""
    e, det, indet = [], [], []
    for b in bins:
        if b["state"] == "indeterminate":
            e.append(0.0)
            det.append(False)
            indet.append(True)
            continue
        if b["state"] == "fail_narrow":
            e.append(b["lo"] - b["value"])
        elif b["state"] == "fail_wide":
            e.append(b["value"] - b["hi"])
        else:
            e.append(0.0)
        det.append(True)
        indet.append(False)
    e, det, indet = np.array(e), np.array(det), np.array(indet)
    w = sup["w"]
    wd = det.astype(float) * w
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = float((e * det).dot(w) / wd.sum()) if wd.sum() > 0 else float("nan")
    worst = float(e[det].max()) if det.any() else float("nan")
    return {"frac": float((det & (e == 0.0)).mean()),
            "mean_dev": mean, "worst_dev": worst, "n_indeterminate": int(indet.sum())}


def _plane_bins(rep, code_prefix):
    hits = [f for f in rep["findings"] if f["code"].startswith(code_prefix)]
    return sorted([b for f in hits for b in f["bins"]], key=lambda b: b["f_hz"])


@pytest.mark.parametrize("key,h_corr,v_corr,basis", [
    # planes whose findings carry every in-band bin (all-pass / all-indeterminate / all-censored)
    ("runs/da/designs/a3aaaaaaaaaa", CORR_H, (40.0, 120.0), "main_lobe"),
    ("runs/da/designs/a4aaaaaaaaaa", CORR_H, (40.0, 100.0), "main_lobe"),
    ("runs/da/designs/a7aaaaaaaaaa", CORR_H, CORR_V, "main_lobe"),
    ("runs/da/designs/a9aaaaaaaaaa", CORR_H, CORR_V, "legacy"),
])
def test_per_bin_states_reproduce_corridor_eval(di_repo, key, h_corr, v_corr, basis):
    """The typed per-bin states reproduce the corridor-v2 aggregates (the private signature has
    no per-bin output; the equality test is the standing cross-check until the parent adds the
    public wrapper - see the Agent A report)."""
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, key), _goal(BAND, h_corr, v_corr))
    freqs = snap.curve(snap.by_key[key])["freqs_hz"]
    curve = snap.curve(snap.by_key[key])
    widths = {"h": curve["main_lobe_h_deg"] if basis == "main_lobe" else curve["bw_h_deg"],
              "v": curve["main_lobe_v_deg"] if basis == "main_lobe" else curve["bw_v_deg"]}
    cens = {"h": curve.get("main_lobe_h_censored") if basis == "main_lobe" else None,
            "v": curve.get("main_lobe_v_censored") if basis == "main_lobe" else None}
    for plane, corr in (("h", h_corr), ("v", v_corr)):
        q = {"band_lo": BAND[0], "band_hi": BAND[1], "h_lo": corr[0] if plane == "h" else None,
             "h_hi": corr[1] if plane == "h" else None,
             "v_lo": corr[0] if plane == "v" else None,
             "v_hi": corr[1] if plane == "v" else None,
             "max_gap_oct": 0.5, "require_endpoints": False, "width_basis": basis}
        sup = Q.band_support(freqs, q)
        assert sup["status"] == "ok"
        # The oracle is the vectorised rows function (the exact path the query uses; the
        # corridor_eval wrapper cannot carry censor flags). One-plane call per plane.
        w = _arr_or_none(widths["h"] if plane == "h" else widths["v"])
        c = _arr_or_none(cens["h"] if plane == "h" else cens["v"])
        rows = Q._corridor_rows(sup, w[None, :] if plane == "h" else None,
                                w[None, :] if plane == "v" else None, q,
                                c[None, :] if (plane == "h" and c is not None) else None,
                                c[None, :] if (plane == "v" and c is not None) else None)
        bins = _plane_bins(rep, f"COV_{plane.upper()}_")
        assert len(bins) == int(sup["mask"].sum())
        agg = _agg_from_bins(bins, sup)
        assert agg["frac"] == pytest.approx(float(rows["frac"][0]), abs=1e-12)
        assert agg["worst_dev"] == pytest.approx(float(rows["worst_dev"][0]), abs=1e-9,
                                                 nan_ok=True)
        assert agg["mean_dev"] == pytest.approx(float(rows["mean_dev"][0]), abs=1e-9,
                                                nan_ok=True)
        assert agg["n_indeterminate"] == float(rows["n_indeterminate"][0])
        # corridor_eval agrees wherever censoring is not involved (legacy basis)
        if basis == "legacy":
            ref = Q.corridor_eval(freqs, widths["h"], widths["v"], q)
            assert ref["frac"] == pytest.approx(float(rows["frac"][0]), abs=1e-12)


# --------------------------------------------------------------------------- DI roughness (D-03)

def test_di_roughness_linear_is_zero_and_jagged_matches_hand_computation(di_repo):
    root, snap = di_repo
    di = {"slope_target_db_per_dec": 2.0, "slope_tolerance": 0.5, "roughness_tolerance": 0.1}
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b1aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V, di=di))
    f = _one(rep, "DI_ROUGHNESS_OVER_TOL")
    assert f["status"] == "not_observed"
    assert f["measure"]["roughness_db"] == pytest.approx(0.0, abs=1e-9)
    slope = _one(rep, "DI_SLOPE_OFF_TARGET")
    assert slope["status"] == "not_observed"
    assert slope["measure"]["slope_db_per_dec"] == pytest.approx(2.0, abs=1e-9)

    zig = np.array([0.0, 0.8, -0.7, 0.6, -0.5, 0.4, -0.3, 0.2, 0.0, 0.1, -0.2, 0.3, -0.1])
    lin = np.array([5.0 + 2.0 * math.log10(f / 1000.0) for f in FREQS])
    expected = float(np.std((lin + zig) - np.polyval(np.polyfit(np.log10(np.array(FREQS)),
                                                                lin + zig, 1),
                                                     np.log10(np.array(FREQS)))))
    rep2 = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b2aaaaaaaaaa"),
                    _goal(BAND, CORR_H, CORR_V, di=di))
    f2 = _one(rep2, "DI_ROUGHNESS_OVER_TOL")
    assert f2["status"] == "observed"
    assert f2["measure"]["roughness_db"] == pytest.approx(expected, rel=1e-9, abs=1e-12)
    # D-03: the value equals a direct call of the v9 helper on the same stored array
    curve = snap.curve(snap.by_key["runs/db/designs/b2aaaaaaaaaa"])
    arr = np.array([np.nan if v is None else v for v in curve["di_db"]], float)
    mask = np.array([BAND[0] <= f <= BAND[1] for f in curve["freqs_hz"]], bool)
    direct = _di_roughness(SimpleNamespace(di_db=arr), np.array(curve["freqs_hz"], float), mask)
    assert f2["measure"]["roughness_db"] == pytest.approx(float(direct), rel=1e-12, abs=1e-12)


def test_di_roughness_fewer_than_3_bins_is_never_measured(di_repo):
    root, snap = di_repo
    di = {"slope_target_db_per_dec": 2.0, "slope_tolerance": 0.5, "roughness_tolerance": 0.1}
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b3aaaaaaaaaa"),
                   _goal((100.0, 800.0), (70.0, 90.0), (40.0, 60.0), di=di))
    f = _one(rep, "DI_ROUGHNESS_OVER_TOL")
    assert f["status"] == "incomplete" and f["missing"] == ["fewer_than_3_stored_di_bins"]
    assert "roughness_db" not in f["measure"]


def test_di_fullsphere_reported_separately(di_repo):
    root, snap = di_repo
    di = {"slope_target_db_per_dec": 2.0, "slope_tolerance": 0.5}
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b1aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V, di=di))
    slope = _one(rep, "DI_SLOPE_OFF_TARGET")
    fs = slope["measure"]["di_fullsphere"]
    assert fs is not None and fs["label"] == "Explorer DI (area-weighted)"
    assert slope["measure"]["label"] == "archived DI, equal-weight"
    assert fs["slope_db_per_dec"] == pytest.approx(2.0, abs=1e-9)


# --------------------------------------------------------------------------- loading (D-03)

def test_loading_deficit_matches_integrated_deficit_analytic(di_repo):
    root, snap = di_repo
    goal = _goal((100.0, 800.0), (70.0, 90.0), (40.0, 60.0),
                 loading={"z_min": 0.5, "band_hz": [100.0, 800.0]})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b3aaaaaaaaaa"), goal)
    f = _one(rep, "LOAD_DEFICIT")
    assert f["status"] == "observed"
    curve = snap.curve(snap.by_key["runs/db/designs/b3aaaaaaaaaa"])
    freqs = np.array(curve["freqs_hz"], float)
    r = np.array([np.nan if v is None else v for v in curve["re_z_throat"]], float)
    direct = integrated_deficit(freqs, r, 100.0, 800.0, 0.5)
    assert f["measure"]["integrated_deficit"] == pytest.approx(direct["integrated_deficit"])
    # analytic: trapezoid of constant deficit 0.3 over ln(8) -> 0.3*ln(8) = 0.6238324625...
    # (measured value 0.6238324625, coverage 1.0; the plan text's "0.6236" is a transposition)
    assert f["measure"]["integrated_deficit"] == pytest.approx(0.3 * math.log(8.0))
    assert f["measure"]["coverage_fraction"] == pytest.approx(1.0)
    # measured decimals for the report: the adjudication quotes 0.6236 / 1.0
    print(f"\n[measured] deficit={f['measure']['integrated_deficit']:.10f} "
          f"coverage={f['measure']['coverage_fraction']:.6f}")


def test_loading_deficit_gapped_nan_never_bridged(di_repo):
    root, snap = di_repo
    goal = _goal((100.0, 800.0), (70.0, 90.0), (40.0, 60.0),
                 loading={"z_min": 0.5, "band_hz": [100.0, 800.0]})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b4aaaaaaaaaa"), goal)
    f = _one(rep, "LOAD_DEFICIT")
    assert f["measure"]["integrated_deficit"] == pytest.approx(0.3 * math.log(2.0))
    assert f["measure"]["coverage_fraction"] == pytest.approx(math.log(2.0) / math.log(8.0))
    print(f"\n[measured] gapped deficit={f['measure']['integrated_deficit']:.10f} "
          f"coverage={f['measure']['coverage_fraction']:.6f}")


def test_loading_onset_not_reached_and_late_only_for_explicit_goal(di_repo):
    root, snap = di_repo
    goal_h = _goal((100.0, 800.0), (70.0, 90.0), (40.0, 60.0),
                   kind="historical_brief",
                   loading={"z_min": 0.5, "band_hz": [100.0, 800.0]})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b5aaaaaaaaaa"), goal_h)
    f = _one(rep, "LOAD_DEFICIT")
    assert f["measure"]["onset"]["status"] == "not_reached"
    assert not [x for x in rep["findings"] if x["code"] == "LOAD_ONSET_LATE"]  # historical: never
    goal_e = _goal((100.0, 800.0), (70.0, 90.0), (40.0, 60.0), kind="explicit",
                   mapping={"status": "pending_universal_scoring_R4"},
                   loading={"z_min": 0.5, "band_hz": [100.0, 800.0], "load_onset_max": 100.0})
    rep2 = diagnose(snap, root, _obs_ref(snap, "runs/db/designs/b5aaaaaaaaaa"), goal_e)
    late = _one(rep2, "LOAD_ONSET_LATE")
    assert late["status"] == "observed"
    assert late["measure"]["onset_status"] == "not_reached"
    # the direct helper agrees: mask [F, F, F, T] cannot qualify
    curve = snap.curve(snap.by_key["runs/db/designs/b5aaaaaaaaaa"])
    r = np.array(curve["re_z_throat"], float)
    res = sustained_onset_bounded(np.array(curve["freqs_hz"], float), r >= 0.5, 800.0, 0.0, 0.75)
    assert res.status == "not_reached"


def test_loading_onset_max_gap_is_grid_derived_and_recorded(di_repo):
    root, snap = di_repo
    goal = _goal(BAND, CORR_H, CORR_V, loading={"z_min": 0.7, "band_hz": list(BAND)})
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a2aaaaaaaaaa"), goal)
    f = _one(rep, "LOAD_DEFICIT")
    gaps = np.diff(np.log2(np.array(FREQS)))
    assert f["measure"]["onset"]["max_gap_oct"] == pytest.approx(1.5 * float(np.median(gaps)))
    assert f["measure"]["onset"]["status"] == "censored_low"


# --------------------------------------------------------------------------- episodes

def test_one_indeterminate_may_sit_inside_an_episode(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a5aaaaaaaaaa"),
                   _goal(BAND, CORR_H, (40.0, 120.0)))
    f = _one(rep, "COV_V_NARROW")
    assert f["status"] == "observed"
    assert f["measure"]["n_bins"] == 2 and f["measure"]["n_indeterminate"] == 1
    states = [b["state"] for b in sorted(f["bins"], key=lambda b: b["f_hz"])]
    assert states == ["fail_narrow", "indeterminate", "fail_narrow"]


def test_two_consecutive_indeterminates_break_the_episode(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a6aaaaaaaaaa"),
                   _goal(BAND, CORR_H, (40.0, 120.0)))
    narrows = _findings_by_code(rep, "COV_V_NARROW")
    assert len(narrows) == 2
    assert all(f["status"] == "incomplete" and f["missing"] == ["isolated_bins"]
               for f in narrows)
    indet = _one(rep, "COV_V_INDETERMINATE")
    assert len(indet["bins"]) == 2     # the two consecutive censored bins stayed out of episodes


# --------------------------------------------------------------------------- size (R-SIZE)

def test_size_over_envelope_is_a_tradeoff_never_findings_present(di_repo):
    root, snap = di_repo
    goal = _goal(BAND, CORR_H, CORR_V, kind="historical_brief")
    rep = diagnose(snap, root, _obs_ref(snap, "runs/dc/designs/c5aaaaaaaaaa"), goal)
    f = _one(rep, "SIZE_OVER_ENVELOPE")
    assert f["status"] == "observed"
    assert f["measure"]["size_utilization"] == pytest.approx(1.2)
    assert f["measure"]["over_ceiling"] is True
    assert "mirrored solve-domain" in f["measure"]["size_basis"]
    assert rep["status"] == "no_supported_findings"      # trade-offs never count
    entry = [c for c in rep["checks"] if c["rule"] == "R-SIZE"]
    assert entry and entry[-1]["status"] == "ran"
    # selection goals have no envelope: the rule is skipped
    rep2 = diagnose(snap, root, _obs_ref(snap, "runs/dc/designs/c5aaaaaaaaaa"),
                    _goal(BAND, CORR_H, CORR_V, kind="explicit",
                          mapping={"status": "selection_only_not_an_objective"}))
    e2 = [c for c in rep2["checks"] if c["rule"] == "R-SIZE"]
    assert e2 and e2[-1]["status"] == "skipped" and e2[-1]["reason"] == "no_size_envelope_in_goal"


# --------------------------------------------------------------------------- source radius (D-08)

def test_source_radius_recorded_sources_and_precedence(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/dc/designs/c1aaaaaaaaaa"),
                   _goal((500.0, 12000.0), CORR_H, CORR_V))
    sr = rep["inputs"]["source_radius"]
    assert sr["mm"] == pytest.approx(18.0) and sr["provenance"] == "mesh_meta.source_cap.radius_mm"
    codes = {c["code"] for c in rep["caveats"]}
    assert "SOURCE_MODE_LIMIT" in codes and "SOURCE_RADIUS_UNKNOWN" not in codes

    rep2 = diagnose(snap, root, _obs_ref(snap, "runs/dc/designs/c2aaaaaaaaaa"),
                    _goal((500.0, 12000.0), CORR_H, CORR_V))
    assert rep2["inputs"]["source_radius"]["mm"] is None
    assert "SOURCE_RADIUS_UNKNOWN" in {c["code"] for c in rep2["caveats"]}

    rep3 = diagnose(snap, root, _obs_ref(snap, "runs/dc3/designs/c3aaaaaaaaaa"),
                    _goal((500.0, 12000.0), CORR_H, CORR_V))
    sr3 = rep3["inputs"]["source_radius"]
    assert sr3["mm"] == pytest.approx(25.0) and sr3["provenance"] == "run_config.driver.exit_radius_mm"

    rep4 = diagnose(snap, root, _obs_ref(snap, "runs/dc4/designs/c4aaaaaaaaaa"),
                    _goal((500.0, 12000.0), CORR_H, CORR_V))
    sr4 = rep4["inputs"]["source_radius"]
    assert sr4["mm"] == pytest.approx(30.0) and sr4["provenance"] == "run_config.source.cap"


def test_regression_json_shaped_config_string_source(di_repo):
    """Regression for the real HTTP 500 (2026-12-03, gen 20261202T041828Z-9eea76d0b9): a
    JSON-shaped run config.yaml stores ``source`` as a STRING path and ``_source_radius_mm``
    raised AttributeError('str' object has no attribute 'get'). A non-dict ``source`` /
    ``driver`` / ``brief`` counts as ABSENT (D-08: recorded fields only), the recorded
    ``driver.exit_radius_mm`` is still honoured, and with nothing recorded the report carries
    SOURCE_RADIUS_UNKNOWN when the band reaches > 10 kHz -- diagnose never raises."""
    root, snap = di_repo
    for key in ("runs/dath/designs/d1aaaaaaaaaa",     # driver: mapping WITHOUT exit_radius_mm
                "runs/dath2/designs/d2aaaaaaaaaa"):   # driver: absent entirely
        rep = diagnose(snap, root, _obs_ref(snap, key), _goal((500.0, 12000.0), CORR_H, CORR_V))
        sr = rep["inputs"]["source_radius"]
        assert sr["mm"] is None and sr["provenance"] is None
        assert "SOURCE_RADIUS_UNKNOWN" in {c["code"] for c in rep["caveats"]}
        assert rep["status"] in ("insufficient_evidence", "no_supported_findings",
                                 "findings_present")
    rep3 = diagnose(snap, root, _obs_ref(snap, "runs/dath3/designs/d3aaaaaaaaaa"),
                    _goal((500.0, 12000.0), CORR_H, CORR_V))
    sr3 = rep3["inputs"]["source_radius"]
    assert sr3["mm"] == pytest.approx(25.0)
    assert sr3["provenance"] == "run_config.driver.exit_radius_mm"
    assert "SOURCE_RADIUS_UNKNOWN" not in {c["code"] for c in rep3["caveats"]}


# --------------------------------------------------------------------------- NO_RESPONSE, RIPPLE

def test_no_response_caveat_and_legacy(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a10aaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    codes = {c["code"] for c in rep["caveats"]}
    assert "NO_RESPONSE" in codes and "LEGACY_WIDTH_ONLY" in codes


def _ripple(di_repo, key):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, key), _goal(BAND, CORR_H, CORR_V))
    return rep, _one(rep, "REZ_RIPPLE")


def test_a_ripple_is_reported_where_the_sweep_can_show_it(di_repo):
    _, f = _ripple(di_repo, "runs/dr/designs/r1aaaaaaaaaa")
    assert f["status"] == "observed" and f["measure"]["n_flags"] >= 1
    dip = min(f["measure"]["flags"], key=lambda x: x["residual_db"])
    assert dip["kind"] == "dip" and dip["f_hz"] == pytest.approx(FINE[30])


def test_no_ripple_is_claimed_only_for_the_points_that_could_show_one(di_repo):
    _, f = _ripple(di_repo, "runs/dr/designs/r2aaaaaaaaaa")
    inside = [x for x in FINE[1:-1] if BAND[0] <= x <= BAND[1]]
    assert f["status"] == "not_observed" and f["measure"]["n_checked"] == len(inside)
    assert f["band_hz"] == [pytest.approx(inside[0]), pytest.approx(inside[-1])]
    _, f = _ripple(di_repo, "runs/dr/designs/r3aaaaaaaaaa")
    assert f["status"] == "not_observed" and f["band_hz"][0] == pytest.approx(4000.0, rel=0.01)   # not the whole goal band


def test_a_search_grid_cannot_say_there_is_no_ripple(di_repo):
    """Until 2026-12-24 this grid reported "not observed": 1/3-octave points were never close enough to flag anything."""
    rep, f = _ripple(di_repo, "runs/da/designs/a2aaaaaaaaaa")
    assert f["status"] == "unsupported" and f["missing"] == ["grid_too_coarse_for_ripple"]
    assert f["measure"]["point_gap_oct"] == pytest.approx(1 / 3, abs=1e-3) and "n_flags" not in f["measure"]
    assert rep["summary"]["unsupported"] >= 1


# --------------------------------------------------------------------------- hypotheses

def test_hypotheses_mech_unknown_always_and_screen_hf_numerical(di_repo):
    root, snap = di_repo
    rep = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"),
                   _goal(BAND, CORR_H, CORR_V))
    f = _one(rep, "COV_V_NARROW")
    ids = [h["mechanism_id"] for h in f["hypotheses"]]
    assert "MECH_UNKNOWN" in ids
    assert rep["observation"]["tier"] == "screen"
    assert "MECH_NUMERICAL_DISCRETIZATION" in ids        # HF finding on a screen-tier horn
    assert all(h["kind"] == "proposed_mechanism" for h in f["hypotheses"])
    assert all(h["applicability"] == "unknown" for h in f["hypotheses"])
    # The tmp fixture root has no claim files or cards, so geometry mechanisms without a
    # surviving evidence item are omitted (rulebook 02 section 2 abstain rule); the exact-id
    # attachment is covered in tests/test_di_evidence.py against the real repo.
    geometry = [i for i in ids if i not in ("MECH_UNKNOWN", "MECH_NUMERICAL_DISCRETIZATION")]
    assert geometry == []
    assert all(h["evidence"] == [] and h["contrary"] == [] for h in f["hypotheses"])
    ids_h = [h["mechanism_id"] for h in _one(rep, "COV_H_NO_VIOLATION")["hypotheses"]]
    assert "MECH_WAIST_POSITION" not in ids_h            # H pass bins produce no narrow symptom


def test_mechanism_matching_positions_and_bands():
    assert "MECH_WAIST_POSITION" in M.mechanisms_for(
        {"code": "COV_H_NARROW", "position": "band_top", "band_hz": [6000.0, 8000.0],
         "measure": {}})
    assert "MECH_WAIST_POSITION" not in M.mechanisms_for(
        {"code": "COV_V_NARROW", "position": "band_top", "band_hz": [6000.0, 8000.0],
         "measure": {}})
    assert "MECH_MOUTH_APERTURE" in M.mechanisms_for(
        {"code": "COV_H_WIDE", "position": "band_bottom", "band_hz": [500.0, 800.0],
         "measure": {}})
    assert "MECH_MOUTH_APERTURE" not in M.mechanisms_for(
        {"code": "COV_H_WIDE", "position": "interior", "band_hz": [500.0, 800.0],
         "measure": {}})
    assert "MECH_CROSS_PLANE_EVENT" in M.mechanisms_for(
        {"code": "COV_V_NARROW", "position": "interior", "band_hz": [9000.0, 12000.0],
         "measure": {"octave_span": 0.5}})
    assert "MECH_CROSS_PLANE_EVENT" not in M.mechanisms_for(
        {"code": "COV_V_NARROW", "position": "interior", "band_hz": [9000.0, 12000.0],
         "measure": {"octave_span": 1.5}})
    assert "MECH_FLARE_LOADING" in M.mechanisms_for(
        {"code": "LOAD_DEFICIT", "position": "interior", "band_hz": [700.0, 2000.0],
         "measure": {}})


# --------------------------------------------------------------------------- determinism

def test_identical_inputs_give_byte_identical_canon(di_repo):
    root, snap = di_repo
    ref = _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa")
    goal = _goal(BAND, CORR_H, CORR_V)
    a = diagnose(snap, root, ref, goal)
    b = diagnose(snap, root, _obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"), goal)
    assert C.canon(a) == C.canon(b)


def test_no_output_string_contains_health_words(di_repo):
    root, snap = di_repo
    ref = _obs_ref(snap, "runs/da/designs/a7aaaaaaaaaa")
    rep = diagnose(snap, root, ref, _goal(BAND, CORR_H, CORR_V,
                                          loading={"z_min": 0.7, "band_hz": list(BAND)},
                                          di={"slope_target_db_per_dec": 2.0,
                                              "slope_tolerance": 0.5,
                                              "roughness_tolerance": 0.1}))
    blob = json.dumps(rep).lower()
    assert "healthy" not in blob and "good" not in blob and "passes" not in blob
    # every rule appends a check entry: ran or skipped with a reason
    rules = {c["rule"] for c in rep["checks"]}
    assert {"R-SUPPORT", "R-COV", "R-LOBE", "R-BASIS", "R-DI", "R-LOAD", "R-RIPPLE"} <= rules
    for c in rep["checks"]:
        assert c["status"] in ("ran", "skipped")
        if c["status"] == "skipped":
            assert c.get("reason")


def test_options_validation_and_recording(di_repo):
    root, snap = di_repo
    ref = _obs_ref(snap, "runs/da/designs/a11aaaaaaaaa")
    with pytest.raises(C.DIError) as e:
        diagnose(snap, root, ref, _goal((1000.0, 8000.0), CORR_H, CORR_V),
                 options={"bogus": 1})
    assert e.value.code == "unknown_field"
    with pytest.raises(C.DIError) as e2:
        diagnose(snap, root, ref, _goal((1000.0, 8000.0), CORR_H, CORR_V),
                 options={"max_gap_oct": 0.0})
    assert e2.value.code == "bad_value"
    rep = diagnose(snap, root, ref, _goal((1000.0, 8000.0), CORR_H, CORR_V),
                   options={"max_gap_oct": 0.7, "width_basis": "legacy"})
    assert rep["inputs"]["max_gap_policy_oct"] == 0.7
    # with the raised policy the sparse grid is supported and coverage runs
    assert [c for c in rep["checks"] if c["rule"] == "R-COV" and c["plane"] == "h"][0]["status"] == "ran"
    assert _one(rep, "COV_H_NO_VIOLATION")["status"] == "not_observed"


def test_unknown_key_is_typed_error(di_repo):
    root, snap = di_repo
    bad = dict(_obs_ref(snap, "runs/da/designs/a1aaaaaaaaaa"))
    bad["key"] = "runs/nowhere/designs/xxxxxxxxxxxx"
    bad.pop("digest")
    with pytest.raises(C.DIError) as e2:
        diagnose(snap, root, C.make_observation_ref(bad), _goal(BAND, CORR_H, CORR_V))
    assert e2.value.code == "unknown_key"
