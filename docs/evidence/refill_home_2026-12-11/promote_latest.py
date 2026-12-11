"""Promote an exact screen run's W1-ranked designs to verify, without raw-objective ``--top``.

    promote_latest.py --run runs/<exact-run-dir> [--top 3] [--dry-run]
    promote_latest.py --summary <night> --job <job_id> [--top 3] [--dry-run]

Exactly one selector is required. The summary selector reads
``runs/nights/<night>/summary.jsonl``, requires exactly one row with ``id == job_id`` and reuses
that row's ``run_dir`` only when it exists and matches the run's ``run_id``. There is no
newest-by-mtime fallback.

The candidate list is built explicitly from the run's own rows:

* W1-eligible rows (HOME_POLICY_V1 valid, H mean 75-85, V mean 45-55, and a present
  ``fit_load_status``/``fit_size_status`` equal to ``valid``) ranked by worst-plane RMS, then
  symmetric RMS, then design hash;
* the best stored native control in the same brief/fitness/source cohort (``terms.J_v11`` for a
  ``home_w1_v1`` run, the stored objective for a native run).

Exact physical identity (design + mesh + solve + backend + mode) is deduplicated. A design hash
with more than one physical identity refutes the candidate list because ``verify --designs``
cannot distinguish them. Mixed brief/source/fidelity/fitness identity and a missing W1-eligible
row or native control are typed refusals (exit 2). The run is only read; verify writes its own
output. ``--config-name`` is refused: newest-by-name is not a pinned run identity.

    .venv\\Scripts\\python.exe docs/evidence/refill_home_2026-12-11/promote_latest.py \\
        --run runs/20261211T022459Z-screen-c0ec91 --top 3 --dry-run
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

from hornlab_search.metrics import home_measurement as hm

ROOT = Path(__file__).resolve().parents[3]
FITNESS_ID_HOME = "home_w1_v1"


def _finite(value) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _meta(run: Path) -> dict:
    return _read_json(Path(run) / "run.json", {}) or {}


def brief_identity(meta: dict) -> dict:
    brief = (meta.get("config") or {}).get("brief") if isinstance(meta, dict) else None
    out = {"brief_content_hash": None, "brief_name": "?", "reason": None}
    if not isinstance(brief, dict):
        out["reason"] = "run.json has no resolved brief content"
        return out
    out["brief_name"] = brief.get("name") or "?"
    try:
        from hornlab_search.objective.replay import brief_content_hash
        value = brief_content_hash(brief)
    except Exception as exc:  # noqa: BLE001 - typed refusal path below
        out["reason"] = f"canonical brief hash failed: {type(exc).__name__}: {exc}"
        return out
    if not isinstance(value, str) or not value:
        out["reason"] = "canonical brief hash returned no value"
        return out
    out["brief_content_hash"] = value
    return out


def _npz_meta(loaded) -> dict:
    try:
        meta = loaded["meta"]
        meta = meta.item() if hasattr(meta, "item") else meta
    except (KeyError, ValueError, TypeError):
        return {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except ValueError:
            return {}
    return meta if isinstance(meta, dict) else {}


def _response_path(run: Path, design_hash: str) -> tuple[Path | None, str | None]:
    candidates = [Path(run) / "designs" / design_hash / "response.npz",
                  Path(run) / design_hash / "response.npz"]
    hits = [path for path in candidates if path.is_file()]
    if not hits:
        return None, f"no response.npz for design {design_hash}"
    if len(hits) > 1:
        return None, f"ambiguous response.npz for design {design_hash}"
    return hits[0], None


def measure_row(run: Path, row: dict) -> dict:
    """W1 support for one row's own response; never inferred from stored bw_* fields."""
    design = str(row.get("design_hash") or "")
    out = {"design_hash": design, "status": "unsupported", "reason": "",
           "worst": None, "symmetric": None,
           "h_mean": None, "h_rms": None, "h_miss": None,
           "v_mean": None, "v_rms": None, "v_miss": None,
           "n_freqs": 0, "response_meta": {}}
    if not design:
        out["reason"] = "row has no design_hash"
        return out
    npz, reason = _response_path(run, design)
    if npz is None:
        out["reason"] = reason or "no response.npz"
        return out
    try:
        z = np.load(npz)
        freqs = z["freqs_hz"]
        m = hm.measure_home(
            h_freqs_hz=freqs, h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
            v_freqs_hz=freqs, v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
            policy=hm.HOME_POLICY_V1,
        )
        key = hm.measurement_order_key(m)
    except Exception as exc:  # noqa: BLE001 - typed unsupported, never a fabricated value
        out["reason"] = f"response unreadable: {type(exc).__name__}: {exc}"
        return out
    out.update({
        "status": "measured", "reason": m.reason,
        "worst": _finite(key.worst_plane_rms_deg),
        "symmetric": _finite(key.symmetric_rms_deg),
        "h_mean": _finite(m.h.mean.value), "h_rms": _finite(m.h.rms.value),
        "h_miss": _finite(m.h.miss.value),
        "v_mean": _finite(m.v.mean.value), "v_rms": _finite(m.v.rms.value),
        "v_miss": _finite(m.v.miss.value),
        "order_status": key.status,
        "n_freqs": int(np.asarray(freqs).size),
        "response_meta": _npz_meta(z),
    })
    if key.status != hm.STATUS_VALID:
        out["status"] = "unsupported"
        out["reason"] = key.reason or m.reason or "W1 order key is not valid"
    return out


def score_of(row: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    objective = _finite(row.get("objective"))
    fitness_id = terms.get("fitness_id")
    version = row.get("objective_version")
    if fitness_id == FITNESS_ID_HOME:
        return {"fitness_id": FITNESS_ID_HOME, "label": "F", "F": objective,
                "J": _finite(terms.get("J_v11")), "native": _finite(terms.get("J_v11"))}
    return {"fitness_id": None, "label": f"J_v{version}" if version is not None else "J",
            "F": None, "J": objective, "native": objective}


def fit_support(row: dict) -> dict:
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    load = terms.get("fit_load_status")
    size = terms.get("fit_size_status")
    load = None if load is None else str(load)
    size = None if size is None else str(size)
    ok = all(value is None or value == hm.STATUS_VALID for value in (load, size))
    return {"fit_load_status": load, "fit_size_status": size, "fit_support_ok": ok}


def _source_of(cfg: dict, response_meta: dict) -> str:
    source = cfg.get("source") if isinstance(cfg, dict) else None
    if isinstance(source, dict):
        source = source.get("profile") or source.get("name") or source.get("type")
    if source:
        return str(source)
    for key in ("source_motion", "source_profile", "source"):
        if response_meta.get(key):
            return str(response_meta[key])
    return "unknown"


def _eligible(row: dict, measured: dict, score: dict, support: dict) -> tuple[bool, list[str]]:
    reasons = []
    if measured["status"] != "measured":
        reasons.append(measured["reason"] or "W1 unsupported")
    if measured.get("h_mean") is None or measured.get("v_mean") is None:
        reasons.append("W1 mean missing")
    else:
        if not 75.0 <= float(measured["h_mean"]) <= 85.0:
            reasons.append("H mean outside 75-85")
        if not 45.0 <= float(measured["v_mean"]) <= 55.0:
            reasons.append("V mean outside 45-55")
    if not support["fit_support_ok"]:
        reasons.append("fit support not valid")
    return not reasons, reasons


def build_manifest(run: Path, top: int) -> dict:
    run = Path(run)
    if not run.is_dir():
        return {"status": "refused", "reason": f"run directory does not exist: {run}"}
    if not (run / "search.ndjson").is_file():
        return {"status": "refused", "reason": f"no search.ndjson in {run}"}
    meta = _meta(run)
    if not meta:
        return {"status": "refused", "reason": f"no readable run.json in {run}"}
    brief = brief_identity(meta)
    if not brief["brief_content_hash"]:
        return {"status": "refused", "reason": f"brief identity unavailable: {brief['reason']}"}
    cfg = meta.get("config") if isinstance(meta.get("config"), dict) else {}
    rows = [json.loads(line) for line in
            (run / "search.ndjson").read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    ok_rows = [row for row in rows if isinstance(row, dict) and row.get("ok")
               and row.get("design_hash")]

    # One coherent cohort, or a typed refusal. A single run normally satisfies this; stale or
    # concatenated rows must not be compared as if they were one search.
    fitness_kinds = set()
    for row in ok_rows:
        terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
        value = terms.get("fitness_id")
        fitness_kinds.add(str(value) if value else "native")
    if len(fitness_kinds) > 1:
        return {"status": "refused",
                "reason": f"mixed fitness identities in one run: {sorted(fitness_kinds)}"}

    measured_rows = []
    seen_physical: dict[tuple, dict] = {}
    duplicates = 0
    for row in ok_rows:
        measured = measure_row(run, row)
        score = score_of(row)
        support = fit_support(row)
        source = _source_of(cfg, measured.get("response_meta") or {})
        fidelity = (f"{row.get('mode')}/{row.get('backend')}/n{measured.get('n_freqs') or '?'}"
                    f"/mesh{row.get('mesh_hash') or '?'}")
        physical = (str(row.get("design_hash")), str(row.get("mesh_hash")),
                    str(row.get("solve_hash")), str(row.get("backend")), str(row.get("mode")))
        if physical in seen_physical:
            duplicates += 1
            continue
        seen_physical[physical] = row
        eligible, reasons = _eligible(row, measured, score, support)
        measured_rows.append({
            **measured, **score, **support,
            "job": run.name, "source": source, "fidelity": fidelity,
            "physical": physical, "eligible": eligible, "ineligible_reasons": reasons,
            "n": row.get("n"),
        })

    by_design: dict[str, set[tuple]] = {}
    for item in measured_rows:
        by_design.setdefault(item["design_hash"], set()).add(item["physical"])
    conflicts = {design: sorted(values) for design, values in by_design.items()
                 if len(values) > 1}
    if conflicts:
        return {"status": "refused",
                "reason": f"design hash(es) with multiple physical identities: "
                          f"{sorted(conflicts)}"}

    identity_rows = [item for item in measured_rows if item.get("status") == "measured"]
    sources = {item["source"] for item in identity_rows}
    fidelities = {item["fidelity"] for item in identity_rows}
    if len(sources) > 1:
        return {"status": "refused", "reason": f"mixed source identity: {sorted(sources)}"}
    if len(fidelities) > 1:
        return {"status": "refused", "reason": f"mixed fidelity identity: {sorted(fidelities)}"}

    eligible = [item for item in measured_rows if item["eligible"]
                and item["worst"] is not None]
    if not eligible:
        return {"status": "refused",
                "reason": "no W1-eligible row (W1 valid + angle windows + support)"}
    eligible.sort(key=lambda item: (item["worst"],
                                    item["symmetric"] if item["symmetric"] is not None
                                    else float("inf"),
                                    item["design_hash"], item["n"]))
    top_items = eligible[:max(0, int(top))]

    native_rows = [item for item in measured_rows if item["native"] is not None]
    if not native_rows:
        return {"status": "refused",
                "reason": "no native J/J_v11 control in the same brief/fitness/source cohort"}
    native = min(native_rows,
                 key=lambda item: (item["native"], item["design_hash"], item["n"]))
    control_in_w1 = native["design_hash"] in [item["design_hash"] for item in top_items]

    candidates = []
    for rank, item in enumerate(top_items, start=1):
        roles = [f"w1_rank_{rank}"]
        if item["design_hash"] == native["design_hash"]:
            roles.append("native_control")
        candidates.append(_candidate(item, roles))
    if not control_in_w1:
        candidates.append(_candidate(native, ["native_control"]))
    designs = [candidate["design"] for candidate in candidates]
    return {
        "status": "ok",
        "run": str(run.resolve()),
        "brief": brief,
        "fitness_id": next(iter(fitness_kinds)) if fitness_kinds else None,
        "score_label": measured_rows[0]["label"] if measured_rows else "J",
        "source": next(iter(sources)) if sources else "unknown",
        "fidelity": next(iter(fidelities)) if fidelities else "unknown",
        "counts": {
            "rows": len(rows), "ok_rows": len(ok_rows),
            "unique_physical": len(measured_rows), "exact_physical_duplicates": duplicates,
            "w1_eligible": len(eligible), "w1_ineligible": len(measured_rows) - len(eligible),
            "native_control_candidates": len(native_rows),
        },
        "candidates": candidates,
        "native_control_in_w1_list": control_in_w1,
        "designs": ",".join(designs),
        "command": ["-m", "hornlab_search.cli", "verify", "--run", str(run.resolve()),
                    "--designs", ",".join(designs)],
        "dispatch": "not run",
    }


def _candidate(item: dict, roles: list[str]) -> dict:
    return {
        "design": item["design_hash"],
        "roles": roles,
        "worst_plane_rms_deg": item["worst"],
        "symmetric_rms_deg": item["symmetric"],
        "h_mean_deg": item["h_mean"], "v_mean_deg": item["v_mean"],
        "F": item["F"], "J": item["J"],
        "score_label": item["label"],
        "fit_load_status": item["fit_load_status"],
        "fit_size_status": item["fit_size_status"],
        "n": item["n"],
    }


def resolve_summary_run(night: str, job_id: str, root: Path = ROOT) -> tuple[Path | None, str | None]:
    """Resolve exactly one summary row's pinned run directory (no newest-by-mtime fallback)."""
    summary = Path(root) / "runs" / "nights" / str(night) / "summary.jsonl"
    if not summary.is_file():
        return None, f"summary file does not exist: {summary}"
    rows = []
    try:
        for line in summary.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    except (OSError, ValueError) as exc:
        return None, f"summary file is not readable JSON: {summary}: {exc}"
    matches = [row for row in rows if isinstance(row, dict) and row.get("id") == job_id]
    if not matches:
        return None, f"no summary row with id {job_id!r} in {summary}"
    if len(matches) > 1:
        return None, f"duplicate summary rows with id {job_id!r} in {summary}"
    run_dir = matches[0].get("run_dir")
    if not run_dir:
        return None, f"summary row {job_id!r} has no run_dir in {summary}"
    path = Path(run_dir)
    if not path.is_absolute():
        path = Path(root) / path
    if not path.is_dir():
        return None, f"summary run_dir does not exist: {path}"
    meta = _meta(path)
    if isinstance(meta, dict) and "run_id" in meta and str(meta.get("run_id")) != path.name:
        return None, (f"run-id mismatch: summary run_dir {path.name!r} but run.json "
                      f"run_id is {meta.get('run_id')!r}")
    return path, None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", help="exact screen run directory (no newest glob)")
    ap.add_argument("--summary", help="night name; requires --job")
    ap.add_argument("--job", help="summary job id; requires --summary")
    ap.add_argument("--config-name", default=None,
                    help="refused: newest-by-name is not a pinned run identity")
    ap.add_argument("--top", type=int, default=3,
                    help="number of W1-ranked candidates (native control is added)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the candidate manifest and dispatch nothing")
    args = ap.parse_args(argv)
    if args.config_name is not None:
        print("promote REFUSED: --config-name selects the newest matching run by name; "
              "pass --run <exact run dir> or --summary/--job for a pinned receipt.")
        return 2
    use_run = args.run is not None
    use_summary = args.summary is not None or args.job is not None
    if use_run and use_summary:
        print("promote REFUSED: choose exactly one selector, --run or --summary/--job.")
        return 2
    if not use_run and not use_summary:
        print("promote REFUSED: one selector is required: --run <dir> or "
              "--summary <night> --job <job_id>.")
        return 2
    if use_summary and not (args.summary and args.job):
        print("promote REFUSED: --summary and --job must be given together.")
        return 2
    if use_summary:
        run, reason = resolve_summary_run(args.summary, args.job, ROOT)
        if run is None:
            print(f"promote REFUSED: {reason}")
            return 2
    else:
        run = Path(args.run)
        if not run.is_absolute():
            run = ROOT / run
    manifest = build_manifest(run, args.top)
    manifest["dry_run"] = bool(args.dry_run)
    if manifest["status"] != "ok":
        print(json.dumps(manifest, indent=2, sort_keys=True))
        print(f"promote REFUSED: {manifest['reason']}")
        return 2
    if args.dry_run:
        manifest["dispatch"] = "not run (--dry-run)"
    else:
        manifest["dispatch"] = "hornlab-search verify --designs"
    print(json.dumps(manifest, indent=2, sort_keys=True), flush=True)
    if args.dry_run:
        return 0
    cmd = [sys.executable, "-m", "hornlab_search.cli", "verify", "--run",
           str(Path(manifest["run"])), "--designs", manifest["designs"]]
    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
