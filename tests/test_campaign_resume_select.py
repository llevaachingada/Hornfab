"""Offline tests for the pinned resume selector (C1). No solve, no controller, no launch.

Every fixture lives under tmp_path. ``load_resolved_raw`` is monkeypatched with an in-memory raw
config and ``dispatch`` is a recorder, so the script never imports the solver stack or starts a
process. A session-wide autouse fixture raises on any subprocess entry point. The real gate receipts
and the real runs tree are not used by these tests.
"""
from __future__ import annotations

import hashlib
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


resume = _load("campaign_resume", "resume_latest.py")
sys.path[:] = _SAVED_PATH  # do not leave the evidence directory shadowing later tests


@pytest.fixture(autouse=True)
def _forbid_subprocess(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("a CPU-only resume test attempted to launch a subprocess")

    for name in ("Popen", "run", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, boom)


@pytest.fixture(autouse=True)
def _real_receipts_untouched():
    before = REAL_RECEIPTS.read_bytes() if REAL_RECEIPTS.is_file() else b""
    yield
    after = REAL_RECEIPTS.read_bytes() if REAL_RECEIPTS.is_file() else b""
    assert after == before, "a test modified the historical gate_receipts.jsonl"


@pytest.fixture(autouse=True)
def dispatch_calls(monkeypatch):
    calls: list[list[str]] = []

    def fake(cmd):
        calls.append(list(cmd))
        return 0

    monkeypatch.setattr(resume, "dispatch", fake)
    return calls


@pytest.fixture
def set_expected(monkeypatch):
    def _set(raw: dict):
        monkeypatch.setattr(resume, "load_resolved_raw",
                            lambda path: json.loads(json.dumps(raw)))
    return _set


def _brief(name: str = "fixture_brief") -> dict:
    return {"name": name, "objective": {"version": 11}, "source": {"cap": "auto"}}


def _raw(*, fitness: str = "home_w1_v1", seed: int = 912211, algorithm: str = "cma",
         brief: dict | None = None, infeasible: str = "resample_strict",
         error_policy: str = "retry_same_then_stop", budget_counts: str = "valid",
         name: str = "fixture") -> dict:
    return {
        "name": name,
        "brief": brief or _brief(),
        "search": {"algorithm": algorithm, "seed": seed, "fitness": fitness,
                   "budget_counts": budget_counts, "infeasible_penalty": infeasible,
                   "error_policy": error_policy, "budget": 100, "max_attempts": 230},
        "objective": {"version": 11},
        "mesh": {"dof_cap_screen": 24000, "dof_cap_verify": 8900},
        "grid": {"screen_extra_hz": [250], "verify_points_per_octave": 6},
        "solve": {"backend": "beat_cuda", "angle_count": 73, "balloon": True,
                  "balloon_points_screen": 1024, "balloon_points_verify": 1024,
                  "distance_m": 10.0, "cuda_fused": True},
    }


def _terms(objective: float = 1.0) -> dict:
    return {"fitness_id": "home_w1_v1", "w1_status": "valid", "w1_h_status": "valid",
            "w1_v_status": "valid", "w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0,
            "w1_h_rms_deg": 2.0, "w1_v_rms_deg": 2.5, "w1_worst_rms_deg": 2.5,
            "w1_sym_rms_deg": math.sqrt((4.0 + 6.25) / 2.0), "fit_A1": objective,
            "fit_raw": objective, "fit_saturated": False, "J_v11": 3.0}


def _row(n: int, design_hash: str, *, objective: float = 1.0, cached: bool = False,
         ok: bool = True, size: bool = True) -> dict:
    row = {"n": n, "mode": "screen", "design_hash": design_hash, "objective": objective,
           "objective_version": 11, "ok": ok, "error": "", "cached": cached,
           "backend": "beat_cuda", "terms": _terms(objective) if ok else {}}
    if size:
        row["size_feasibility"] = {"width_mm": 400.0, "candidate_fit": "inside",
                                   "surface_identity": {"design_hash": design_hash}}
    return row


def _strict_state(raw: dict, *, generation: int = 1, told: int = 4, popsize: int = 4,
                  valid: int | None = None, draws: int | None = None,
                  pending: dict | None = None, caps_budget: int = 80,
                  identity: dict | None = None) -> dict:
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
        "seed": {"design_hash": "dh0", "objective": 1.0},
        "rng": {},
    }


def _provenance(raw: dict, *, schema: str | None = None, value: str | None = None,
                config_sha: str | None = None) -> dict:
    return {"schema": "hornfab-run-provenance-v1", "starts": [{
        "event": "start", "utc": "2026-12-11T00:00:00Z",
        "config_sha": config_sha or selection.config_sha(raw),
        "brief_content_hash": value, "brief_content_hash_schema": schema,
        "brief_source_sha256": None,
    }]}


def _write_run(tmp_path: Path, run_id: str, *, raw: dict | None = None,
               rows: list[dict] | None = None, status: str = "running",
               strict: dict | None = None, provenance: dict | None = None,
               config_sha_override: str | None = None) -> Path:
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
    lines = []
    for row in rows or []:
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
    path = tmp_path / "runs" / "nights" / night / "summary.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def _summary_row(job: str, run_dir: Path, *, exit_code: int = 0) -> dict:
    return {"id": job, "exit_code": exit_code, "run_dir": str(run_dir), "evals_ndjson": 0,
            "stop_reason": "ok"}


def _last_line(capsys) -> dict:
    out = capsys.readouterr().out.strip().splitlines()
    return json.loads(out[-1])


def _tree_hashes(root: Path) -> dict[str, str]:
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


def _strict_fixture(tmp_path: Path, *, caps_budget: int = 80, pending: dict | None = None,
                    identity: dict | None = None, status: str = "running") -> tuple[Path, dict]:
    raw = _raw()
    rows = [_row(i, f"dh{i}") for i in range(5)]
    strict = _strict_state(raw, generation=1, told=4, caps_budget=caps_budget,
                           pending=pending, identity=identity)
    run = _write_run(tmp_path, "20261211T000000Z-screen-res001", raw=raw, rows=rows,
                     strict=strict, status=status)
    return run, raw


def test_check_run_id_resolves_without_dispatch(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    set_expected(raw)
    rc = resume.main(["--run-id", run.name, "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    assert dispatch_calls == []
    decision = _last_line(capsys)
    assert decision["decision"] == "resume"
    assert decision["dispatch"] is False
    assert decision["check"] is True
    assert decision["run_id"] == run.name
    assert decision["run_json_status"] == "running"  # recorded, not an authority
    assert decision["budget"]["semantics"] == "strict-cumulative"
    assert decision["budget"]["dispatch_budget"] == 160
    assert decision["budget"]["used"] == 4
    assert decision["checkpoint"]["coherent"] is True


def test_legacy_name_only_refuses(tmp_path, dispatch_calls, capsys):
    rc = resume.main(["n420_d5f6_fit", "160"])
    assert rc == 2
    assert dispatch_calls == []
    decision = _last_line(capsys)
    assert decision["decision"] == "refuse"
    assert any("name-only selection was removed" in r for r in decision["reasons"])


def test_summary_job_resolves(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    set_expected(raw)
    _write_summary(tmp_path, "p0", [_summary_row("job", run)])
    rc = resume.main(["--summary", "p0", "--job", "job", "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    assert dispatch_calls == []
    assert _last_line(capsys)["selector"] == "summary"


def test_duplicate_run_identity_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    other = _write_run(tmp_path, "20261211T000000Z-screen-res002", raw=raw,
                       rows=[_row(i, f"dh{i}") for i in range(5)],
                       strict=_strict_state(raw))
    for path in (run, other):
        meta = json.loads((path / "run.json").read_text(encoding="utf-8"))
        meta["run_id"] = "duplicate-id"
        (path / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    set_expected(raw)
    rc = resume.main(["--run-id", "duplicate-id", "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert dispatch_calls == []
    assert any("ambiguous run id" in r for r in _last_line(capsys)["reasons"])


def test_missing_strict_checkpoint_with_history_refuses(tmp_path, set_expected, dispatch_calls,
                                                        capsys):
    raw = _raw()
    run = _write_run(tmp_path, "20261211T000000Z-screen-res003", raw=raw,
                     rows=[_row(0, "dh0"), _row(1, "dh1")])
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("no cma/strict_state.json" in r for r in _last_line(capsys)["reasons"])


def test_pending_generation_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path, pending={"generation": 1, "slot": 0, "evaluated": 2})
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("incomplete generation" in r for r in _last_line(capsys)["reasons"])


def test_config_sha_mismatch_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw()
    strict = _strict_state(raw)
    run = _write_run(tmp_path, "20261211T000000Z-screen-res004", raw=raw,
                     rows=[_row(i, f"dh{i}") for i in range(5)], strict=strict,
                     config_sha_override="deadbeefdead")
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("config_sha" in r for r in _last_line(capsys)["reasons"])


def test_seed_mismatch_in_checkpoint_identity_refuses(tmp_path, set_expected, dispatch_calls,
                                                      capsys):
    raw = _raw()
    identity = selection.strict_expected_identity(raw)
    identity["cma_seed"] = 123456
    run, _ = _strict_fixture(tmp_path, identity=identity)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("cma_seed" in r for r in _last_line(capsys)["reasons"])


def test_fitness_mismatch_against_expected_config_refuses(tmp_path, set_expected, dispatch_calls,
                                                          capsys):
    run, raw = _strict_fixture(tmp_path)
    changed = json.loads(json.dumps(raw))
    changed["search"]["fitness"] = ""
    set_expected(changed)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    reasons = _last_line(capsys)["reasons"]
    assert any("fitness" in r for r in reasons)
    assert any("config_sha" in r for r in reasons)


def test_pre_d15_provenance_bare_hash_is_recorded_not_compared(tmp_path, set_expected,
                                                              dispatch_calls, capsys):
    raw = _raw()
    provenance = _provenance(raw, schema=None, value="0ld-fallback-value")
    run = _write_run(tmp_path, "20261211T000000Z-screen-res009", raw=raw,
                     rows=[_row(i, f"dh{i}") for i in range(5)],
                     strict=_strict_state(raw), provenance=provenance)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    decision = _last_line(capsys)
    audit = decision["identity"]["provenance_brief"]
    assert audit["compared"] is False
    assert audit["legacy_ignored_count"] == 1
    assert audit["legacy_values"] == ["0ld-fallback-value"]
    assert audit["field_used"].startswith("recomputed canonical resolved brief")


def test_post_d15_provenance_wrong_hash_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw()
    provenance = _provenance(raw, schema=selection.BRIEF_CONTENT_SCHEMA, value="deadbeef")
    run = _write_run(tmp_path, "20261211T000000Z-screen-res005", raw=raw,
                     rows=[_row(i, f"dh{i}") for i in range(5)],
                     strict=_strict_state(raw), provenance=provenance)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("brief-content-v1" in r for r in _last_line(capsys)["reasons"])


def test_post_d15_provenance_correct_hash_admits(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw()
    canonical = selection.brief_content_hash(raw["brief"])[0]
    provenance = _provenance(raw, schema=selection.BRIEF_CONTENT_SCHEMA, value=canonical)
    run = _write_run(tmp_path, "20261211T000000Z-screen-res006", raw=raw,
                     rows=[_row(i, f"dh{i}") for i in range(5)],
                     strict=_strict_state(raw), provenance=provenance)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    assert _last_line(capsys)["identity"]["provenance_brief"]["compared"] is True


def test_strict_cap_reached_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path, caps_budget=4)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "4", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("already reached" in r for r in _last_line(capsys)["reasons"])


def test_strict_cap_shrink_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path, caps_budget=80)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "70", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("shrink" in r for r in _last_line(capsys)["reasons"])


def test_strict_extension_dispatches_cumulative_budget(tmp_path, set_expected, dispatch_calls,
                                                       capsys):
    run, raw = _strict_fixture(tmp_path)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    assert len(dispatch_calls) == 1
    cmd = dispatch_calls[0]
    assert "--resume" in cmd
    assert cmd[cmd.index("--budget") + 1] == "160"  # cumulative, not 160-new
    assert cmd[cmd.index("--mode") + 1] == "screen"


def test_plain_resume_uses_remaining_budget(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw(fitness="", infeasible="flat", error_policy="legacy", budget_counts="new")
    rows = [_row(i, f"dh{i}") for i in range(20)]
    run = _write_run(tmp_path, "20261211T000000Z-screen-res007", raw=raw, rows=rows)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "50",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    cmd = dispatch_calls[0]
    assert cmd[cmd.index("--budget") + 1] == "30"  # 50 cumulative - 20 non-cached
    decision = _last_line(capsys)
    assert decision["budget"]["semantics"] == "plain-remaining"


def test_plain_cap_reached_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw(fitness="", infeasible="flat", error_policy="legacy", budget_counts="new")
    rows = [_row(i, f"dh{i}") for i in range(20)]
    run = _write_run(tmp_path, "20261211T000000Z-screen-res008", raw=raw, rows=rows)
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "20", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("plain cumulative budget already reached" in r
               for r in _last_line(capsys)["reasons"])


def test_check_is_read_only(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    set_expected(raw)
    before = _tree_hashes(run)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 0
    assert dispatch_calls == []
    assert _tree_hashes(run) == before


def test_missing_ndjson_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    (run / "search.ndjson").unlink()
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("search.ndjson" in r for r in _last_line(capsys)["reasons"])


def test_ok_row_missing_objective_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    raw = _raw()
    rows = [_row(i, f"dh{i}") for i in range(4)]
    broken = _row(4, "dh4")
    broken["objective"] = None
    rows.append(broken)
    run = _write_run(tmp_path, "20261211T000000Z-screen-res010", raw=raw, rows=rows,
                     strict=_strict_state(raw))
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("lack a usable design/objective" in r for r in _last_line(capsys)["reasons"])


def test_expected_config_snapshot_mismatch_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    other = json.loads(json.dumps(raw))
    other["search"]["seed"] = 999999
    snapshot = tmp_path / "other.yaml"
    snapshot.write_text(yaml.safe_dump(other), encoding="utf-8")
    set_expected(other)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--expect-config", str(snapshot),
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("config_sha" in r for r in _last_line(capsys)["reasons"])


def test_run_id_dir_name_mismatch_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    meta["run_id"] = "different-id"
    (run / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    set_expected(raw)
    rc = resume.main(["--run", str(run), "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("run dir name" in r for r in _last_line(capsys)["reasons"])


def test_duplicate_summary_job_refuses(tmp_path, set_expected, dispatch_calls, capsys):
    run, raw = _strict_fixture(tmp_path)
    _write_summary(tmp_path, "p0", [_summary_row("job", run), _summary_row("job", run)])
    set_expected(raw)
    rc = resume.main(["--summary", "p0", "--job", "job", "--budget", "160", "--check",
                      "--runs-root", str(tmp_path / "runs")])
    assert rc == 2
    assert any("duplicate summary id" in r for r in _last_line(capsys)["reasons"])
