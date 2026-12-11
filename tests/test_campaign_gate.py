"""Offline tests for the Home campaign gate (C1). No solve, no controller, no launch.

The gate is a controller script under docs/evidence; it is imported by path. Every test uses a tmp
runs root and a tmp receipts file. A session-wide autouse fixture replaces every subprocess entry point
with a raise, so a test cannot start a solver or controller even by accident. The real
``gate_receipts.jsonl`` is guarded byte-for-byte around every test.
"""
from __future__ import annotations

import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
CAMPAIGN = REPO / "docs/evidence/campaign_home_2026-12-11"
REAL_RECEIPTS = CAMPAIGN / "gate_receipts.jsonl"
_SAVED_PATH = list(sys.path)
sys.path.insert(0, str(CAMPAIGN))
import selection  # noqa: E402


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, CAMPAIGN / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gate = _load("campaign_gate", "gate.py")
sys.path[:] = _SAVED_PATH  # do not leave the evidence directory shadowing later tests


@pytest.fixture(autouse=True)
def _forbid_subprocess(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("a CPU-only gate test attempted to launch a subprocess")

    for name in ("Popen", "run", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, boom)


@pytest.fixture(autouse=True)
def _real_receipts_untouched():
    before = REAL_RECEIPTS.read_bytes() if REAL_RECEIPTS.is_file() else b""
    yield
    after = REAL_RECEIPTS.read_bytes() if REAL_RECEIPTS.is_file() else b""
    assert after == before, "a test modified the historical gate_receipts.jsonl"


def _brief(name: str = "fixture_brief") -> dict:
    return {"name": name, "objective": {"version": 11}, "source": {"cap": "auto"}}


def _raw(*, fitness: str = "home_w1_v1", seed: int = 912211, algorithm: str = "cma",
         brief: dict | None = None, infeasible: str = "resample_strict",
         error_policy: str = "retry_same_then_stop", budget_counts: str = "valid",
         solve: dict | None = None, name: str = "fixture") -> dict:
    return {
        "name": name,
        "brief": brief or _brief(),
        "search": {"algorithm": algorithm, "seed": seed, "fitness": fitness,
                   "budget_counts": budget_counts, "infeasible_penalty": infeasible,
                   "error_policy": error_policy, "budget": 100, "max_attempts": 230},
        "objective": {"version": 11},
        "mesh": {"dof_cap_screen": 24000, "dof_cap_verify": 8900},
        "grid": {"screen_extra_hz": [250], "verify_points_per_octave": 6},
        "solve": solve or {"backend": "beat_cuda", "angle_count": 73, "balloon": True,
                           "balloon_points_screen": 1024, "balloon_points_verify": 1024,
                           "distance_m": 10.0, "cuda_fused": True},
    }


def _terms(*, objective: float, h: float = 80.0, v: float = 50.0, h_rms: float = 2.0,
           v_rms: float = 2.5, saturation: bool = False) -> dict:
    worst = max(h_rms, v_rms)
    sym = math.sqrt((h_rms * h_rms + v_rms * v_rms) / 2.0)
    fit_raw = 600.0 if saturation else objective
    return {
        "fitness_id": "home_w1_v1",
        "w1_status": "valid", "w1_h_status": "valid", "w1_v_status": "valid",
        "w1_h_mean_deg": h, "w1_v_mean_deg": v,
        "w1_h_rms_deg": h_rms, "w1_v_rms_deg": v_rms,
        "w1_worst_rms_deg": worst, "w1_sym_rms_deg": sym,
        "fit_A1": objective, "fit_raw": fit_raw,
        "fit_saturated": bool(fit_raw > selection.FITNESS_CAP),
        "J_v11": 3.0,
    }


def _unmeasured_terms() -> dict:
    return {"fitness_id": "home_w1_v1", "w1_status": "unmeasured",
            "w1_h_status": "unmeasured", "w1_v_status": "unmeasured",
            "fit_raw": selection.UNMEASURED_FITNESS, "fit_reason": "no connected crossing",
            "J_v11": 3.0}


def _row(n: int, design_hash: str, *, objective: float | None = 1.0, terms: dict | None = None,
         ok: bool = True, cached: bool = False, size: bool | dict = True,
         mode: str = "screen", backend: str = "beat_cuda",
         objective_version: int = 11) -> dict:
    if size is True:
        size = {"width_mm": 400.0, "candidate_fit": "inside",
                "surface_identity": {"design_hash": design_hash}}
    elif size is False:
        size = None
    row = {
        "n": n, "mode": mode, "design_hash": design_hash, "objective": objective,
        "objective_version": objective_version, "ok": ok, "error": "", "cached": cached,
        "backend": backend, "terms": terms if terms is not None else _terms(objective=objective),
    }
    if size is not None:
        row["size_feasibility"] = size
    return row


def _strict_state(raw: dict, *, generation: int, told: int, popsize: int = 4,
                  rows_total: int | None = None, valid: int | None = None,
                  draws: int | None = None, pending: dict | None = None,
                  caps_budget: int = 80, identity: dict | None = None) -> dict:
    if rows_total is not None and rows_total < 1 + told:
        raise AssertionError("fixture rows_total cannot be below seed + told")
    valid = told if valid is None else valid
    draws = 1 + told if draws is None else draws
    boundary = {"draws": draws, "attempts": told, "told": told, "generation": generation,
                "slot": 0, "n_valid": valid, "n_new": valid, "scored": valid, "valid": valid,
                "refusals": 0, "replacements": 0, "retries": 0, "backend_calls": valid,
                "cached_refusals": 0, "unknown_attempts": 0}
    return {
        "protocol": selection.STRICT_PROTOCOL,
        "code": selection.STRICT_CODE,
        "identity": identity or selection.strict_expected_identity(raw),
        "generation": generation, "told": told, "slot": 0, "draws": draws,
        "attempts": told, "scored": valid, "valid": valid,
        "caps": {"budget": caps_budget, "draws": 460, "max_attempts": 460, "deadline_s": None},
        "extensions": [], "pending": pending, "stop_reason": "",
        "boundary": boundary,
        "last_generation": {"generation": max(0, generation - 1),
                            "originals": [[0.0, 0.0, 0.0] for _ in range(popsize)],
                            "design_hashes": [f"gen{generation}_{i}" for i in range(popsize)],
                            "replacements": [[] for _ in range(popsize)]},
        "seed": {"design_hash": "seed", "objective": 1.0},
        "rng": {},
    }


def _provenance(raw: dict, *, schema: str | None = None, value: str | None = None,
                config_sha: str | None = None) -> dict:
    sha = config_sha or selection.config_sha(raw)
    return {"schema": "hornfab-run-provenance-v1", "starts": [{
        "event": "start", "utc": "2026-12-11T00:00:00Z", "config_sha": sha,
        "brief_content_hash": value, "brief_content_hash_schema": schema,
        "brief_source_sha256": None,
    }]}


def _write_run(tmp_path: Path, run_id: str, *, raw: dict | None = None, rows: list[dict] | None = None,
               status: str = "running", strict: dict | None = None,
               provenance: dict | None = None, config_sha_override: str | None = None) -> Path:
    run_dir = tmp_path / "runs" / run_id
    (run_dir / "designs").mkdir(parents=True)
    raw = raw or _raw()
    sha = config_sha_override or selection.config_sha(raw)
    meta = {"run_id": run_id, "config_name": raw["name"], "config_sha": sha,
            "config": raw, "mode": "screen", "backend": raw["solve"]["backend"],
            "objective_version": 11, "cma_seed": raw["search"]["seed"],
            "lib_shas": {"hornlab_search": "deadbeef"}, "status": status}
    (run_dir / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    (run_dir / "config.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    (run_dir / "provenance.json").write_text(
        json.dumps(provenance if provenance is not None else _provenance(raw)), encoding="utf-8")
    rows = rows or []
    lines = []
    for row in rows:
        lines.append(json.dumps(row))
        design = run_dir / "designs" / str(row["design_hash"])
        design.mkdir(parents=True, exist_ok=True)
        response = design / "response.npz"
        if not response.is_file():
            response.write_bytes(b"fixture")
    if rows:
        (run_dir / "search.ndjson").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if strict is not None:
        (run_dir / "cma").mkdir(exist_ok=True)
        (run_dir / "cma" / "strict_state.json").write_text(json.dumps(strict), encoding="utf-8")
    return run_dir


def _write_summary(tmp_path: Path, night: str, rows: list[dict]) -> Path:
    path = tmp_path / "nights" / night / "summary.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def _summary_row(job: str, run_dir: Path, *, exit_code: int = 0, evals: int | None = None,
                 stop_reason: str = "ok") -> dict:
    return {"id": job, "exit_code": exit_code, "run_dir": str(run_dir),
            "evals_ndjson": evals if evals is not None else 0,
            "stop_reason": stop_reason, "status": "ok" if exit_code == 0 else "watchdog"}


def _last_receipt(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8").splitlines()[-1])


def _args(tmp_path: Path, *argv: str) -> list[str]:
    return list(argv) + ["--runs-root", str(tmp_path), "--receipts", str(tmp_path / "receipts.jsonl")]


# ------------------------------------------------------------------ identity rule checks


def test_strict_identity_mirror_matches_production():
    from types import SimpleNamespace

    from hornlab_search.search.cma import STRICT_CODE_VERSION, STRICT_PROTOCOL
    from hornlab_search.search.cma import _strict_identity
    from hornlab_search.search.home_fitness import FITNESS_CAP, UNMEASURED_FITNESS

    assert selection.STRICT_PROTOCOL == STRICT_PROTOCOL
    assert selection.STRICT_CODE == STRICT_CODE_VERSION
    assert selection.FITNESS_CAP == FITNESS_CAP
    assert selection.UNMEASURED_FITNESS == UNMEASURED_FITNESS
    raw = _raw()
    cfg = SimpleNamespace(raw=raw, search=SimpleNamespace(
        seed=raw["search"]["seed"], algorithm=raw["search"]["algorithm"],
        infeasible_penalty=raw["search"]["infeasible_penalty"],
        error_policy=raw["search"]["error_policy"],
        budget_counts=raw["search"]["budget_counts"]))
    assert selection.strict_expected_identity(raw) == _strict_identity(cfg, None)


# ------------------------------------------------------------------ requires


def test_requires_complete_admits(tmp_path, capsys):
    run = _write_run(tmp_path, "20261211T000000Z-screen-aaaaaa",
                     rows=[_row(0, "dh0"), _row(1, "dh1")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, evals=2)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["status"] == "admitted"
    assert receipt["jobs"][0]["stop_class"] == "complete"
    assert receipt["jobs"][0]["rows"]["valid_unique"] == 2
    assert receipt["jobs"][0]["identity"]["brief_content_hash"]
    assert receipt["jobs"][0]["identity"]["config_sha"]
    assert receipt["jobs"][0]["identity"]["fitness"] == "home_w1_v1"
    assert receipt["jobs"][0]["identity"]["provenance_brief"]["compared"] is False
    assert receipt["jobs"][0]["run_json_status"] == "running"


def test_requires_watchdog_with_rows_and_min_admits(tmp_path):
    raw = _raw()
    strict = _strict_state(raw, generation=1, told=4, rows_total=6)
    run = _write_run(tmp_path, "20261211T000000Z-screen-bbbbbb",
                     raw=raw, rows=[_row(i, f"dh{i}") for i in range(6)], strict=strict)
    _write_summary(tmp_path, "p0", [_summary_row("job", run, exit_code=75, evals=6,
                                                 stop_reason="watchdog")])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job", "--min-valid", "4"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    job = receipt["jobs"][0]
    assert job["stop_class"] == "watchdog"
    assert job["checkpoint"]["coherent"] is True
    assert job["checkpoint"]["uncommitted_rows"] == 1
    assert job["min_valid"] == 4


def test_requires_watchdog_without_min_holds(tmp_path):
    raw = _raw()
    strict = _strict_state(raw, generation=1, told=4, rows_total=6)
    run = _write_run(tmp_path, "20261211T000000Z-screen-cccccc",
                     raw=raw, rows=[_row(i, f"dh{i}") for i in range(6)], strict=strict)
    _write_summary(tmp_path, "p0", [_summary_row("job", run, exit_code=75, evals=6,
                                                 stop_reason="watchdog")])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert job["decision"] == "hold"
    assert any("--min-valid" in r for r in job["decision_reasons"])


def test_requires_watchdog_no_rows_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-dddddd", rows=[])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, exit_code=75, evals=0,
                                                 stop_reason="watchdog")])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job", "--min-valid", "1"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("no valid unique rows" in r for r in job["decision_reasons"])
    assert any("no strict checkpoint" in r for r in job["decision_reasons"])


def test_requires_timeout_with_rows_admits(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-eeeeee",
                     rows=[_row(0, "dh0"), _row(1, "dh1")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, exit_code=124, evals=2,
                                                 stop_reason="timeout")])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 0
    assert _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]["stop_class"] == "timeout"


def test_requires_timeout_no_rows_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-ffffff", rows=[])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, exit_code=124, evals=0,
                                                 stop_reason="timeout")])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2


def test_requires_cached_only_typed_admits(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-111111",
                     rows=[_row(0, "dh0", cached=True), _row(1, "dh1", cached=True)])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, evals=2)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 0
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert job["rows"]["cached_rows"] == 2
    assert job["rows"]["noncached_rows"] == 0


def test_requires_duplicate_job_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-222222", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job", "job"))
    assert rc == 2
    assert "duplicate prerequisite job" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_requires_missing_ndjson_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-333333", rows=[_row(0, "dh0")])
    (run / "search.ndjson").unlink()
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("missing" in r for r in job["decision_reasons"])


def test_requires_config_sha_mismatch_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-444444",
                     rows=[_row(0, "dh0")], config_sha_override="deadbeefdead")
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("config_sha mismatch" in r for r in job["decision_reasons"])


def test_requires_wrong_run_id_pin_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-555554", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job",
                         "--expect-run-id", "job=some-other-run"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("pinned run_id" in r for r in job["decision_reasons"])


def test_requires_brief_pin_mismatch_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-555555", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job",
                         "--expect-brief-hash", "job=deadbeef"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("pinned brief_hash" in r for r in job["decision_reasons"])


def test_requires_fitness_pin_mismatch_holds(tmp_path):
    raw = _raw(fitness="")  # v11 arm
    run = _write_run(tmp_path, "20261211T000000Z-screen-666666", raw=raw,
                     rows=[_row(0, "dh0", terms={"J_v11": 3.0})])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job",
                         "--expect-fitness", "job=home_w1_v1"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("pinned fitness" in r for r in job["decision_reasons"])


def test_requires_wrong_row_fitness_identity_holds(tmp_path):
    terms = _terms(objective=1.0)
    terms["fitness_id"] = "v11"
    run = _write_run(tmp_path, "20261211T000000Z-screen-666667",
                     rows=[_row(0, "dh0", terms=terms)])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("row fitness_id" in r for r in job["decision_reasons"])


def test_requires_source_fidelity_pin_mismatch_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-777777", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job",
                         "--expect-source-fidelity", "job=deadbeef"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("pinned source_fidelity" in r for r in job["decision_reasons"])


def test_requires_duplicate_design_conflict_holds(tmp_path):
    rows = [_row(0, "dh0", objective=1.0), _row(1, "dh0", objective=2.0)]
    run = _write_run(tmp_path, "20261211T000000Z-screen-888888", rows=rows)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("conflicting duplicate" in r for r in job["decision_reasons"])


def test_requires_stale_receipt_is_not_trusted_or_rewritten(tmp_path):
    receipts = tmp_path / "receipts.jsonl"
    stale = b'{"status": "admitted", "check": "requires", "job": "job"}\n'
    receipts.write_bytes(stale)
    run = _write_run(tmp_path, "20261211T000000Z-screen-999999", rows=[])
    _write_summary(tmp_path, "p0", [_summary_row("job", run, evals=0)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    data = receipts.read_bytes()
    assert data.startswith(stale)
    assert data != stale
    assert json.loads(data.splitlines()[-1])["status"] == "held"


def test_requires_dry_run_writes_nothing(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-aaaaab", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job", "--dry-run"))
    assert rc == 0
    assert not (tmp_path / "receipts.jsonl").exists()
    assert not (tmp_path / "nights" / "night" / "STOP").exists()


def test_requires_receipts_append_only(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-aaaaac", rows=[_row(0, "dh0")])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    argv = _args(tmp_path, "requires", "night", "p0", "job")
    assert gate.main(argv) == 0
    first = (tmp_path / "receipts.jsonl").read_bytes()
    assert gate.main(argv) == 0
    second = (tmp_path / "receipts.jsonl").read_bytes()
    assert second.startswith(first)
    assert len(second.splitlines()) == 2


def test_requires_ok_row_missing_objective_holds(tmp_path):
    broken = _row(1, "dh1", objective=1.0)
    broken["objective"] = None
    run = _write_run(tmp_path, "20261211T000000Z-screen-aaaaad",
                     rows=[_row(0, "dh0"), broken])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "requires", "night", "p0", "job"))
    assert rc == 2
    job = _last_receipt(tmp_path / "receipts.jsonl")["jobs"][0]
    assert any("lack a usable design/objective" in r for r in job["decision_reasons"])


# ------------------------------------------------------------------ fitness_e2e


def test_fitness_e2e_checks_all_rows(tmp_path):
    rows = [_row(0, "dh0", objective=1.0), _row(1, "dh1", objective=2.0),
            _row(2, "dh2", objective=0.5)]
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00001", rows=rows)
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["fitness"]["measured"] == 3
    assert receipt["fitness"]["violations"] == []


def test_fitness_e2e_second_row_violation_holds(tmp_path):
    bad = _row(1, "dh1", objective=999.0)  # objective != min(fit_raw, 500)
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00002",
                     rows=[_row(0, "dh0", objective=1.0), bad])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert any("dh1" in r and "objective" in r for r in receipt["reason"].split("; "))


def test_fitness_e2e_unmeasured_uses_700_marker(tmp_path):
    rows = [_row(0, "dh0", objective=1.0),
            _row(1, "dh1", objective=selection.UNMEASURED_FITNESS,
                 terms=_unmeasured_terms())]
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00003", rows=rows)
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["fitness"]["measured"] == 1
    assert receipt["fitness"]["unmeasured"] == 1


def test_fitness_e2e_unmeasured_capped_500_is_a_violation(tmp_path):
    terms = _unmeasured_terms()
    terms["fit_raw"] = selection.FITNESS_CAP
    rows = [_row(0, "dh0", objective=1.0),
            _row(1, "dh1", objective=selection.FITNESS_CAP, terms=terms)]
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00004", rows=rows)
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    assert "unmeasured" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_fitness_e2e_ignores_refused_rows_but_reports_them(tmp_path):
    refused = {"n": 1, "mode": "screen", "design_hash": "dh1", "objective": 1000.0,
               "objective_version": 11, "ok": False, "error": "invalid geometry",
               "cached": False, "backend": "beat_cuda", "terms": {}}
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00005",
                     rows=[_row(0, "dh0", objective=1.0), refused])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["rows"]["valid_unique"] == 1
    assert len(receipt["rows"]["invalid_rows"]) == 1


def test_fitness_e2e_no_valid_rows_holds(tmp_path):
    refused = {"n": 0, "mode": "screen", "design_hash": "dh0", "objective": 1000.0,
               "objective_version": 11, "ok": False, "error": "invalid geometry",
               "cached": False, "backend": "beat_cuda", "terms": {}}
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00006", rows=[refused])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    assert "no valid unique rows" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_fitness_e2e_non_w1_run_holds(tmp_path):
    raw = _raw(fitness="", infeasible="flat", error_policy="legacy", budget_counts="new")
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00007", raw=raw,
                     rows=[_row(0, "dh0", terms={"J_v11": 3.0})])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    assert "not home_w1_v1" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_fitness_e2e_saturated_measured_row_uses_the_cap(tmp_path):
    terms = _terms(objective=500.0, saturation=True)
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00009",
                     rows=[_row(0, "dh0", objective=500.0, terms=terms)])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["fitness"]["measured"] == 1
    assert receipt["fitness"]["saturated"] == 1


def test_fitness_e2e_all_unmeasured_holds(tmp_path):
    run = _write_run(tmp_path, "20261211T000000Z-screen-f0000a",
                     rows=[_row(0, "dh0", objective=selection.UNMEASURED_FITNESS,
                                terms=_unmeasured_terms())])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    assert "no measured W1 row" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_fitness_e2e_ok_row_missing_objective_holds(tmp_path):
    broken = _row(1, "dh1", objective=1.0)
    broken["objective"] = None
    run = _write_run(tmp_path, "20261211T000000Z-screen-f00008",
                     rows=[_row(0, "dh0"), broken])
    _write_summary(tmp_path, "night", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "fitness_e2e", "night", "job"))
    assert rc == 2
    assert "lack a usable design/objective" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


# ------------------------------------------------------------------ improved / any_improved


def _arm_run(tmp_path: Path, run_id: str, *, worst: float = 2.60, seed_worst: float = 2.75,
             seed_h: float = 80.0, seed_v: float = 50.0, brief_name: str = "fixture_brief",
             fitness: str = "home_w1_v1", width: float | None = 400.0) -> Path:
    seed = _row(0, "seed", objective=0.9,
                terms=_terms(objective=0.9, h=seed_h, v=seed_v, h_rms=seed_worst,
                             v_rms=seed_worst - 0.1))
    if width is None:
        seed["size_feasibility"] = {"width_mm": None, "candidate_fit": "inside",
                                    "surface_identity": {"design_hash": "seed"}}
    arm = _row(1, "arm", objective=0.5,
               terms=_terms(objective=0.5, h=80.0, v=50.0, h_rms=worst, v_rms=worst - 0.05))
    if width is None:
        arm["size_feasibility"] = {"width_mm": None, "candidate_fit": "inside",
                                   "surface_identity": {"design_hash": "arm"}}
    raw = _raw(fitness=fitness, brief=_brief(brief_name))
    return _write_run(tmp_path, run_id, raw=raw, rows=[seed, arm])


def test_improved_same_identity_labels_screen_not_significance(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100001", worst=2.60, seed_worst=2.75)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["status"] == "admitted"
    assert receipt["screen_continuation"] is True
    assert "SCREEN continuation" in receipt["rule"]
    assert "never D-19 verify significance" in receipt["significance"]
    arm = receipt["arms"][0]
    assert arm["improved"] is True
    assert arm["eligible"]["best_worst_deg"] == pytest.approx(2.60)
    assert arm["reference"]["source"] == "seed"


def test_improved_wrong_reference_brief_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100002", worst=2.60, seed_worst=2.75)
    ref = _arm_run(tmp_path, "20261211T000000Z-screen-100003", worst=2.70, seed_worst=2.75,
                   brief_name="other_brief")
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10",
                         "--ref-run", str(ref)))
    assert rc == 2
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert "brief_content_hash" in receipt["reason"]


def test_improved_wrong_reference_fitness_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100004", worst=2.60, seed_worst=2.75)
    ref = _write_run(tmp_path, "20261211T000000Z-screen-100005",
                     raw=_raw(fitness="", infeasible="flat", error_policy="legacy",
                              budget_counts="new"),
                     rows=[_row(0, "seed", objective=0.9, terms={"J_v11": 3.0})])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10",
                         "--ref-run", str(ref)))
    assert rc == 2
    assert "fitness" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_improved_wrong_reference_source_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-10000b", worst=2.60, seed_worst=2.75)
    ref_raw = _raw(solve={"backend": "beat_cuda", "angle_count": 73, "balloon": True,
                          "balloon_points_screen": 1024, "balloon_points_verify": 1024,
                          "distance_m": 10.0, "cuda_fused": True,
                          "source_profile_alpha": 0.2})
    ref_seed = _row(0, "seed", objective=0.9,
                    terms=_terms(objective=0.9, h=80.0, v=50.0, h_rms=2.75, v_rms=2.65))
    ref = _write_run(tmp_path, "20261211T000000Z-screen-10000c", raw=ref_raw,
                     rows=[ref_seed])
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10",
                         "--ref-run", str(ref)))
    assert rc == 2
    assert "source_fidelity_id" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_improved_outside_candidate_envelope_is_not_a_size_rejection(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-10000d", worst=2.60, seed_worst=2.75)
    path = run / "search.ndjson"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    for row in rows:
        if row["design_hash"] == "arm":
            row["size_feasibility"]["candidate_fit"] = "outside"
            row["size_feasibility"]["width_mm"] = 900.0
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    arm = next(e for e in receipt["arms"][0]["eligible"]["eligible"]
               if e["design_hash"] == "arm")
    assert arm["candidate_fit"] == "outside"
    assert arm["width_mm"] == 900.0


def test_improved_no_eligible_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100006", worst=2.60, seed_worst=2.75,
                   width=None)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "improved", "night", "p0", "job", "2.75", "0.10"))
    assert rc == 2
    assert "no eligible W1 row" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_any_improved_holds_when_a_required_arm_is_missing(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100007", worst=2.60, seed_worst=2.75)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])  # "missing_arm" absent
    rc = gate.main(_args(tmp_path, "any_improved", "night", "p0", "0.10",
                         "job:2.75", "missing_arm:3.00"))
    assert rc == 2
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert "missing_arm" in receipt["reason"]
    assert "no summary row" in receipt["reason"]


def test_any_improved_duplicate_ids_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100008", worst=2.60, seed_worst=2.75)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "any_improved", "night", "p0", "0.10",
                         "job:2.75", "job:2.75"))
    assert rc == 2
    assert "duplicate arm job" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_any_improved_no_improvement_holds(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-100009", worst=2.70, seed_worst=2.75)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "any_improved", "night", "p0", "0.10", "job:2.75"))
    assert rc == 2
    assert "no arm improved" in _last_receipt(tmp_path / "receipts.jsonl")["reason"]


def test_any_improved_one_arm_improves_passes(tmp_path):
    run = _arm_run(tmp_path, "20261211T000000Z-screen-10000a", worst=2.60, seed_worst=2.75)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = gate.main(_args(tmp_path, "any_improved", "night", "p0", "0.10", "job:2.75"))
    assert rc == 0
    receipt = _last_receipt(tmp_path / "receipts.jsonl")
    assert receipt["arms"][0]["improved"] is True
    assert receipt["screen_continuation"] is True


def test_gate_writes_no_receipt_on_malformed_args(tmp_path):
    rc = gate.main(["--receipts", str(tmp_path / "r.jsonl"), "requires"])
    assert rc == 2
    assert not (tmp_path / "r.jsonl").exists()
