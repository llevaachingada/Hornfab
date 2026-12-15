"""HF band audit CLI (WP-2, HF18K §4.2/§4.5/§5.2).

Runs the frequency-specific HF band meshes/solves defined by an ``hf_profiles`` draft, reads the
legacy ≤ 8 kHz response from the source run (never re-solving it), and writes per-band
responses, the resolved config, ``hf_report.json`` (when the WP-1 report module is available)
and one ``RESULT`` JSON line per design under ``--out`` only.

Inputs (exactly one of ``--run`` / ``--cohort``)::

    # one run, named designs
    python tools/hf/hf_band_audit.py --run <run dir> --designs 04d3561b8b20,099892745abd \\
        --profile ext --epw-a 6 --epw-b 6 --out <out>

    # cohort file: {"schema": "hf18k_cohort_v1",
    #               "designs": [{"label": "M1", "design_hash": "...",
    #                            "source_run": "<path relative to --runs-root>"}]}
    python tools/hf/hf_band_audit.py --cohort cohort.json --profile ext --epw-a 6 --epw-b 6 \\
        --out <out>

``--fidelity {ext,audit,rough_full}`` selects the profile family; ``--profile {ext,audit}`` is
the explicit form (``rough_full`` re-meshes the low band at ``--epw-low``).  Validation subsets:
``--bands A,B`` and ``--freqs F1,F2``.  ``--dry-run`` builds the band meshes and applies the DOF
guard only (no solver); it is the E0 sizing path.

Every non-dry-run ``beat_cuda`` job takes the canonical GPU lock through
``tools/hf/research_env.gpu_job`` (refuses unless ``HORNLAB_GPU_LOCK=refuse``) and writes
provenance under ``--out``.  A ``bempp_cpu`` job does not take the GPU lock but is still one
CPU solve on a quiet machine (WP-6X).  One GPU job at a time applies machine-wide.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
TOOLS_HF = Path(__file__).resolve().parent
if str(TOOLS_HF) not in sys.path:
    sys.path.insert(0, str(TOOLS_HF))
TOOLS_ANALYSIS = REPO_ROOT / "tools" / "analysis"
if str(TOOLS_ANALYSIS) not in sys.path:
    sys.path.insert(0, str(TOOLS_ANALYSIS))

import research_env  # noqa: E402  (A0 module, read-only here)

from hornlab_search import config as config_mod  # noqa: E402
from hornlab_search.config import load_config  # noqa: E402
from hornlab_search.search import hf_extension  # noqa: E402
from hornlab_search.search.evaluate import make_context, read_ndjson  # noqa: E402
from hornlab_search.solve import cache as solve_cache  # noqa: E402
from hornlab_search.types import BackendUnavailableError, Design, Response  # noqa: E402

TOOL = "hf_band_audit"
RESULT_SCHEMA = "hf_band_audit_result_v1"
COHORT_SCHEMA = "hf18k_cohort_v1"
#: Plan §4.2: the rough full-band fidelity re-meshes everything at or below this top on
#: ``--epw-low``; bands above it are the HF ext bands.  A naming rule, not a new threshold.
ROUGH_LEGACY_TOP_HZ = 8000.0
#: Plan §4.2: band A's bottom point is also the legacy seam (A@8000 vs legacy_screen@8000).
LEGACY_SEAM_HZ = 8000.0


@dataclass
class DesignJob:
    label: str
    design: Design
    run_dir: Path
    source: str
    #: Cohort-only exception (M4): a config outside the run dir.  ``None`` means the normal
    #: ``<run_dir>/config.yaml``.  A run dir without config.yaml is refused for ``--run``.
    config_path: Path | None = None
    #: Cohort-only exception (M4): the brief path to pass as ``load_config(brief=...)`` when the
    #: archived config's own ``brief_file`` is stale.  ``None`` keeps the config's own resolution.
    brief_path: Path | None = None

    def resolved_config_path(self) -> Path:
        return self.config_path or (self.run_dir / "config.yaml")


# ------------------------------------------------------------------ resolution


def _objective_key(row: dict) -> float:
    value = row.get("objective")
    return float(value) if value is not None else float("inf")


def resolve_design(run_dir: Path, design_hash: str) -> Design:
    """Rebuild a saved design exactly as ``cli.py::_verify_body`` does (``Design(family, params)``).

    The row comes from ``search.ndjson`` (the lowest-objective ok row for the hash), with the
    run's ``designs/<hash>/design.json`` as fallback.  The recomputed hash is asserted: a
    reconstruction that changes the identity is refused rather than silently solved.
    """
    run_dir = Path(run_dir)
    # The config check lives on the DesignJob (config_path exception for M4); the design row
    # itself only needs search.ndjson/designs.
    rows = read_ndjson(run_dir / "search.ndjson") if (run_dir / "search.ndjson").is_file() else []
    cand = [r for r in rows if str(r.get("design_hash") or "") == str(design_hash)]
    ok = [r for r in cand if r.get("ok") and isinstance(r.get("params"), dict) and r.get("family")]
    row = min(ok, key=_objective_key) if ok else (cand[0] if cand else None)
    design = None
    if row is not None:
        design = Design(str(row["family"]), dict(row["params"]))
    else:
        path = run_dir / "designs" / str(design_hash) / "design.json"
        if not path.is_file():
            raise hf_extension.HfBandError(
                f"design {design_hash} has no ok search.ndjson row and no {path}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        design = Design(str(raw["family"]), dict(raw["params"]))
    if design.hash() != str(design_hash):
        raise hf_extension.HfBandError(
            f"design reconstruction for {design_hash} hashes to {design.hash()}; refusing to "
            "solve a different geometric identity")
    return design


def _under_runs_root(raw: str, runs_root: Path, what: str) -> Path:
    """Resolve a cohort path (relative to --runs-root, or absolute under it); refuse escapes."""
    runs_root = Path(runs_root).resolve()
    path = Path(raw)
    resolved = path.resolve() if path.is_absolute() else (runs_root / path).resolve()
    try:
        resolved.relative_to(runs_root)
    except ValueError:
        raise hf_extension.HfBandError(
            f"cohort {what} {raw!r} resolves to {resolved}, outside --runs-root "
            f"{runs_root}") from None
    return resolved


def _source_run_dir(source_run: str, runs_root: Path) -> Path:
    return _under_runs_root(source_run, runs_root, "source_run")


def load_cohort(path: Path, runs_root: Path) -> list[DesignJob]:
    """Read ``{"schema": "hf18k_cohort_v1", "designs": [...]}``; unknown extra keys are ignored."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise hf_extension.HfBandError(f"{path}: cohort must be a JSON object")
    schema = data.get("schema")
    if schema is not None and str(schema) != COHORT_SCHEMA:
        raise hf_extension.HfBandError(
            f"{path}: cohort schema {schema!r} is not {COHORT_SCHEMA!r}")
    designs = data.get("designs")
    if not isinstance(designs, list) or not designs:
        raise hf_extension.HfBandError(f"{path}: cohort.designs must be a non-empty list")
    jobs: list[DesignJob] = []
    seen: set[str] = set()
    duplicates: list[str] = []
    for i, item in enumerate(designs):
        if not isinstance(item, dict):
            raise hf_extension.HfBandError(f"{path}: designs[{i}] must be an object")
        design_hash = str(item.get("design_hash") or "").strip()
        source_run = str(item.get("source_run") or "").strip()
        if not design_hash:
            raise hf_extension.HfBandError(f"{path}: designs[{i}] has no design_hash")
        if not source_run:
            raise hf_extension.HfBandError(
                f"{path}: designs[{i}] ({design_hash}) has no source_run")
        label = str(item.get("label") or design_hash)
        if design_hash in seen:
            duplicates.append(design_hash)
            continue
        seen.add(design_hash)
        run_dir = _source_run_dir(source_run, runs_root)
        raw_config = item.get("config_path")
        config_path = None
        if raw_config is not None and str(raw_config).strip():
            config_path = _under_runs_root(str(raw_config).strip(), runs_root, "config_path")
            if not config_path.is_file():
                raise hf_extension.HfBandError(
                    f"{path}: designs[{i}] ({design_hash}) config_path "
                    f"{raw_config!r} does not exist")
        elif not (run_dir / "config.yaml").is_file():
            raise hf_extension.HfBandError(
                f"{path}: designs[{i}] ({design_hash}) has no <run_dir>/config.yaml and no "
                "config_path")
        raw_brief = item.get("brief_path")
        brief_path = None
        if raw_brief is not None and str(raw_brief).strip():
            brief_path = _under_runs_root(str(raw_brief).strip(), runs_root, "brief_path")
            if not brief_path.is_file():
                raise hf_extension.HfBandError(
                    f"{path}: designs[{i}] ({design_hash}) brief_path {raw_brief!r} does not exist")
        design = resolve_design(run_dir, design_hash)
        jobs.append(DesignJob(label=label, design=design, run_dir=run_dir, source=source_run,
                              config_path=config_path, brief_path=brief_path))
    if duplicates:
        print(f"hf_band_audit: cohort duplicates dropped (deduped by design hash): "
              f"{sorted(set(duplicates))}", flush=True)
    if not jobs:
        raise hf_extension.HfBandError(f"{path}: no usable design entries")
    return jobs


def load_run_designs(run_dir: Path, designs: str) -> list[DesignJob]:
    run_dir = Path(run_dir).resolve()
    if not (run_dir / "config.yaml").is_file():
        raise hf_extension.HfBandError(
            f"{run_dir} has no config.yaml; a --run job has no config_path exception")
    hashes = [h.strip() for h in str(designs).split(",") if h.strip()]
    if not hashes:
        raise hf_extension.HfBandError("--designs is empty")
    jobs: list[DesignJob] = []
    seen: set[str] = set()
    for h in hashes:
        if h in seen:
            continue
        seen.add(h)
        jobs.append(DesignJob(label=h, design=resolve_design(run_dir, h), run_dir=run_dir,
                              source=str(run_dir)))
    return jobs


# ------------------------------------------------------------------ run metadata / legacy


def run_mode(run_dir: Path) -> str:
    """The run's recorded mode (``run.json``); ``screen`` when the metadata is absent."""
    path = Path(run_dir) / "run.json"
    mode = "screen"
    if path.is_file():
        try:
            mode = str(json.loads(path.read_text(encoding="utf-8")).get("mode") or "screen")
        except (OSError, ValueError):
            mode = "screen"
    if mode not in config_mod.MODES:
        raise hf_extension.HfBandError(
            f"{run_dir / 'run.json'} mode {mode!r} is not one of {list(config_mod.MODES)}")
    return mode


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_legacy_response(run_dir: Path, design_hash: str, fidelity: str) -> tuple[Response | None, dict]:
    """Read the source run's stored legacy response; never solves it.

    ``rough_full`` re-meshes the low band, so there is no legacy read (``not_applicable``).
    """
    info: dict = {"status": "missing", "path": None}
    if fidelity == "rough_full":
        info = {"status": "not_applicable",
                "reason": "rough_full re-meshes the low band; there is no legacy read"}
        return None, info
    path = Path(run_dir) / "designs" / str(design_hash) / "response.npz"
    if not path.is_file():
        info["reason"] = f"no stored response at {path}"
        return None, info
    try:
        resp = solve_cache.load_response(path)
    except Exception as exc:  # noqa: BLE001 - a corrupt stored response is a typed status
        info.update({"status": "unreadable", "path": str(path),
                     "reason": f"{type(exc).__name__}: {exc}"})
        return None, info
    info = {
        "status": "loaded",
        "path": str(path),
        "sha256": _sha256_file(path),
        "backend": resp.backend,
        "n_dof": resp.n_dof,
        "freqs_hz": [float(f) for f in resp.freqs_hz],
    }
    return resp, info


# ------------------------------------------------------------------ reporting


def _mesh_fidelity_report(band_dir: Path, plan) -> dict:
    """WP-2 requires the existing ``tools/analysis/mesh_fidelity.py`` report, not a new audit."""
    import mesh_fidelity  # path inserted above

    report = mesh_fidelity.build_report(band_dir, fmax=float(plan.f_max_hz), epw=float(plan.epw))
    path = Path(band_dir) / "mesh_fidelity.json"
    path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return report


def _low_stack(result: dict) -> Response | None:
    """rough_full: the bands at/under 8 kHz are the legacy-like low-band response."""
    low = []
    by_name = result.get("responses") or {}
    for plan in result.get("plans") or []:
        resp = by_name.get(plan.name)
        if resp is not None and float(plan.f_max_hz) <= ROUGH_LEGACY_TOP_HZ:
            low.append(resp)
    return hf_extension.stack_responses(low)


def _hf_response_mapping(result: dict, profile) -> dict:
    """``{profile_band_name: Response}`` for the HF (>= 8 kHz) literal bands.

    A mapping gives ``hf_report.compute`` each band's own DOF/time provenance; a single stacked
    response would make those unavailable.  The profile module's ``hf_bands`` is the authority;
    a duck-typed profile falls back to every plan whose f_max is above 8 kHz.
    """
    try:
        from hornlab_search.search.hf_profiles import hf_bands

        names = [band.name for band in hf_bands(profile)]
    except Exception:  # noqa: BLE001 - duck-typed profile (tests / pre-WP-1 callers)
        names = [plan.name for plan in result.get("plans") or []
                 if float(plan.f_max_hz) > ROUGH_LEGACY_TOP_HZ]
    by_name = result.get("responses") or {}
    return {name: by_name[name] for name in names if name in by_name}


def compute_hf_report(legacy: Response | None, result: dict, profile, fidelity: str,
                      *, throat_radius_m: float | None = None) -> dict:
    """Call the WP-1 ``hf_report.compute(legacy_resp, hf_resp, profile)``; typed when unavailable."""
    try:
        from hornlab_search.metrics import hf_report
    except ImportError as exc:
        return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                "reason": f"hornlab_search.metrics.hf_report is not importable: {exc}"}
    legacy_resp = _low_stack(result) if fidelity == "rough_full" else legacy
    hf_resp = _hf_response_mapping(result, profile)
    if legacy_resp is None:
        return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                "reason": "no legacy-like response for the low-band W1 mean"}
    if not hf_resp:
        return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                "reason": "no HF band response (every HF band failed/refused)"}
    try:
        report = hf_report.compute(legacy_resp, hf_resp, profile,
                                   throat_radius_m=throat_radius_m)
    except TypeError:
        # Older/other interface without the throat_radius_m keyword: retry without it rather
        # than lose the report; the missing cut-on fraction stays typed inside the report.
        try:
            report = hf_report.compute(legacy_resp, hf_resp, profile)
        except Exception as exc:  # noqa: BLE001
            return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                    "reason": f"{type(exc).__name__}: {exc}"}
    except Exception as exc:  # noqa: BLE001 - the report is typed, never a silent zero
        return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                "reason": f"{type(exc).__name__}: {exc}"}
    if not isinstance(report, dict):
        return {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                "reason": f"hf_report.compute returned {type(report).__name__}, not a dict"}
    return report


def legacy_seam(legacy: Response | None, result: dict) -> dict:
    """Plan §4.2: A@8000 vs ``legacy_screen``@8000 when that point is present.

    The comparison is the same frozen ``seam_delta`` used for band-to-band seams.  A legacy
    grid without 8000.0 Hz (or a dry run with no band response) is ``not_assessable``, never a
    silent zero.
    """
    if legacy is None:
        return {"status": hf_extension.SEAM_NOT_ASSESSABLE, "freq_hz": LEGACY_SEAM_HZ,
                "reason": "legacy response not loaded"}
    li = hf_extension.index_of(legacy, LEGACY_SEAM_HZ)
    if li is None:
        return {"status": hf_extension.SEAM_NOT_ASSESSABLE, "freq_hz": LEGACY_SEAM_HZ,
                "reason": f"legacy grid has no {LEGACY_SEAM_HZ:g} Hz sample"}
    for name in result.get("band_order") or []:
        resp = (result.get("responses") or {}).get(name)
        if resp is None:
            continue
        ui = hf_extension.index_of(resp, LEGACY_SEAM_HZ)
        if ui is None:
            continue
        seam = hf_extension.seam_delta(legacy, li, resp, ui)
        seam.update({"ref": "legacy_screen", "band": name})
        return seam
    return {"status": hf_extension.SEAM_NOT_ASSESSABLE, "freq_hz": LEGACY_SEAM_HZ,
            "reason": "no HF band response carries 8000.0 Hz"}


def _compose_status(solve_status: str, report: dict, legacy_check: dict) -> str:
    """Solve status first; an assessable seam failure or a report plane status can promote.

    The report is report-only, so only its two "measured but failed" statuses can raise the
    design status; ``hf_not_evaluated`` from a missing report does not (it stays a separate
    ``hf_report_status`` field).
    """
    if solve_status != hf_extension.HF_STATUS_OK:
        return solve_status
    if str(legacy_check.get("status")) == hf_extension.SEAM_FAIL:
        return hf_extension.HF_STATUS_SEAM_FAIL
    report_status = str(report.get("status"))
    if report_status in (hf_extension.HF_STATUS_SEAM_FAIL,
                         hf_extension.HF_STATUS_PLANE_UNMEASURED):
        return report_status
    return solve_status


# ------------------------------------------------------------------ per-design run


def run_design(job: DesignJob, args, profile, fidelity: str, backend=None,
               started_utc: str | None = None) -> dict:
    t0 = time.perf_counter()
    # ``brief=`` overrides the config's own brief_file resolution; this is the archived-M4
    # exception where the config's internal brief_file is a stale absolute path.
    cfg = load_config(job.resolved_config_path(), brief=job.brief_path, backend=args.backend)
    mode = run_mode(job.run_dir)
    out_dir = Path(args.out)
    design_dir = out_dir / job.design.hash()
    design_dir.mkdir(parents=True, exist_ok=True)
    cli_obs = {}
    if args.angle_count is not None:
        cli_obs["angle_count"] = int(args.angle_count)
    if args.balloon_points is not None:
        cli_obs["balloon_points"] = int(args.balloon_points)
    legacy, legacy_info = read_legacy_response(job.run_dir, job.design.hash(), fidelity)
    ctx = make_context(cfg, None, cache_dir=args.cache_dir)

    if args.dry_run:
        plan = hf_extension.plan_hf_bands(
            job.design, cfg, mode, design_dir, profile, ctx=ctx,
            bands=_csv(args.bands), freqs_hz=_float_csv(args.freqs),
            observation_overrides=cli_obs)
        band_rows = []
        for bp in plan["bands"]:
            row = {
                "band": bp.name, "status": bp.status, "guard": bp.guard, "error": bp.error,
                "freqs_hz": [float(f) for f in bp.freqs_hz], "f_max_hz": float(bp.f_max_hz),
                "epw": float(bp.epw), "n_dof": bp.n_dof, "n_triangles": bp.n_triangles,
                "max_triangles": int(bp.mesh_spec.max_triangles),
                "n_dof_source": bp.n_dof_source, "mesh_seconds": float(bp.mesh_seconds),
                "res_mm": dict(bp.res_mm),
                "mesh_path": None if bp.mesh is None else str(Path(bp.mesh.path).resolve()),
            }
            if bp.mesh is not None:
                try:
                    report = _mesh_fidelity_report(bp.bdir, bp)
                except Exception as exc:  # noqa: BLE001 - report is diagnostic, typed below
                    report = {"mesh_fidelity_status": "not_assessed",
                              "status_reason": f"{type(exc).__name__}: {exc}"}
                row["mesh_fidelity_status"] = report.get("mesh_fidelity_status")
                row["mesh_fidelity_reason"] = report.get("status_reason")
                row["h_max_limit_mm"] = report.get("h_max_limit_mm")
            band_rows.append(row)
        result = {
            "schema": "hf_bands_v1", "profile_id": plan["profile_id"],
            "status": plan["status"], "bands": band_rows,
            "band_order": [r["band"] for r in band_rows],
            "seams": {}, "solve_seconds": 0.0, "peak_vram_mb": None,
            "stacked": None, "responses": {}, "plans": plan["bands"],
            "dof_max": plan["dof_max"],
        }
        report = {"status": hf_extension.HF_STATUS_NOT_EVALUATED,
                  "reason": "dry-run: no solver, no hf_report"}
        legacy_check = legacy_seam(legacy, result)
        status = _compose_status(result["status"], report, legacy_check)
    else:
        result = hf_extension.solve_hf_bands(
            job.design, cfg, mode, design_dir, backend, ctx, profile,
            bands=_csv(args.bands), freqs_hz=_float_csv(args.freqs),
            observation_overrides=cli_obs)
        from hornlab_search.search.evaluate import throat_radius_m

        report = compute_hf_report(legacy, result, profile, fidelity,
                                   throat_radius_m=throat_radius_m(job.design))
        legacy_check = legacy_seam(legacy, result)
        status = _compose_status(result["status"], report, legacy_check)
        for name, row in (result.get("bands") or {}).items():
            plan = next((p for p in result.get("plans") or [] if p.name == name), None)
            if plan is not None:
                row["dof_max"] = result.get("dof_max")
            row["status"] = row.get("status", hf_extension.HF_STATUS_NOT_EVALUATED)
        hf_report_path = design_dir / "hf_report.json"
        hf_report_path.write_text(json.dumps(report, indent=1, sort_keys=True, default=str) + "\n",
                                  encoding="utf-8")

    from hornlab_search.search import rundir

    rundir.write_config_snapshot(design_dir, cfg)
    band_payload = _band_payload(result)
    # bands.json keeps the FULL rows (native diagnostics/timings); RESULT stays compact.
    (design_dir / "bands.json").write_text(
        json.dumps(result.get("bands"), indent=1, sort_keys=True, default=str) + "\n",
        encoding="utf-8")
    payload = {
        "schema": RESULT_SCHEMA,
        "tool": TOOL,
        "label": job.label,
        "design_hash": job.design.hash(),
        "family": job.design.family,
        "source_run": job.source,
        "run_dir": str(job.run_dir),
        "config_path": str(job.resolved_config_path()),
        "brief_path": None if job.brief_path is None else str(job.brief_path),
        "fidelity": fidelity,
        "profile_id": result.get("profile_id"),
        "mode": mode,
        "backend": args.backend,
        "dry_run": bool(args.dry_run),
        "status": status,
        "hf_report_status": report.get("status"),
        "hf_report_reason": report.get("reason"),
        "hf_report_path": None if args.dry_run else str(design_dir / "hf_report.json"),
        "bands": band_payload["bands"],
        "seams": result.get("seams") or {},
        "legacy_seam": legacy_check,
        "legacy_response": legacy_info,
        "observation_overrides": result.get("observation_overrides"),
        "solve_seconds": float(result.get("solve_seconds") or 0.0),
        "peak_vram_mb": result.get("peak_vram_mb"),
        "out_dir": str(design_dir),
        "wall_seconds": time.perf_counter() - t0,
        "started_utc": started_utc,
    }
    (design_dir / "result.json").write_text(
        json.dumps(payload, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    return payload


_BAND_LINE_KEYS = (
    "band", "status", "guard", "error", "freqs_hz", "f_max_hz", "epw", "n_dof",
    "n_triangles", "max_triangles", "n_dof_source", "mesh_seconds", "from_disk",
    "solve_seconds", "peak_vram_mb", "cache_key", "mesh_path", "response_path",
    "response_backend", "response_n_dof", "mesh_fidelity_status", "mesh_fidelity_reason",
    "h_max_limit_mm",
)


def _band_payload(result: dict) -> dict:
    """Compact per-band rows for RESULT.jsonl/bands.json (full diagnostics stay in band_meta)."""
    raw = result.get("bands")
    rows: dict[str, dict] = {}
    if isinstance(raw, dict):
        rows = {str(k): dict(v or {}) for k, v in raw.items()}
    elif isinstance(raw, list):
        rows = {str(r.get("band")): dict(r) for r in raw if isinstance(r, dict)}
    order = result.get("band_order") or list(rows)
    bands = []
    for name in order:
        row = rows.get(str(name), {"band": name})
        bands.append({k: row.get(k) for k in _BAND_LINE_KEYS if k in row})
    return {"bands": bands}


def _csv(raw) -> list[str] | None:
    if raw is None:
        return None
    items = [x.strip() for x in str(raw).split(",") if x.strip()]
    return items or None


def _float_csv(raw) -> list[float] | None:
    items = _csv(raw)
    if items is None:
        return None
    try:
        return [float(x) for x in items]
    except ValueError:
        raise hf_extension.HfBandError(f"not a comma-separated frequency list: {raw!r}") from None


# ------------------------------------------------------------------ backend / main


def _backend_for(args, *, cuda_fused: bool = False):
    """Backend factory kept as a module function so offline tests can inject a fake.

    ``cuda_fused`` must mirror ``cfg.solve.cuda_fused``: ``BeatBackend`` exports
    ``HORNLAB_BEAT_FUSED_BM_CUDA`` before it warms the Julia host, and a host warmed on the
    four-operator path is silently adopted later (the fused-path sanity check then refuses it).
    """
    from hornlab_search.solve.base import get_backend

    kwargs = {"timeout_s": args.timeout_s}
    if args.backend == "beat_cuda":
        kwargs["cuda_fused"] = bool(cuda_fused)
    return get_backend(args.backend, **kwargs)


def _profile_kind(args) -> str:
    if args.fidelity and args.profile and args.fidelity != args.profile:
        if not (args.fidelity == "rough_full" and args.profile == "ext"):
            raise hf_extension.HfBandError(
                f"--fidelity {args.fidelity} contradicts --profile {args.profile}")
    return args.fidelity or args.profile or "ext"


def _fidelity_label(kind: str) -> str:
    return {"ext": "hf_ext", "audit": "hf_audit", "rough_full": "rough_full"}[kind]


def _validate_args(args) -> None:
    if bool(args.run) == bool(args.cohort):
        raise hf_extension.HfBandError("give exactly one of --run or --cohort")
    if args.run and not args.designs:
        raise hf_extension.HfBandError("--run needs --designs H1,H2")
    if not args.out:
        raise hf_extension.HfBandError("--out is required")
    for name, value in (("--epw-a", args.epw_a), ("--epw-b", args.epw_b),
                        ("--epw-ref", args.epw_ref), ("--epw-low", args.epw_low)):
        if value is not None and not (math.isfinite(float(value)) and float(value) > 0.0):
            raise hf_extension.HfBandError(f"{name} must be positive finite, got {value!r}")
    if args.angle_count is not None:
        if int(args.angle_count) < 3 or int(args.angle_count) % 2 == 0:
            raise hf_extension.HfBandError(
                f"--angle-count must be an odd integer >= 3, got {args.angle_count!r}")
    if args.balloon_points is not None and int(args.balloon_points) < 0:
        raise hf_extension.HfBandError(
            f"--balloon-points must be >= 0, got {args.balloon_points!r}")
    if args.timeout_s is not None and float(args.timeout_s) <= 0.0:
        raise hf_extension.HfBandError("--timeout-s must be positive")
    args.runs_root = str(Path(args.runs_root).resolve())
    args.cache_dir = str(Path(args.cache_dir).resolve())


class _EnvRefusal(RuntimeError):
    """The GPU-lock policy refused to start (a clean environment refusal, not a solve error)."""


def _enter_gpu_lock(stack, args, cmd) -> None:
    """Acquire the canonical lock through the A0 guard, turning its refusal into a typed error.

    Only the ENTRY is wrapped: a RuntimeError from a solve inside the lock still propagates as
    a solve failure and is never mislabelled as a policy refusal.
    """
    try:
        stack.enter_context(research_env.gpu_job(cmd, runs_root=Path(args.runs_root)))
    except RuntimeError as exc:
        raise _EnvRefusal(str(exc)) from exc


def _run(args) -> int:
    _validate_args(args)
    kind = _profile_kind(args)
    fidelity = _fidelity_label(kind)
    profile = hf_extension.load_profile(
        kind, epw_a=args.epw_a, epw_b=args.epw_b, epw_ref=args.epw_ref,
        epw_low=args.epw_low)
    jobs = (load_cohort(Path(args.cohort), Path(args.runs_root))
            if args.cohort else load_run_designs(Path(args.run), args.designs))
    import datetime as _dt

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    started = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    cmd = " ".join([sys.executable, *sys.argv]) if sys.argv else TOOL
    result_path = out / "RESULT.jsonl"
    results: list[dict] = []

    def emit(payload: dict) -> None:
        line = json.dumps(payload, sort_keys=True, default=str)
        with result_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        results.append(payload)
        print(f"RESULT {line}", flush=True)

    def do_work(backend) -> None:
        for job in jobs:
            try:
                payload = run_design(job, args, profile, fidelity, backend=backend,
                                     started_utc=started)
            except (hf_extension.HfBandError, hf_extension.HfProfileUnavailable,
                    BackendUnavailableError):
                raise
            except Exception as exc:  # noqa: BLE001 - one design's failure is a typed row
                payload = {
                    "schema": RESULT_SCHEMA, "tool": TOOL, "label": job.label,
                    "design_hash": job.design.hash(), "source_run": job.source,
                    "fidelity": fidelity, "dry_run": bool(args.dry_run),
                    "status": hf_extension.HF_STATUS_NOT_EVALUATED,
                    "error": f"{type(exc).__name__}: {exc}", "out_dir": str(out),
                    "started_utc": started,
                }
            emit(payload)

    import contextlib

    fused_flags: set[bool] = set()
    if not args.dry_run and args.backend == "beat_cuda":
        for job in jobs:
            cfg = load_config(job.resolved_config_path(), brief=job.brief_path,
                              backend=args.backend)
            fused_flags.add(bool(getattr(cfg.solve, "cuda_fused", False)))
        if len(fused_flags) > 1:
            raise hf_extension.HfBandError(
                "mixed solve.cuda_fused across the cohort; split it into one backend per flag")

    backend = None
    try:
        if not args.dry_run:
            with contextlib.ExitStack() as stack:
                if args.backend == "beat_cuda":
                    _enter_gpu_lock(stack, args, cmd)
                backend = _backend_for(args, cuda_fused=(True in fused_flags))
                _warm(backend)
                do_work(backend)
        else:
            do_work(None)
    finally:
        if backend is not None:
            try:
                backend.release()
            except Exception as exc:  # noqa: BLE001 - release failure is a warning
                print(f"hf_band_audit: backend release warning: {exc}", flush=True)
        try:
            research_env.write_provenance(out, cmd, extra={
                "tool": TOOL, "profile_kind": kind, "fidelity": fidelity,
                "backend": args.backend, "dry_run": bool(args.dry_run),
                "epw_a": args.epw_a, "epw_b": args.epw_b, "epw_ref": args.epw_ref,
                "epw_low": args.epw_low, "bands": args.bands, "freqs": args.freqs,
                "angle_count": args.angle_count, "balloon_points": args.balloon_points,
                "runs_root": args.runs_root, "cache_dir": args.cache_dir,
                "designs": [p.get("design_hash") for p in results],
                "started_utc": started,
            })
        except Exception as exc:  # noqa: BLE001 - provenance failure must not lose results
            print(f"hf_band_audit: provenance warning: {exc}", flush=True)
    bad = {hf_extension.HF_STATUS_MESH_FAILED, hf_extension.HF_STATUS_NOT_EVALUATED}
    if not args.dry_run:
        bad.add(hf_extension.HF_STATUS_SOLVE_FAILED)
    failed = [p for p in results if str(p.get("status")) in bad]
    print(f"hf_band_audit OK: {len(results)} design(s), {len(failed)} failed/missing; "
          f"output {out}", flush=True)
    return 1 if failed else 0


def _warm(backend) -> None:
    from hornlab_search.solve import worker

    worker.warm(backend)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--run", default=None, help="source run directory (with config.yaml)")
    src.add_argument("--cohort", default=None, help="cohort JSON path")
    ap.add_argument("--designs", default=None,
                    help="comma-separated design hashes under --run")
    ap.add_argument("--profile", choices=("ext", "audit"), default=None,
                    help="HF profile family (explicit form; --fidelity is the full form)")
    ap.add_argument("--fidelity", choices=("ext", "audit", "rough_full"), default=None,
                    help="fidelity: ext (legacy + HF ext bands), audit (24 pts/oct), "
                         "rough_full (low band re-meshed at --epw-low + HF ext bands)")
    ap.add_argument("--epw-a", type=float, default=None, help="band A elements per wavelength")
    ap.add_argument("--epw-b", type=float, default=None, help="band B elements per wavelength")
    ap.add_argument("--epw-ref", type=float, default=None, help="audit reference EPW")
    ap.add_argument("--epw-low", type=float, default=None,
                    help="rough_full low-band EPW (re-meshed legacy frequencies)")
    ap.add_argument("--backend", choices=("beat_cuda", "bempp_cpu"), default="beat_cuda")
    ap.add_argument("--bands", default=None, help="comma-separated band names (validation subset)")
    ap.add_argument("--freqs", default=None,
                    help="comma-separated frequencies (validation subset)")
    ap.add_argument("--angle-count", type=int, default=None,
                    help="observation override (odd >= 3; profile overrides apply first)")
    ap.add_argument("--balloon-points", type=int, default=None,
                    help="observation override (0 turns the balloon off)")
    ap.add_argument("--out", required=True, help="output directory (all writes stay here)")
    ap.add_argument("--dry-run", action="store_true",
                    help="mesh + DOF guard + mesh_fidelity only; launches no solver")
    ap.add_argument("--timeout-s", type=float, default=None,
                    help="solver wall budget (passed to the backend)")
    ap.add_argument("--runs-root", default=str(research_env.canonical_roots()["runs"]),
                    help="canonical runs root (cohort source_run resolution + GPU lock)")
    ap.add_argument("--cache-dir", default=str(research_env.canonical_roots()["cache"]),
                    help="canonical shared mesh/solve cache root")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        return _run(args)
    except (hf_extension.HfBandError, hf_extension.HfProfileUnavailable) as exc:
        print(f"hf_band_audit FAILED: {exc}", file=sys.stderr)
        return 2
    except (BackendUnavailableError, _EnvRefusal) as exc:
        print(f"hf_band_audit FAILED: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("hf_band_audit interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
