"""CPU readout for a campaign night: W1 (HOME_POLICY_V1) on every job's run rows and verify rows.

    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/readout.py <night>
    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/readout.py <night> --stdout

Every observation is kept as its own record: designs are never deduplicated across jobs, sources
or fidelities, and the smallest RMS among incompatible responses is never selected. Screen and
verify rows are separate cohorts. A row's size is read from its own ``size_feasibility``
(``mesh_measured`` plus matching ``surface_identity``); absent or mismatched size is typed
``unknown`` and never assigned a size class. F (``home_w1_v1``), native J (``J_v*``) and W1 are
reported separately. Eligibility requires W1 valid, H mean 75-85 and V mean 45-55, and a
``fit_load_status`` / ``fit_size_status`` that is either absent (typed unknown) or ``valid``.
The V45-60 column is a sensitivity view only, never eligibility.

Default output is ``READOUT_<night>.md`` beside this script; ``--stdout`` is read-only and writes
nothing. Run artifacts are never modified.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from hornlab_search.metrics import home_measurement as hm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FITNESS_ID_HOME = "home_w1_v1"
SIZE_CLASSES = ((400.0, "<=400"), (420.0, "<=420"), (float("inf"), ">420"))
TIERS = ("screen", "verify")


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


def _meta_of(run_dir: Path) -> dict:
    return _read_json(Path(run_dir) / "run.json", {}) or {}


def brief_identity(run_dir: Path) -> dict:
    """Canonical path-free brief content identity; a nested verify dir uses its parent run."""
    out = {"brief_content_hash": None, "brief_name": "?", "brief_reason": None}
    meta = _meta_of(run_dir)
    if not meta and Path(run_dir).name == "verify":
        meta = _meta_of(Path(run_dir).parent)
    brief = (meta.get("config") or {}).get("brief") if isinstance(meta, dict) else None
    if isinstance(brief, dict):
        out["brief_name"] = brief.get("name") or "?"
        try:
            from hornlab_search.objective.replay import brief_content_hash
            value = brief_content_hash(brief)
        except Exception as exc:  # noqa: BLE001 - display identity; never blocks the readout
            out["brief_reason"] = f"canonical helper failed: {type(exc).__name__}: {exc}"
        else:
            if isinstance(value, str) and value:
                out["brief_content_hash"] = value
    if not out["brief_content_hash"]:
        out["brief_reason"] = out["brief_reason"] or "no canonical brief content identity"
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


def measure_response(npz: Path) -> dict:
    """W1 on the raw connected signed cuts stored in one ``response.npz``."""
    out = {"w1_status": "missing", "w1_reason": f"no response file: {npz}",
           "h_status": "missing", "v_status": "missing", "profile_id": None,
           "h_mean": None, "h_rms": None, "h_miss": None,
           "v_mean": None, "v_rms": None, "v_miss": None,
           "worst": None, "symmetric": None, "order_status": None,
           "n_freqs": 0, "response_meta": {}}
    if not Path(npz).is_file():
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
        out.update(w1_status="failed", order_status="failed",
                   w1_reason=f"response unreadable: {type(exc).__name__}: {exc}")
        return out
    out.update({
        "w1_status": m.status, "w1_reason": m.reason, "profile_id": m.policy_id,
        "h_status": m.h.status, "v_status": m.v.status,
        "h_mean": _finite(m.h.mean.value), "h_rms": _finite(m.h.rms.value),
        "h_miss": _finite(m.h.miss.value),
        "v_mean": _finite(m.v.mean.value), "v_rms": _finite(m.v.rms.value),
        "v_miss": _finite(m.v.miss.value),
        "worst": _finite(key.worst_plane_rms_deg),
        "symmetric": _finite(key.symmetric_rms_deg),
        "order_status": key.status,
        "order_reason": key.reason,
        "n_freqs": int(np.asarray(freqs).size),
        "response_meta": _npz_meta(z),
    })
    return out


def size_of(row: dict) -> dict:
    """Exact solved-mesh extents from the row's own size_feasibility (unknown otherwise)."""
    out = {"width_mm": None, "height_mm": None, "depth_mm": None, "size_status": "unknown",
           "size_class": "unknown", "within_500": None, "surface_identity": None,
           "size_reason": None}
    size = row.get("size_feasibility")
    if not isinstance(size, dict):
        out["size_reason"] = "row has no size_feasibility"
        return out
    status = size.get("status")
    if status != "mesh_measured":
        out["size_reason"] = f"size_feasibility status {status!r}, not 'mesh_measured'"
        return out
    identity = size.get("surface_identity")
    if not isinstance(identity, dict):
        out["size_reason"] = "size_feasibility has no surface_identity"
        return out
    if identity.get("design_hash") != row.get("design_hash"):
        out["size_reason"] = (
            f"surface_identity.design_hash {identity.get('design_hash')!r} does not match "
            f"row.design_hash {row.get('design_hash')!r}")
        return out
    dims = [_finite(size.get(key)) for key in ("width_mm", "height_mm", "depth_mm")]
    if any(value is None or value <= 0.0 for value in dims):
        out["size_reason"] = f"size_feasibility dimensions are absent/non-finite: {dims}"
        return out
    width = float(dims[0])
    size_class = next(label for limit, label in SIZE_CLASSES if width <= limit + 1e-9)
    out.update(width_mm=width, height_mm=float(dims[1]), depth_mm=float(dims[2]),
               size_status="mesh_measured", size_class=size_class,
               within_500=width <= 500.0 + 1e-9, surface_identity=identity)
    return out


def score_of(row: dict) -> dict:
    """F and native J are separate fields; an F value is never stored as J."""
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    objective = _finite(row.get("objective"))
    fitness_id = terms.get("fitness_id")
    version = row.get("objective_version")
    if fitness_id == FITNESS_ID_HOME:
        f_value = objective
        j_value = _finite(terms.get("J_v11"))
        label = "F"
        identity = fitness_id
    else:
        f_value = None
        j_value = objective
        label = f"J_v{version}" if version is not None else "J"
        identity = None
    load_status = terms.get("fit_load_status")
    size_status = terms.get("fit_size_status")
    load_status = None if load_status is None else str(load_status)
    size_status = None if size_status is None else str(size_status)
    support_ok = all(value is None or value == hm.STATUS_VALID
                     for value in (load_status, size_status))
    return {"F": f_value, "J": j_value, "score_label": label, "score_identity": identity,
            "fit_load_status": load_status, "fit_size_status": size_status,
            "fit_support_ok": support_ok,
            "fit_support_known": load_status is not None or size_status is not None}


def _source_of(row: dict, cfg: dict, response_meta: dict) -> str:
    source = cfg.get("source") if isinstance(cfg, dict) else None
    if isinstance(source, dict):
        source = source.get("profile") or source.get("name") or source.get("type")
    if source:
        return str(source)
    for key in ("source_motion", "source_profile", "source"):
        if response_meta.get(key):
            return str(response_meta[key])
    return "unknown"


def _mount_of(cfg: dict, brief: dict | None) -> str:
    for block in (cfg.get("mounting"), (brief or {}).get("mounting")):
        if isinstance(block, dict) and block:
            return json.dumps(block, sort_keys=True, separators=(",", ":"))[:80]
        if isinstance(block, str) and block:
            return block
    return "none"


def find_response(run_dir: Path, design_hash: str) -> tuple[Path | None, str | None]:
    """Exact per-design response path; never pick one response by glob order."""
    if not design_hash:
        return None, "row has no design_hash"
    candidates = [Path(run_dir) / "designs" / design_hash / "response.npz",
                  Path(run_dir) / design_hash / "response.npz"]
    hits = [path for path in candidates if path.is_file()]
    if not hits:
        return None, f"no response.npz for design {design_hash}"
    if len(hits) > 1:
        return None, f"ambiguous response.npz for design {design_hash}: {[str(p) for p in hits]}"
    return hits[0], None


def collect_units(night: str, root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """Summary rows -> unique (run_dir, tier) units; nested verify dirs are added once."""
    summary_path = Path(root) / "runs" / "nights" / night / "summary.jsonl"
    rows = [json.loads(line) for line in
            summary_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    units: dict[str, dict] = {}
    errors: list[dict] = []
    for row in rows:
        run_dir = row.get("run_dir")
        if not run_dir:
            errors.append({"job": row.get("id"), "reason": "summary row has no run_dir"})
            continue
        path = Path(run_dir)
        if not path.is_absolute():
            path = Path(root) / path
        if not path.is_dir():
            errors.append({"job": row.get("id"), "reason": f"run_dir does not exist: {path}"})
            continue
        meta = _meta_of(path)
        if not meta and path.name == "verify":
            meta = _meta_of(path.parent)
        mode = str(row.get("mode") or meta.get("mode") or "")
        tier = "verify" if path.name == "verify" or mode == "verify" else "screen"
        key = str(path.resolve())
        if key in units:
            units[key]["duplicate_jobs"].append(row.get("id"))
            continue
        units[key] = {"run_dir": path, "tier": tier, "job": row.get("id"), "meta": meta,
                      "duplicate_jobs": []}
    for unit in list(units.values()):
        if unit["tier"] != "screen":
            continue
        verify = unit["run_dir"] / "verify"
        key = str(verify.resolve()) if verify.exists() else ""
        if verify.is_dir() and (verify / "search.ndjson").is_file() and key not in units:
            units[key] = {"run_dir": verify, "tier": "verify",
                          "job": f"{unit['job']}:verify",
                          "meta": _meta_of(verify) or _meta_of(unit["run_dir"]),
                          "duplicate_jobs": []}
    return list(units.values()), errors


def _records_for_unit(unit: dict) -> tuple[list[dict], list[dict]]:
    run_dir = Path(unit["run_dir"])
    ndjson = run_dir / "search.ndjson"
    if not ndjson.is_file():
        return [], [{"job": unit["job"], "reason": f"no search.ndjson in {run_dir}"}]
    rows = [json.loads(line) for line in
            ndjson.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    meta = unit["meta"] if isinstance(unit["meta"], dict) else {}
    cfg = meta.get("config") if isinstance(meta.get("config"), dict) else {}
    brief = cfg.get("brief") if isinstance(cfg.get("brief"), dict) else None
    brief_info = brief_identity(run_dir)
    mount = _mount_of(cfg, brief)
    records: list[dict] = []
    errors: list[dict] = []
    for row in rows:
        design = str(row.get("design_hash") or "")
        if not row.get("ok"):
            errors.append({"job": unit["job"], "design": design or "?",
                           "reason": f"row not ok: {row.get('kind') or row.get('error') or 'unknown'}"})
            continue
        npz, reason = find_response(run_dir, design)
        measured = measure_response(npz) if npz is not None else {
            "w1_status": "missing", "w1_reason": reason, "order_status": "missing",
            "h_status": "missing", "v_status": "missing", "profile_id": None,
            "h_mean": None, "h_rms": None, "h_miss": None,
            "v_mean": None, "v_rms": None, "v_miss": None,
            "worst": None, "symmetric": None, "n_freqs": 0, "response_meta": {}}
        size = size_of(row)
        score = score_of(row)
        source = _source_of(row, cfg, measured.get("response_meta") or {})
        mode = str(row.get("mode") or unit["tier"])
        backend = str(row.get("backend") or meta.get("backend") or "?")
        mesh_spec = row.get("mesh_hash") or (
            (size.get("surface_identity") or {}).get("mesh_spec_hash")
            if isinstance(size.get("surface_identity"), dict) else None) or "?"
        fidelity = f"{mode}/{backend}/n{measured.get('n_freqs') or '?'}"
        w1_valid = (measured.get("order_status") == hm.STATUS_VALID
                    and measured.get("w1_status") == hm.STATUS_VALID)
        angle_ok = (measured.get("h_mean") is not None and measured.get("v_mean") is not None
                    and 75.0 <= float(measured["h_mean"]) <= 85.0
                    and 45.0 <= float(measured["v_mean"]) <= 55.0)
        eligible = bool(w1_valid and angle_ok and score["fit_support_ok"])
        reasons = []
        if not w1_valid:
            reasons.append(f"W1 {measured.get('w1_status')}: {measured.get('w1_reason')}")
        if not angle_ok:
            reasons.append("angle window miss")
        if not score["fit_support_ok"]:
            reasons.append("fit support not valid")
        v45_60 = bool(angle_ok or (measured.get("h_mean") is not None
                                   and measured.get("v_mean") is not None
                                   and 75.0 <= float(measured["h_mean"]) <= 85.0
                                   and 45.0 <= float(measured["v_mean"]) <= 60.0))
        records.append({
            **measured, **size, **score,
            "job": unit["job"], "tier": unit["tier"], "design_hash": design,
            "n": row.get("n"), "source": source, "fidelity": fidelity,
            "mesh_spec": mesh_spec, "mount": mount, "brief_content_hash": brief_info["brief_content_hash"],
            "brief_name": brief_info["brief_name"], "brief_reason": brief_info["brief_reason"],
            "mesh_hash": row.get("mesh_hash"), "solve_hash": row.get("solve_hash"),
            "response_path": str(npz) if npz is not None else None,
            "eligible": eligible, "ineligible_reasons": reasons,
            "v45_60_sensitivity": v45_60,
        })
    return records, errors


def build_readout(night: str, root: Path = ROOT) -> dict:
    units, errors = collect_units(night, root=root)
    records: list[dict] = []
    for unit in units:
        got, unit_errors = _records_for_unit(unit)
        records.extend(got)
        errors.extend(unit_errors)
    return {"night": night, "root": str(root), "units": units, "records": records,
            "errors": errors}


def _fmt(value, digits: int = 2, suffix: str = "") -> str:
    return "-" if value is None else f"{float(value):.{digits}f}{suffix}"


def _fmt_dims(record: dict) -> str:
    if record["size_status"] != "mesh_measured":
        return "unknown"
    return (f"{record['width_mm']:.1f} x {record['height_mm']:.1f} x "
            f"{record['depth_mm']:.1f}")


def _sort_key(record: dict):
    return (0 if record["eligible"] else 1,
            record["worst"] if record["worst"] is not None else float("inf"),
            record["symmetric"] if record["symmetric"] is not None else float("inf"),
            str(record.get("job") or ""), str(record.get("design_hash") or ""),
            record.get("n") if isinstance(record.get("n"), int) else 1 << 30)


def _ties(records: list[dict]) -> dict[tuple, int]:
    counts: dict[tuple, int] = {}
    for record in records:
        if record["eligible"] and record["worst"] is not None:
            key = (round(record["worst"], 9),
                   round(record["symmetric"], 9) if record["symmetric"] is not None else None)
            counts[key] = counts.get(key, 0) + 1
    return counts


def render(data: dict) -> list[str]:
    lines = [f"# W1 readout - {data['night']}", "",
             "Eligibility = W1 valid + H mean 75-85 + V mean 45-55; a present "
             "fit_load_status/fit_size_status must be valid (absent support is typed unknown and "
             "does not itself disqualify). V45-60 is a sensitivity view only. Screen and verify "
             "are separate cohorts; F, J and W1 are separate columns and designs are never "
             "deduplicated across jobs.",
             ""]
    for tier in TIERS:
        tier_records = [r for r in data["records"] if r["tier"] == tier]
        lines.append(f"## {tier.capitalize()} ({len(tier_records)} observations, "
                     f"{sum(1 for r in tier_records if r['eligible'])} W1-eligible)")
        lines.append("")
        cohorts: dict[tuple, list[dict]] = {}
        for record in tier_records:
            key = (record["brief_content_hash"] or f"unknown-brief:{record['job']}",
                   record["brief_name"], record["source"], record["fidelity"],
                   record.get("mesh_spec") or "?", record["mount"],
                   record["profile_id"] or "?")
            cohorts.setdefault(key, []).append(record)
        if not cohorts:
            lines.append("- no observations")
            lines.append("")
        for (brief_hash, brief_name, source, fidelity, mesh_spec, mount, profile), items in sorted(
                cohorts.items(), key=lambda item: (str(item[0][0]), str(item[0][2]),
                                                    str(item[0][3]), str(item[0][4]),
                                                    str(item[0][5]))):
            ties = _ties(items)
            lines.append(f"### brief `{brief_hash[:12] if brief_hash else 'unknown'}` "
                         f"({brief_name}) | source `{source}` | fidelity `{fidelity}` | "
                         f"mesh `{mesh_spec}` | mount `{mount}` | profile `{str(profile)[:24]}`")
            lines.append("")
            lines.append("| Job | Design | F | J | W1 worst | W1 sym | H mean±rms | "
                         "V mean±rms | W x H x D mm | Class | <=500 | Angles | Fit load | "
                         "Fit size | Eligible | V45-60 | Response | Notes |")
            lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
            for record in sorted(items, key=_sort_key):
                tie = ""
                if record["eligible"] and record["worst"] is not None:
                    key = (round(record["worst"], 9),
                           round(record["symmetric"], 9)
                           if record["symmetric"] is not None else None)
                    if ties.get(key, 0) > 1:
                        tie = f"tie x{ties[key]}"
                notes = "; ".join(x for x in [
                    record.get("w1_reason") if record["w1_status"] != hm.STATUS_VALID else "",
                    "; ".join(record["ineligible_reasons"]),
                    record.get("size_reason") or "",
                    tie,
                ] if x)
                lines.append(
                    f"| {record['job']} | `{record['design_hash']}` | "
                    f"{_fmt(record['F'], 4)} | {_fmt(record['J'], 4)} | "
                    f"{_fmt(record['worst'], 3)} | {_fmt(record['symmetric'], 3)} | "
                    f"{_fmt(record['h_mean'], 1)}±{_fmt(record['h_rms'], 2)} | "
                    f"{_fmt(record['v_mean'], 1)}±{_fmt(record['v_rms'], 2)} | "
                    f"{_fmt_dims(record)} | {record['size_class']} | "
                    f"{'yes' if record['within_500'] else ('no' if record['within_500'] is False else 'unknown')} | "
                    f"{'yes' if record['eligible'] and record['h_mean'] is not None and record['v_mean'] is not None and 75 <= record['h_mean'] <= 85 and 45 <= record['v_mean'] <= 55 else 'no'} | "
                    f"{record['fit_load_status'] or 'unknown'} | "
                    f"{record['fit_size_status'] or 'unknown'} | "
                    f"{'yes' if record['eligible'] else 'no'} | "
                    f"{'yes' if record['v45_60_sensitivity'] else 'no'} | "
                    f"`{(record.get('mesh_hash') or '?')[:6]}/{(record.get('solve_hash') or '?')[:6]}` | "
                    f"{notes[:90]} |")
            lines.append("")
    if data["errors"]:
        lines.append(f"## Unsupported / missing ({len(data['errors'])})")
        lines.append("")
        for error in data["errors"]:
            lines.append(f"- {error.get('job')} / `{error.get('design', '?')}`: "
                         f"{error.get('reason')}")
        lines.append("")
    lines.append("No score, threshold, run artifact or historical receipt was modified.")
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("night")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--stdout", action="store_true",
                        help="print only; write no READOUT file")
    args = parser.parse_args(argv)
    data = build_readout(args.night, root=args.root)
    text = "\n".join(render(data)) + "\n"
    if args.stdout:
        print(text, end="")
        return 0
    out = args.out or (HERE / f"READOUT_{args.night}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
