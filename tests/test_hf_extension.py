"""WP-2: HF band specs, DOF guard, seam probe, caching and typed statuses (offline, fake mesh).

The frequencies are HF18K §4.2's draft ext values; the profile object is a local duck-typed
stand-in for WP-1's ``HFProfile`` so this file does not depend on that module landing.
"""
from __future__ import annotations

import dataclasses
import json
import sys
import types

import numpy as np
import pytest

from hornlab_search.search import hf_extension
from hornlab_search.solve.base import arc_angles_deg
from hornlab_search.types import Response
from test_search_support import LIBS, SyntheticBackend, fast_cfg, fake_build_mesh

FREQS_A = (8000.00, 8979.70, 10079.37, 11313.71, 12699.21)
FREQS_B = (12699.21, 14254.38, 16000.00, 17959.39)
A_TOP_HZ = 12699.21


@dataclasses.dataclass(frozen=True)
class FakeBand:
    name: str
    freqs_hz: tuple
    f_max_hz: float
    epw: float


@dataclasses.dataclass(frozen=True)
class FakeProfile:
    profile_id: str
    bands: tuple
    dof_max: int = hf_extension.HF_BAND_DOF_MAX
    observation_overrides: dict = dataclasses.field(default_factory=dict)


def profile(epw_a: float = 6.0, epw_b: float = 7.0, **kw) -> FakeProfile:
    bands = (FakeBand("A", FREQS_A, A_TOP_HZ, epw_a),
             FakeBand("B", FREQS_B, 17959.39, epw_b))
    return FakeProfile("test_ext_draft", bands, **kw)


class _Recorder(SyntheticBackend):
    """Records every (mesh path, spec) the band solver hands the backend."""

    def __init__(self):
        super().__init__()
        self.calls_log: list[tuple[str, tuple]] = []

    def _solve(self, mesh, spec):
        self.calls_log.append((str(mesh.path).replace("\\", "/"), tuple(spec.freqs_hz)))
        return super()._solve(mesh, spec)


@pytest.fixture
def design(smoke_cfg):
    from hornlab_search.design.space import DesignSpace

    return DesignSpace.from_config(fast_cfg(smoke_cfg)).seed


@pytest.fixture
def cfg(smoke_cfg):
    return fast_cfg(smoke_cfg)


@pytest.fixture
def recording_mesh(monkeypatch, design):
    inner = fake_build_mesh()
    seen = []

    def build_mesh(design_, mesh_spec, cfg_, out_dir, **kw):
        seen.append(dataclasses.replace(mesh_spec))
        return inner(design_, mesh_spec, cfg_, out_dir, **kw)

    monkeypatch.setattr(hf_extension, "build_mesh", build_mesh)
    return seen


def _ctx(cfg, tmp_path):
    from hornlab_search.search.evaluate import make_context

    return make_context(cfg, None, lib_shas=LIBS, cache_dir=tmp_path / "cache")


def _backend(design):
    be = _Recorder()
    be._params = dict(design.params)
    return be


def test_hf_dof_max_matches_the_wp1_profile_module():
    """One source of truth: the profile module owns HF_BAND_DOF_MAX (HF18K §4.2)."""
    from hornlab_search.search import hf_profiles

    assert hf_extension.HF_BAND_DOF_MAX == hf_profiles.HF_BAND_DOF_MAX == 23000


def test_real_wp1_ext_profile_interface(cfg, design, recording_mesh, tmp_path):
    from hornlab_search.search.hf_profiles import hf18k_ext_draft

    prof = hf18k_ext_draft(6.0, 7.0)
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), prof)
    assert result["profile_id"].startswith("hf18k_ext_draft_")
    assert result["bands"]["A"]["freqs_hz"] == list(FREQS_A)
    assert result["bands"]["B"]["freqs_hz"] == list(FREQS_B)
    assert result["seams"]["A->B@12699.21"]["status"] == hf_extension.SEAM_PASS
    assert result["dof_max"] == 23000


def test_real_wp1_rough_profile_fills_the_run_legacy_grid(cfg, design, recording_mesh,
                                                          tmp_path):
    from hornlab_search.config import mode_freqs
    from hornlab_search.search.hf_profiles import rough_full_draft

    prof = rough_full_draft(4.0, 4.0, 4.0)
    plan = hf_extension.plan_hf_bands(
        design, cfg, "screen", tmp_path / "r", prof, ctx=_ctx(cfg, tmp_path))
    legacy = next(p for p in plan["bands"] if p.name == "legacy_le_8khz")
    expected = tuple(float(f) for f in mode_freqs("screen", cfg) if f <= 8000.0)
    assert legacy.freqs_hz == expected
    assert legacy.epw == 4.0 and legacy.f_max_hz == 8000.0
    assert plan["observation_overrides"]["balloon_points"] == 0


def test_status_vocabulary_is_the_plan_set():
    assert set(hf_extension.HF_STATUSES) == {
        "hf_ok", "hf_band_refused_dof", "hf_band_refused_mesh", "hf_mesh_failed",
        "hf_solve_failed", "hf_seam_fail", "hf_plane_unmeasured", "hf_not_evaluated"}


def test_band_specs_carry_profile_epw_and_fmax(cfg, design, recording_mesh, tmp_path):
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile())
    assert result["status"] == hf_extension.HF_STATUS_OK
    assert [(s.epw, s.f_max_hz) for s in recording_mesh] == [
        (6.0, A_TOP_HZ), (7.0, 17959.39)]
    rows = result["bands"]
    assert rows["A"]["freqs_hz"] == list(FREQS_A)
    assert rows["B"]["freqs_hz"] == list(FREQS_B)
    # 2 band solves + 1 seam probe
    assert len(backend.calls_log) == 3


def test_seam_probe_is_lower_band_top_on_the_upper_mesh(cfg, design, recording_mesh, tmp_path):
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile())
    probes = [(path, freqs) for path, freqs in backend.calls_log if freqs == (12699.21,)]
    assert len(probes) == 1
    path, _ = probes[0]
    assert "/bands/B/" in path or path.endswith("/bands/B")
    seam = result["seams"]["A->B@12699.21"]
    assert seam["freq_hz"] == 12699.21
    assert seam["probe_band"] == "B"
    assert seam["status"] == hf_extension.SEAM_PASS
    assert result["status"] == hf_extension.HF_STATUS_OK


def test_dof_guard_refuses_before_any_solve(cfg, design, recording_mesh, tmp_path, monkeypatch):
    monkeypatch.setattr(hf_extension, "_dof_from_mesh",
                        lambda mesh: (hf_extension.HF_BAND_DOF_MAX + 1, 1, "test"))
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile())
    assert result["status"] == hf_extension.HF_STATUS_REFUSED_DOF
    assert backend.calls == 0
    for row in result["bands"].values():
        assert row["status"] == hf_extension.HF_STATUS_REFUSED_DOF
        assert row["guard"] == "hf_band_dof_max"
        assert row["n_dof"] == hf_extension.HF_BAND_DOF_MAX + 1


def test_cache_hit_does_not_call_the_solver_again(cfg, design, recording_mesh, tmp_path):
    first = _backend(design)
    ctx1 = _ctx(cfg, tmp_path)
    hf_extension.solve_hf_bands(design, cfg, "screen", tmp_path / "d1", first, ctx1, profile())
    assert first.calls == 3
    second = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d2", second, _ctx(cfg, tmp_path), profile())
    assert second.calls == 0
    assert result["bands"]["A"]["from_disk"] is True
    assert result["bands"]["B"]["from_disk"] is True


def test_mesh_refusal_is_typed(cfg, design, monkeypatch, tmp_path):
    from hornlab_search.types import GeometryInvalidError

    def refuse(*a, **k):
        raise GeometryInvalidError("synthetic mirror-plane refusal")

    monkeypatch.setattr(hf_extension, "build_mesh", refuse)
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile())
    assert result["status"] == hf_extension.HF_STATUS_REFUSED_MESH
    assert backend.calls == 0


def test_solve_failure_is_typed(cfg, design, recording_mesh, tmp_path):
    backend = _backend(design)
    backend.fail_on = {2: "fail"}          # the second band solve fails
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile())
    assert result["bands"]["A"]["status"] == hf_extension.HF_STATUS_OK
    assert result["bands"]["B"]["status"] == hf_extension.HF_STATUS_SOLVE_FAILED
    assert result["status"] == hf_extension.HF_STATUS_SOLVE_FAILED
    seam = result["seams"]["A->B@12699.21"]
    assert seam["status"] == hf_extension.SEAM_NOT_ASSESSABLE
    # A failed band-B solve must not spend a seam probe on that band's mesh.
    assert backend.calls == 2


def test_seam_failure_sets_the_overall_status(cfg, design, recording_mesh, tmp_path):
    class Bumped(_Recorder):
        def _solve(self, mesh, spec):
            out = super()._solve(mesh, spec)
            if len(spec.freqs_hz) == 1 and "/bands/B/" in str(mesh.path).replace("\\", "/"):
                r = out.response
                r.spl_h_db = np.asarray(r.spl_h_db, dtype=float) + 5.0
                from hornlab_search.types import SolveOutcome

                return SolveOutcome(True, r, out.seconds, out.peak_vram_mb, "")
            return out

    be = Bumped()
    be._params = dict(design.params)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", be, _ctx(cfg, tmp_path), profile())
    seam = result["seams"]["A->B@12699.21"]
    assert seam["status"] == hf_extension.SEAM_FAIL
    assert result["status"] == hf_extension.HF_STATUS_SEAM_FAIL


def test_band_mesh_cap_uses_the_profile_dof_guard(cfg, design, tmp_path, monkeypatch):
    """E0 fix: a low run cap (8,900) must not refuse a 10,053-DOF HF band.

    HF18K §4.2 makes ``HF_BAND_DOF_MAX = 23000`` the band resource guard; the run's screen cap
    is a legacy-band guard.  The band MeshSpec's triangle ceiling is raised to the 23,000-derived
    value, ``build_mesh`` is called with ``mode=None`` so ``dof_cap_for`` derives the cap from
    that ceiling, and the profile's ``n_dof > dof_max`` check remains the only DOF refusal.
    """
    from hornlab_search.mesh import sizing

    inner = fake_build_mesh()
    build_modes = []

    def build_mesh(design_, mesh_spec, cfg_, out_dir, **kw):
        build_modes.append(kw.get("mode"))
        return inner(design_, mesh_spec, cfg_, out_dir, **kw)

    monkeypatch.setattr(hf_extension, "build_mesh", build_mesh)
    low = dataclasses.replace(
        cfg, mesh=dataclasses.replace(cfg.mesh, dof_cap_screen=8900,
                                      dof_cap_verify=8900, dof_cap_final=8900))
    band = FakeBand("A", FREQS_A, A_TOP_HZ, 6.0)
    mspec, _sspec = hf_extension.band_specs("screen", low, band)
    expected = sizing.max_triangles_for(
        hf_extension.HF_BAND_DOF_MAX, low.mesh.quadrants,
        low.mesh.dof_per_triangle, low.mesh.max_triangle_slack)
    run_cap_tri = sizing.max_triangles_for(
        8900, low.mesh.quadrants, low.mesh.dof_per_triangle, low.mesh.max_triangle_slack)
    assert mspec.max_triangles == expected
    assert expected > run_cap_tri

    # 10,053 DOF (the M2 E0 repro) is below the profile guard: the band must be OK.
    monkeypatch.setattr(hf_extension, "_dof_from_mesh", lambda mesh: (10053, 1, "test"))
    plan = hf_extension.plan_hf_bands(design, low, "screen", tmp_path / "low", profile(),
                                      ctx=_ctx(low, tmp_path))
    assert [p.status for p in plan["bands"]] == [hf_extension.HF_STATUS_OK] * 2
    assert build_modes == [None, None]      # mode=None: the band spec's cap is authoritative
    meta = json.loads((tmp_path / "low" / "bands" / "A" / "band_meta.json")
                      .read_text(encoding="utf-8"))
    assert meta["max_triangles"] == expected
    assert meta["hf_max_triangles"] == expected

    # The profile guard still refuses above dof_max (23,001 > 23,000).
    monkeypatch.setattr(hf_extension, "_dof_from_mesh", lambda mesh: (23001, 1, "test"))
    over = hf_extension.plan_hf_bands(design, low, "screen", tmp_path / "over", profile(),
                                      ctx=_ctx(low, tmp_path))
    assert over["status"] == hf_extension.HF_STATUS_REFUSED_DOF
    assert all(p.status == hf_extension.HF_STATUS_REFUSED_DOF for p in over["bands"])


def test_band_specs_reject_a_top_frequency_above_fmax(cfg):
    bad = FakeBand("A", (8000.0, 20000.0), 12699.21, 6.0)
    with pytest.raises(hf_extension.HfBandError, match="exceeds f_max_hz"):
        hf_extension.band_specs("screen", cfg, bad)


def test_even_angle_count_is_refused(cfg, design, recording_mesh, tmp_path):
    with pytest.raises(hf_extension.HfBandError, match="odd integer"):
        hf_extension.solve_hf_bands(
            design, cfg, "screen", tmp_path / "d", _backend(design), _ctx(cfg, tmp_path),
            profile(), observation_overrides={"angle_count": 72})


def test_freq_subset_filters_each_band(cfg, design, recording_mesh, tmp_path):
    backend = _backend(design)
    result = hf_extension.solve_hf_bands(
        design, cfg, "screen", tmp_path / "d", backend, _ctx(cfg, tmp_path), profile(),
        bands=["A"], freqs_hz=[8000.0, 12699.21])
    assert result["bands"]["A"]["freqs_hz"] == [8000.0, 12699.21]
    assert "B" not in result["bands"]
    assert all(freqs in ((8000.0, 12699.21), (12699.21,)) for _, freqs in backend.calls_log)


def test_unknown_frequency_is_a_usage_error(cfg, design, recording_mesh, tmp_path):
    with pytest.raises(hf_extension.HfBandError, match="do not appear"):
        hf_extension.plan_hf_bands(
            design, cfg, "screen", tmp_path / "d", profile(), ctx=_ctx(cfg, tmp_path),
            freqs_hz=[12345.0])


def test_stack_keeps_the_lower_band_at_the_seam():
    freqs_a = np.asarray([8000.0, 12699.21])
    freqs_b = np.asarray([12699.21, 14254.38])
    ang = arc_angles_deg(3)

    def resp(freqs, level):
        nf = freqs.size
        spl = np.full((nf, 3), level, dtype=float)
        return Response(freqs_hz=freqs, h_angles_deg=ang.copy(), v_angles_deg=ang.copy(),
                        spl_h_db=spl, spl_v_db=spl.copy(), balloon_dirs=None,
                        spl_balloon_db=None, z_throat=None, n_dof=10, meta={})

    merged = hf_extension.stack_responses([resp(freqs_a, 90.0), resp(freqs_b, 80.0)])
    assert merged is not None
    assert merged.freqs_hz.tolist() == [8000.0, 12699.21, 14254.38]
    # the seam keeps the LOWER band's value (90 dB), not the upper band's (80 dB)
    assert np.allclose(merged.spl_h_db[1], 90.0)
    assert merged.meta["hf_seam_duplicates_dropped_hz"] == [12699.21]


def test_profile_loader_dispatches_to_the_wp1_interface(monkeypatch):
    fake = types.ModuleType("hornlab_search.search.hf_profiles")
    calls = {}

    def ext(a, b):
        calls["ext"] = (a, b)
        return profile(a, b)

    def audit(ref):
        calls["audit"] = ref
        return profile(ref, ref)

    def rough(low, a, b):
        calls["rough"] = (low, a, b)
        return profile(a, b)

    fake.hf18k_ext_draft = ext
    fake.hf18k_audit_draft = audit
    fake.rough_full_draft = rough
    monkeypatch.setitem(sys.modules, "hornlab_search.search.hf_profiles", fake)
    import hornlab_search.search as search_pkg

    monkeypatch.setattr(search_pkg, "hf_profiles", fake, raising=False)
    assert hf_extension.load_profile("ext", epw_a=6, epw_b=7).profile_id == "test_ext_draft"
    assert calls["ext"] == (6.0, 7.0)
    hf_extension.load_profile("audit", epw_ref=10)
    assert calls["audit"] == 10.0
    hf_extension.load_profile("rough_full", epw_low=4, epw_a=4, epw_b=4)
    assert calls["rough"] == (4.0, 4.0, 4.0)


def test_profile_loader_is_typed_when_the_module_is_missing(monkeypatch):
    def boom():
        raise hf_extension.HfProfileUnavailable("missing")

    monkeypatch.setattr(hf_extension, "_import_hf_profiles", boom)
    with pytest.raises(hf_extension.HfProfileUnavailable, match="missing"):
        hf_extension.load_profile("ext", epw_a=6, epw_b=6)


def test_profile_loader_requires_the_epw_flags():
    with pytest.raises(hf_extension.HfBandError, match="--epw-a"):
        hf_extension.load_profile("ext", epw_a=6, epw_b=None)


def test_seam_delta_matches_the_frozen_thresholds():
    ang = arc_angles_deg(5)

    def resp(level, width=10.0):
        spl = level - (np.abs(ang)[None, :] / width) ** 2 * 6.0
        return Response(freqs_hz=np.asarray([12699.21]), h_angles_deg=ang.copy(),
                        v_angles_deg=ang.copy(), spl_h_db=spl.copy(), spl_v_db=spl.copy(),
                        balloon_dirs=None, spl_balloon_db=None, z_throat=None, meta={})

    same = hf_extension.seam_delta(resp(90.0), 0, resp(90.0), 0)
    assert same["status"] == hf_extension.SEAM_PASS
    fail = hf_extension.seam_delta(resp(96.0), 0, resp(90.0), 0)
    assert abs(fail["on_axis_delta_db"]) > 0.5
    assert fail["status"] == hf_extension.SEAM_FAIL
