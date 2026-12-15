"""WP-2: offline tests for tools/hf/hf_band_audit.py (fake backend + fake profile module).

Modelled on ``tests/test_search_band_seam.py``: real run-directory/config plumbing, a synthetic
backend and the ``fake_build_mesh`` sphere mesh, no mesher/GPU.  Covered here: dry-run launches no
solver; the legacy response is read, never re-solved; the seam probe runs on the band-B mesh;
the GPU-lock policy refuses cleanly; writes stay under --out; and the cohort schema (including
the M4 ``config_path`` exception) resolves labels and designs.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib.util
import json
import shutil
import sys
import types
from pathlib import Path

import pytest

from hornlab_search.search import hf_extension
from hornlab_search.search import rundir
from hornlab_search.solve import cache as solve_cache
from test_search_support import SyntheticBackend, fake_build_mesh, fast_cfg, synthetic_response

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "hf" / "hf_band_audit.py"

_spec = importlib.util.spec_from_file_location("hf_band_audit", TOOL)
audit = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("hf_band_audit", audit)   # dataclasses resolve cls.__module__
_spec.loader.exec_module(audit)

A_TOP = 12699.21
FREQS_A = (8000.00, 8979.70, 10079.37, 11313.71, 12699.21)
FREQS_B = (12699.21, 14254.38, 16000.00, 17959.39)
LOW = (500.0, 1000.0, 8000.0)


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


def ext_profile(epw_a=6.0, epw_b=6.0):
    return FakeProfile("fake_ext", (
        FakeBand("A", FREQS_A, A_TOP, epw_a),
        FakeBand("B", FREQS_B, 17959.39, epw_b)))


def rough_profile(low=4.0, epw_a=4.0, epw_b=4.0):
    return FakeProfile("fake_rough", (
        FakeBand("L", LOW, 8000.0, low),
        FakeBand("A", FREQS_A, A_TOP, epw_a),
        FakeBand("B", FREQS_B, 17959.39, epw_b)))


@pytest.fixture
def fake_profiles(monkeypatch):
    mod = types.ModuleType("hornlab_search.search.hf_profiles")
    mod.hf18k_ext_draft = lambda a, b: ext_profile(a, b)
    mod.hf18k_audit_draft = lambda ref: ext_profile(ref, ref)
    mod.rough_full_draft = lambda low, a, b: rough_profile(low, a, b)
    monkeypatch.setitem(sys.modules, "hornlab_search.search.hf_profiles", mod)
    import hornlab_search.search as search_pkg

    monkeypatch.setattr(search_pkg, "hf_profiles", mod, raising=False)
    return mod


@pytest.fixture
def fake_report(monkeypatch):
    mod = types.ModuleType("hornlab_search.metrics.hf_report")
    mod.compute = lambda legacy, hf, profile, **kw: {
        "status": "hf_ok", "hf_rms_h": 1.0, "hf_rms_v": 1.2,
        "profile_id": getattr(profile, "profile_id", None),
        "throat_radius_m": kw.get("throat_radius_m")}
    monkeypatch.setitem(sys.modules, "hornlab_search.metrics.hf_report", mod)
    import hornlab_search.metrics as metrics_pkg

    monkeypatch.setattr(metrics_pkg, "hf_report", mod, raising=False)
    return mod


class _CliBackend(SyntheticBackend):
    def __init__(self):
        super().__init__()
        self.specs: list[tuple[str, tuple]] = []

    def _solve(self, mesh, spec):
        self.specs.append((str(mesh.path).replace("\\", "/"), tuple(spec.freqs_hz)))
        return super()._solve(mesh, spec)


@pytest.fixture
def backend(monkeypatch):
    be = _CliBackend()
    inner = fake_build_mesh()

    def build_mesh(design, mesh_spec, cfg, out_dir, **kw):
        be._params = dict(design.params)
        return inner(design, mesh_spec, cfg, out_dir, **kw)

    monkeypatch.setattr(hf_extension, "build_mesh", build_mesh)
    monkeypatch.setattr(audit, "_backend_for", lambda args, **kw: be)
    monkeypatch.setattr(audit, "_warm", lambda b: None)
    return be


def _write_run(runs: Path, name: str, design, cfg, *, with_config: bool = True) -> Path:
    run = runs / name
    run.mkdir(parents=True)
    if with_config:
        rundir.write_config_snapshot(run, cfg)
    (run / "run.json").write_text(json.dumps({"mode": "screen", "backend": "beat_cuda"}),
                                  encoding="utf-8")
    row = {"n": 0, "ok": True, "design_hash": design.hash(), "objective": 1.0,
           "family": design.family, "params": design.params}
    (run / "search.ndjson").write_text(json.dumps(row) + "\n", encoding="utf-8")
    ddir = run / "designs" / design.hash()
    ddir.mkdir(parents=True)
    (ddir / "design.json").write_text(
        json.dumps({"family": design.family, "params": design.params,
                    "design_hash": design.hash()}), encoding="utf-8")
    solve_cache.save_response(
        ddir / "response.npz",
        synthetic_response(design.params, (8000.0,), angle_count=73, balloon_points=64))
    return run


@pytest.fixture
def env(tmp_path, smoke_cfg, fake_profiles, fake_report):
    from hornlab_search.design.space import DesignSpace

    cfg = fast_cfg(smoke_cfg)
    design = DesignSpace.from_config(cfg).seed
    runs = tmp_path / "runs"
    runs.mkdir()
    run = _write_run(runs, "run_a", design, cfg)
    return {"tmp": tmp_path, "runs": runs, "run": run, "design": design, "cfg": cfg}


def _args(env, out, *extra):
    return ["--run", str(env["run"]), "--designs", env["design"].hash(),
            "--out", str(out), "--runs-root", str(env["runs"]),
            "--cache-dir", str(env["tmp"] / "cache"), *extra]


def _results(out: Path) -> list[dict]:
    lines = (out / "RESULT.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines if x.strip()]


def test_dry_run_launches_no_solver_and_writes_mesh_reports(env, backend, tmp_path):
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6",
                          "--dry-run"))
    assert rc == 0
    assert backend.calls == 0
    rows = _results(out)
    assert len(rows) == 1
    row = rows[0]
    assert row["dry_run"] is True
    assert row["status"] == hf_extension.HF_STATUS_OK
    assert {b["band"] for b in row["bands"]} == {"A", "B"}
    for band in row["bands"]:
        assert band["n_dof"] == 12          # the fake sphere's P1 node count
        assert band["mesh_fidelity_status"] in ("source_valid_only", "global_max_edge_valid",
                                                "not_assessed")
        assert (out / row["design_hash"] / "bands" / band["band"] / "mesh.msh").is_file()


def test_non_dry_run_reads_legacy_and_solves_the_hf_bands(env, backend, fake_report,
                                                          monkeypatch, tmp_path):
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    out = tmp_path / "out"
    before = sorted(str(p.relative_to(env["run"])) for p in env["run"].rglob("*"))
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6"))
    assert rc == 0
    row = _results(out)[0]
    assert row["status"] == hf_extension.HF_STATUS_OK
    assert row["legacy_response"]["status"] == "loaded"
    assert row["legacy_seam"]["status"] == hf_extension.SEAM_PASS
    assert row["hf_report_status"] == "hf_ok"
    assert (out / row["design_hash"] / "hf_report.json").is_file()
    # band A, band B, and the seam probe on the band-B mesh
    assert len(backend.specs) == 3
    probes = [(p, f) for p, f in backend.specs if f == (12699.21,)]
    assert len(probes) == 1 and "/bands/B/" in probes[0][0]
    # the legacy band (one frequency at 8000) is never re-solved
    assert not any(f == (8000.0,) for _, f in backend.specs)
    # the source run is read-only
    after = sorted(str(p.relative_to(env["run"])) for p in env["run"].rglob("*"))
    assert after == before


def test_gpu_lock_refusal_is_clean_and_solver_free(env, backend, monkeypatch, tmp_path):
    monkeypatch.delenv("HORNLAB_GPU_LOCK", raising=False)
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6"))
    assert rc == 1
    assert backend.calls == 0
    assert not (out / "RESULT.jsonl").exists()


def test_rough_full_dry_run_uses_epw_low_and_no_legacy(env, backend, tmp_path):
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--fidelity", "rough_full", "--epw-low", "4",
                          "--epw-a", "4", "--epw-b", "4", "--dry-run"))
    assert rc == 0
    row = _results(out)[0]
    low = next(b for b in row["bands"] if b["band"] == "L")
    assert low["epw"] == 4.0
    assert low["f_max_hz"] == 8000.0
    assert low["freqs_hz"] == list(LOW)
    assert row["fidelity"] == "rough_full"
    assert row["legacy_response"]["status"] == "not_applicable"


def test_dof_refusal_is_information_in_dry_run(env, backend, monkeypatch, tmp_path):
    monkeypatch.setattr(hf_extension, "_dof_from_mesh", lambda mesh: (99999, 1, "test"))
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6",
                          "--dry-run"))
    assert rc == 0
    row = _results(out)[0]
    assert row["status"] == hf_extension.HF_STATUS_REFUSED_DOF
    assert all(b["status"] == hf_extension.HF_STATUS_REFUSED_DOF for b in row["bands"])


def test_cohort_schema_labels_and_config_path(env, fake_profiles, backend, tmp_path):
    runs = env["runs"]
    cfg = env["cfg"]
    design_b = dataclasses.replace(env["design"],
                                   params={**env["design"].params, "L_mm": 250.0})
    # M4-style run: search.ndjson + designs/, no config.yaml; config lives elsewhere under runs/
    run_b = _write_run(runs, "archived/F3", design_b, cfg, with_config=False)
    configs = runs / "configs"
    configs.mkdir()
    import yaml

    (configs / "morph__F3.yaml").write_text(
        yaml.safe_dump(cfg.raw, sort_keys=False), encoding="utf-8")
    cohort = {
        "schema": audit.COHORT_SCHEMA,
        "designs": [
            {"label": "M1", "design_hash": env["design"].hash(), "source_run": "run_a",
             "family": "OSSE", "n_dof": 4462, "epw": 8.0},     # extra metadata is ignored
            {"label": "M4", "design_hash": design_b.hash(), "source_run": "archived/F3",
             "config_path": "configs/morph__F3.yaml"},
        ],
    }
    cpath = tmp_path / "cohort.json"
    cpath.write_text(json.dumps(cohort), encoding="utf-8")
    out = tmp_path / "out"
    rc = audit.main(["--cohort", str(cpath), "--out", str(out), "--runs-root", str(runs),
                     "--cache-dir", str(tmp_path / "cache"), "--profile", "ext",
                     "--epw-a", "6", "--epw-b", "6", "--dry-run"])
    assert rc == 0
    rows = _results(out)
    assert [r["label"] for r in rows] == ["M1", "M4"]
    assert [r["design_hash"] for r in rows] == [env["design"].hash(), design_b.hash()]
    m4 = rows[1]
    assert Path(m4["config_path"]).name == "morph__F3.yaml"
    assert Path(m4["config_path"]).parent == configs
    assert m4["status"] == hf_extension.HF_STATUS_OK
    assert run_b.is_dir()


def test_band_frequency_subset_reaches_the_solve(env, backend, monkeypatch, tmp_path):
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6",
                          "--bands", "A", "--freqs", "8000,10079.37,12699.21"))
    assert rc == 0
    row = _results(out)[0]
    assert row["bands"][0]["band"] == "A"
    assert row["bands"][0]["freqs_hz"] == [8000.0, 10079.37, 12699.21]
    assert all(f == (8000.0, 10079.37, 12699.21) for _, f in backend.specs)


def test_dry_run_band_cap_uses_hf_guard_not_the_run_screen_cap(env, backend, monkeypatch,
                                                              tmp_path):
    """E0 fix (M2 repro): a run with 8,900 caps must not refuse a 10,053-DOF HF band."""
    from hornlab_search.mesh import sizing

    import yaml

    low_raw = copy.deepcopy(env["cfg"].raw)
    low_raw.setdefault("mesh", {}).update(
        {"dof_cap_screen": 8900, "dof_cap_verify": 8900, "dof_cap_final": 8900})
    (env["run"] / "config.yaml").write_text(yaml.safe_dump(low_raw, sort_keys=False),
                                            encoding="utf-8")
    from hornlab_search.config import load_config

    low_cfg = load_config(env["run"] / "config.yaml")
    expected = sizing.max_triangles_for(
        hf_extension.HF_BAND_DOF_MAX, low_cfg.mesh.quadrants,
        low_cfg.mesh.dof_per_triangle, low_cfg.mesh.max_triangle_slack)
    monkeypatch.setattr(hf_extension, "_dof_from_mesh", lambda mesh: (10053, 1, "test"))
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6",
                          "--dry-run"))
    assert rc == 0
    row = _results(out)[0]
    assert all(band["status"] == hf_extension.HF_STATUS_OK for band in row["bands"])
    assert all(band["n_dof"] == 10053 for band in row["bands"])
    assert all(band["max_triangles"] == expected for band in row["bands"])


def test_cohort_brief_path_overrides_a_stale_config_brief_file(env, backend, fake_report,
                                                               tmp_path):
    """E0 fix (M4 repro): a stale absolute brief_file is overridden by cohort.brief_path."""
    import yaml

    runs = env["runs"]
    stale = copy.deepcopy(env["cfg"].raw)
    stale["brief_file"] = r"C:\does\not\exist\morph__12kprobe.yaml"
    (runs / "configs").mkdir(exist_ok=True)
    (runs / "configs" / "stale.yaml").write_text(yaml.safe_dump(stale, sort_keys=False),
                                                 encoding="utf-8")
    (runs / "briefs").mkdir()
    # 1.4 in exit radius: matches the smoke config's pinned r0_mm (a mismatched brief pin is
    # refused by design, so the test brief must be compatible with the config it overrides).
    shutil.copy(REPO_ROOT / "examples" / "briefs" / "osse_75x45.yaml",
                runs / "briefs" / "good_brief.yaml")
    entry = {"label": "M4b", "design_hash": env["design"].hash(), "source_run": "run_a",
             "config_path": "configs/stale.yaml", "brief_path": "briefs/good_brief.yaml"}
    cohort = tmp_path / "cohort.json"
    cohort.write_text(json.dumps({"schema": audit.COHORT_SCHEMA, "designs": [entry]}),
                      encoding="utf-8")
    out = tmp_path / "out"
    rc = audit.main(["--cohort", str(cohort), "--out", str(out), "--runs-root", str(runs),
                     "--cache-dir", str(tmp_path / "cache"), "--profile", "ext",
                     "--epw-a", "6", "--epw-b", "6", "--dry-run"])
    assert rc == 0
    row = _results(out)[0]
    assert row["label"] == "M4b"
    assert Path(row["brief_path"]).name == "good_brief.yaml"
    assert row["status"] == hf_extension.HF_STATUS_OK

    # Without the override the stale absolute brief_file is a design-level failure.
    del entry["brief_path"]
    cohort2 = tmp_path / "cohort_stale.json"
    cohort2.write_text(json.dumps({"schema": audit.COHORT_SCHEMA, "designs": [entry]}),
                       encoding="utf-8")
    out2 = tmp_path / "out_stale"
    rc2 = audit.main(["--cohort", str(cohort2), "--out", str(out2), "--runs-root", str(runs),
                      "--cache-dir", str(tmp_path / "cache"), "--profile", "ext",
                      "--epw-a", "6", "--epw-b", "6", "--dry-run"])
    assert rc2 == 1
    bad = _results(out2)[0]
    assert bad["status"] == hf_extension.HF_STATUS_NOT_EVALUATED
    assert "brief_file" in bad.get("error", "")


def test_real_wp1_hf_report_integration(backend, smoke_cfg, monkeypatch, tmp_path):
    """No fake profile/report: the real HFProfile + hf_report.compute mapping path runs."""
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    cfg = fast_cfg(load_config(REPO_ROOT / "examples" / "search_smoke.yaml"))
    design = DesignSpace.from_config(cfg).seed
    runs = tmp_path / "runs"
    runs.mkdir()
    run = _write_run(runs, "run_a", design, cfg)
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    out = tmp_path / "out"
    rc = audit.main(["--run", str(run), "--designs", design.hash(), "--out", str(out),
                     "--runs-root", str(runs), "--cache-dir", str(tmp_path / "cache"),
                     "--profile", "ext", "--epw-a", "6", "--epw-b", "6"])
    assert rc == 0
    row = _results(out)[0]
    # The single-frequency synthetic legacy response cannot give a low-band W1 mean, so the
    # report's typed plane status correctly becomes the design status.  What matters here is
    # that the real report accepted the real HFProfile and the band mapping.
    assert row["hf_report_status"] in (hf_extension.HF_STATUS_OK,
                                       hf_extension.HF_STATUS_PLANE_UNMEASURED)
    report = json.loads((out / design.hash() / "hf_report.json").read_text(encoding="utf-8"))
    assert report["form"] == "mapping"
    assert report["seam"]["ab"]["status"] == "assessable"
    assert report["profile_id"] == row["profile_id"]


def test_bempp_cpu_does_not_require_the_gpu_lock(env, backend, fake_report, monkeypatch,
                                                  tmp_path):
    monkeypatch.delenv("HORNLAB_GPU_LOCK", raising=False)
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--backend", "bempp_cpu", "--profile", "ext",
                          "--epw-a", "6", "--epw-b", "6"))
    assert rc == 0
    assert backend.calls == 3
    assert _results(out)[0]["backend"] == "bempp_cpu"


def test_legacy_seam_is_not_assessable_without_8000(env, backend, fake_report, monkeypatch,
                                                     tmp_path):
    solve_cache.save_response(
        env["run"] / "designs" / env["design"].hash() / "response.npz",
        synthetic_response(env["design"].params, (700.0,), angle_count=73, balloon_points=64))
    monkeypatch.setenv("HORNLAB_GPU_LOCK", "refuse")
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6"))
    assert rc == 0
    seam = _results(out)[0]["legacy_seam"]
    assert seam["status"] == hf_extension.SEAM_NOT_ASSESSABLE
    assert "8000" in seam["reason"]


def test_audit_profile_uses_epw_ref(env, backend, tmp_path):
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "audit", "--epw-ref", "10", "--dry-run"))
    assert rc == 0
    row = _results(out)[0]
    assert row["fidelity"] == "hf_audit"
    assert all(band["epw"] == 10.0 for band in row["bands"])


def test_missing_wp1_profile_module_is_a_usage_error(env, monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "hornlab_search.search.hf_profiles", None)
    import hornlab_search.search as search_pkg

    monkeypatch.delattr(search_pkg, "hf_profiles", raising=False)
    out = tmp_path / "out"
    rc = audit.main(_args(env, out, "--profile", "ext", "--epw-a", "6", "--epw-b", "6"))
    assert rc == 2


def test_backend_for_mirrors_cuda_fused(monkeypatch):
    """The audit backend must inherit solve.cuda_fused, else it warms a non-fused host."""
    import hornlab_search.solve.base as base

    seen = {}

    def fake_get_backend(name, **kwargs):
        seen["name"] = name
        seen["kwargs"] = kwargs
        return object()

    monkeypatch.setattr(base, "get_backend", fake_get_backend)
    args = types.SimpleNamespace(backend="beat_cuda", timeout_s=12.5)
    audit._backend_for(args, cuda_fused=True)
    assert seen == {"name": "beat_cuda", "kwargs": {"timeout_s": 12.5, "cuda_fused": True}}
    audit._backend_for(args, cuda_fused=False)
    assert seen["kwargs"]["cuda_fused"] is False

    args_cpu = types.SimpleNamespace(backend="bempp_cpu", timeout_s=12.5)
    audit._backend_for(args_cpu, cuda_fused=True)
    assert "cuda_fused" not in seen["kwargs"]
