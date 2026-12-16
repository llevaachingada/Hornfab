"""QD archive elite selection - realized geometry descriptors and distance policies.

Additive, CPU-only sidecar.  Uses the repository's ``geometry.record.record_for_design``
contract-v2 sampler (no meshing, no Jacobians) and emits a compact, JSON-serialisable
descriptor for each archived design.  Refusals are typed and never replaced by a
generic shell.  Exact duplicate identity, approximate proximity and acoustic
equivalence are deliberately separate concepts (see the 2026-12-16 handoff).
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

SCHEMA = "qd-geometry-v1"

#: Candidate distance policies.  Tolerances are fixed engineering scales in mm/deg,
#: never sample min-max ranges.  P0 is conservative (near-clone), P1 is the proposed
#: default, P2 is loose (sensitivity upper bound).
DISTANCE_POLICIES: dict[str, dict] = {
    "P0": {
        "policy_id": "qd-geom-P0-v1",
        "scale_mm": {"mouth_w": 8.0, "mouth_h": 8.0, "depth": 8.0},
        "throat": {"halfwidth_mm": 2.0, "angle_deg": 4.0, "z_targets_mm": [5, 10, 20, 30, 40, 55, 70],
                   "local_factor": 1.5, "min_common_targets": 2},
        "body": {"halfwidth_mm": 4.0, "shape": 0.08, "local_factor": 2.0},
        "rim": {"halfwidth_mm": 4.0, "angle_deg": 4.0, "local_factor": 1.5, "n_stations": 6},
        "redundancy_threshold": 1.0,
        "acoustic_veto": {"mean_deg": 3.0, "rms_deg": 1.5, "hf_mean_deg": 5.0,
                           "loading_re_z": 0.12},
    },
    "P1": {
        "policy_id": "qd-geom-P1-v1",
        "scale_mm": {"mouth_w": 20.0, "mouth_h": 20.0, "depth": 20.0},
        "throat": {"halfwidth_mm": 3.0, "angle_deg": 6.0, "z_targets_mm": [5, 10, 20, 30, 40, 55, 70],
                   "local_factor": 2.0, "min_common_targets": 2},
        "body": {"halfwidth_mm": 7.0, "shape": 0.12, "local_factor": 2.0},
        "rim": {"halfwidth_mm": 7.0, "angle_deg": 6.0, "local_factor": 2.0, "n_stations": 6},
        "redundancy_threshold": 1.0,
        "acoustic_veto": {"mean_deg": 3.0, "rms_deg": 1.5, "hf_mean_deg": 5.0,
                           "loading_re_z": 0.12},
    },
    "P2": {
        "policy_id": "qd-geom-P2-v1",
        "scale_mm": {"mouth_w": 35.0, "mouth_h": 35.0, "depth": 35.0},
        "throat": {"halfwidth_mm": 5.0, "angle_deg": 9.0, "z_targets_mm": [5, 10, 20, 30, 40, 55, 70],
                   "local_factor": 2.0, "min_common_targets": 2},
        "body": {"halfwidth_mm": 12.0, "shape": 0.18, "local_factor": 2.0},
        "rim": {"halfwidth_mm": 12.0, "angle_deg": 9.0, "local_factor": 2.0, "n_stations": 6},
        "redundancy_threshold": 1.0,
        "acoustic_veto": {"mean_deg": 3.0, "rms_deg": 1.5, "hf_mean_deg": 5.0,
                           "loading_re_z": 0.12},
    },
}

#: Frozen CVT feature scales (engineering scales, in the feature's own unit).
CVT_FEATURE_NAMES = ("mouth_w_mm", "mouth_h_mm", "depth_mm", "throat_h_z10_mm",
                     "throat_v_z10_mm", "body_sqrt_area_mid_mm", "body_sqrt_area_late_mm",
                     "mouth_aspect", "mouth_shape_index", "rollback")
CVT_FEATURE_SCALES = (50.0, 50.0, 50.0, 5.0, 5.0, 20.0, 20.0, 0.2, 0.15, 1.0)


def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _plane_points(rec, frac: float) -> np.ndarray:
    i = int(round(frac * (rec.n_phi - 1)))
    return np.asarray(rec.inner[i], dtype=float)


def _fixed_z_profile(mer: np.ndarray, targets: list[float]) -> dict:
    """Forward-branch radius/angle at fixed physical z; no interpolation across rollback."""
    z = mer[:, 2]
    r = np.hypot(mer[:, 0], mer[:, 1])
    # Forward branch: up to the first station with maximal z (never cross a rollback).
    imax = int(np.argmax(z))
    zf = z[:imax + 1]
    rf = r[:imax + 1]
    if len(zf) >= 2:
        # keep a strictly increasing z subsequence for interpolation
        keep = [0]
        for i in range(1, len(zf)):
            if zf[i] > zf[keep[-1]] + 1e-9:
                keep.append(i)
        zf = zf[keep]
        rf = rf[keep]
    out = {}
    if len(zf) >= 2:
        ang = np.degrees(np.arctan2(np.gradient(rf, zf), 1.0))
    else:
        ang = np.zeros_like(rf)
    for t in targets:
        if len(zf) >= 2 and zf[0] - 1e-6 <= t <= zf[-1] + 1e-6:
            out[str(float(t))] = {"halfwidth_mm": float(np.interp(t, zf, rf)),
                                  "wall_angle_deg": float(np.interp(t, zf, ang)),
                                  "supported": True}
        else:
            out[str(float(t))] = {"halfwidth_mm": None, "wall_angle_deg": None,
                                  "supported": False}
    return out


def record_descriptor(rec, *, design_hash: str = "", family: str = "",
                      generator_type: str | None = None) -> dict:
    """Compact JSON-serialisable descriptor from a SurfaceRecord."""
    from ..geometry.record import descriptors

    d = descriptors(rec)
    targets = [5.0, 10.0, 20.0, 30.0, 40.0, 55.0, 70.0]
    planes = {}
    for name, frac in (("h", 0.0), ("diag", 0.5), ("v", 1.0)):
        mer = _plane_points(rec, frac)
        planes[name] = {
            "fixed_z": _fixed_z_profile(mer, targets),
            "halfwidth_mm": [float(x) for x in d[f"{name}_halfwidth_mm"]],
            "z_mm": [float(x) for x in d[f"{name}_z_mm"]],
            "wall_angle_deg": [float(x) for x in d[f"{name}_wall_angle_deg"]],
        }
    area = [float(x) for x in d["area_mm2"]]
    aspect = [float(x) for x in d["aspect"]]
    shape = [float(x) for x in d["shape_index"]]
    out = {
        "schema": SCHEMA,
        "design_hash": design_hash,
        "family": family,
        "generator_type": generator_type,
        "sampler_version": rec.sampler_version,
        "descriptor_version": d.get("descriptor_version"),
        "record_sha256": rec.digest(),
        "route": rec.route,
        "wall_thickness_mm": rec.wall_thickness_mm,
        "shape": [int(rec.n_phi), int(rec.n_s)],
        "rollback": bool(d.get("rollback")),
        "mouth_width_mm": _fin(d.get("mouth_width_mm")),
        "mouth_height_mm": _fin(d.get("mouth_height_mm")),
        "depth_mm": _fin(d.get("depth_mm")),
        "mouth_area_mm2": _fin(d.get("mouth_area_mm2", area[-1] if area else None)),
        "areas_mm2": area,
        "aspect": aspect,
        "shape_index": shape,
        "planes": planes,
        "z_min_mm": _fin(float(np.min(rec.inner[:, :, 2]))),
        "z_max_mm": _fin(float(np.max(rec.inner[:, :, 2]))),
    }
    return out


def _profile_group(av, bv, tol: float, local_factor: float = 2.0) -> float | None:
    if not av or not bv or len(av) != len(bv):
        return None
    a = np.asarray(av, dtype=float)
    b = np.asarray(bv, dtype=float)
    ok = np.isfinite(a) & np.isfinite(b)
    if not np.any(ok):
        return None
    diff = np.abs(a[ok] - b[ok]) / float(tol)
    rms = float(np.sqrt(np.mean(diff ** 2)))
    mx = float(np.max(diff))
    return max(rms, mx / float(local_factor))


def _angle_group(av, bv, tol: float, local_factor: float = 2.0) -> float | None:
    if not av or not bv or len(av) != len(bv):
        return None
    a = np.asarray(av, dtype=float)
    b = np.asarray(bv, dtype=float)
    ok = np.isfinite(a) & np.isfinite(b)
    if not np.any(ok):
        return None
    # circular difference modulo 180 is not appropriate (wall angles are physical); use abs
    diff = np.abs(a[ok] - b[ok]) / float(tol)
    rms = float(np.sqrt(np.mean(diff ** 2)))
    mx = float(np.max(diff))
    return max(rms, mx / float(local_factor))


def geometry_distance(da: dict | None, db: dict | None, policy: dict,
                      symmetry_a: str | None = "hv", symmetry_b: str | None = "hv") -> dict:
    """Grouped normalized distance between two descriptors.

    Returns ``{"exact": bool, "distance": float|None, "groups": {...}, "comparable": bool}``.
    A group that cannot be supported on both descriptors is ``None`` and forces
    ``comparable=False`` (unknowns are never collapsed).
    """
    out = {"exact": False, "distance": None, "comparable": False, "groups": {},
           "unavailable_groups": [], "reason": ""}
    if not da or not db:
        out["reason"] = "missing_descriptor"
        return out
    if da.get("record_sha256") and da.get("record_sha256") == db.get("record_sha256"):
        out["exact"] = True
        out["distance"] = 0.0
        out["comparable"] = True
        out["reason"] = "identical_record_digest"
        return out
    if da.get("schema") != SCHEMA or db.get("schema") != SCHEMA:
        out["reason"] = "schema_mismatch"
        return out
    groups: dict[str, float | None] = {}
    # scale
    sc = policy["scale_mm"]
    vals = []
    for k, key in (("mouth_w", "mouth_width_mm"), ("mouth_h", "mouth_height_mm"),
                   ("depth", "depth_mm")):
        a, b = _fin(da.get(key)), _fin(db.get(key))
        if a is None or b is None:
            vals = []
            break
        vals.append(abs(a - b) / float(sc[k]))
    groups["scale"] = max(vals) if vals else None
    # throat: fixed-z forward-branch profiles
    th = policy["throat"]
    ra_r, ra_a, rb_r, rb_a = [], [], [], []
    for z in th["z_targets_mm"]:
        za = da["planes"]["h"]["fixed_z"].get(str(float(z)))
        zb = db["planes"]["h"]["fixed_z"].get(str(float(z)))
        va = da["planes"]["v"]["fixed_z"].get(str(float(z)))
        vb = db["planes"]["v"]["fixed_z"].get(str(float(z)))
        if not (za and zb and va and vb):
            continue
        if not (za["supported"] and zb["supported"] and va["supported"] and vb["supported"]):
            continue
        ra_r.extend([za["halfwidth_mm"], va["halfwidth_mm"]])
        rb_r.extend([zb["halfwidth_mm"], vb["halfwidth_mm"]])
        ra_a.extend([za["wall_angle_deg"], va["wall_angle_deg"]])
        rb_a.extend([zb["wall_angle_deg"], vb["wall_angle_deg"]])
    if len(ra_r) // 2 >= int(th.get("min_common_targets", 2)):
        g1 = _profile_group(ra_r, rb_r, th["halfwidth_mm"], th.get("local_factor", 2.0))
        g2 = _angle_group(ra_a, rb_a, th["angle_deg"], th.get("local_factor", 2.0))
        groups["throat"] = None if (g1 is None or g2 is None) else max(g1, g2)
    else:
        groups["throat"] = None
    # body: 32 normalized stations of H/V/diag halfwidth + shape ratio residuals
    bd = policy["body"]
    pa = [da["planes"][p]["halfwidth_mm"] for p in ("h", "v", "diag")]
    pb = [db["planes"][p]["halfwidth_mm"] for p in ("h", "v", "diag")]
    if all(pa) and all(pb):
        scores = []
        for xa, xb in zip(pa, pb):
            g = _profile_group(xa, xb, bd["halfwidth_mm"], bd.get("local_factor", 2.0))
            if g is None:
                scores = []
                break
            scores.append(g)
        if scores:
            gs = _profile_group(da.get("aspect"), db.get("aspect"), bd["shape"], 2.0)
            gq = _profile_group(da.get("shape_index"), db.get("shape_index"), bd["shape"], 2.0)
            if gs is not None and gq is not None:
                groups["body"] = max(max(scores), gs, gq)
            else:
                groups["body"] = None
        else:
            groups["body"] = None
    else:
        groups["body"] = None
    # rim: last n stations halfwidths and wall angles + rollback mismatch
    rm = policy["rim"]
    n = int(rm.get("n_stations", 6))
    scores_r = []
    for p in ("h", "v", "diag"):
        for field in ("halfwidth_mm", "wall_angle_deg"):
            xa = da["planes"][p].get(field)
            xb = db["planes"][p].get(field)
            if not xa or not xb:
                scores_r = []
                break
            ta = rm["halfwidth_mm"] if field == "halfwidth_mm" else rm["angle_deg"]
            g = _profile_group(xa[-n:], xb[-n:], ta, rm.get("local_factor", 2.0))
            if g is None:
                scores_r = []
                break
            scores_r.append(g)
        if not scores_r:
            break
    if scores_r:
        rb_pen = 0.0 if bool(da.get("rollback")) == bool(db.get("rollback")) else 2.0
        groups["rim"] = max(max(scores_r), rb_pen)
    else:
        groups["rim"] = None
    # asymmetry/symmetry: only collapse when both records declare the same support
    if symmetry_a and symmetry_b and symmetry_a == symmetry_b:
        groups["asym"] = 0.0
    else:
        groups["asym"] = None
    out["groups"] = groups
    missing = [k for k, v in groups.items() if v is None]
    out["unavailable_groups"] = missing
    out["symmetry_ok"] = bool(groups.get("asym") is not None)
    available = [float(v) for k, v in groups.items() if v is not None]
    if not available:
        out["comparable"] = False
        out["reason"] = "no_supported_groups:" + ",".join(missing)
        return out
    out["distance"] = float(max(available))
    out["comparable"] = (len(missing) == 0)
    if missing:
        # Partial geometry still yields a novelty distance on supported groups, but
        # must never collapse to another design (unknown masks stay separate).
        out["reason"] = "unsupported_groups:" + ",".join(missing)
    return out


def acoustic_veto(a: dict | None, b: dict | None, policy: dict) -> tuple[bool, list[str]]:
    """True when measured acoustic differences veto a geometric collapse."""
    if not a or not b:
        return True, ["missing_acoustic_evidence"]
    av = policy["acoustic_veto"]
    reasons = []
    try:
        for plane in ("h", "v"):
            ma, mb = a[f"w1_{plane}"].get("mean_deg"), b[f"w1_{plane}"].get("mean_deg")
            ra, rb = a[f"w1_{plane}"].get("rms_deg"), b[f"w1_{plane}"].get("rms_deg")
            if ma is not None and mb is not None and abs(ma - mb) >= av["mean_deg"]:
                reasons.append(f"{plane}_mean_diff")
            if ra is not None and rb is not None and abs(ra - rb) >= av["rms_deg"]:
                reasons.append(f"{plane}_rms_diff")
        for band in ("hf_8_127", "hf_127_16"):
            for plane in ("h", "v"):
                ma = ((a.get(band) or {}).get(plane) or {}).get("mean_deg")
                mb = ((b.get(band) or {}).get(plane) or {}).get("mean_deg")
                if ma is not None and mb is not None and abs(ma - mb) >= av["hf_mean_deg"]:
                    reasons.append(f"{band}_{plane}_mean_diff")
        for band in ("loading_700_1000", "loading_800_1100"):
            ma = (a.get(band) or {}).get("min_re_z")
            mb = (b.get(band) or {}).get("min_re_z")
            if ma is not None and mb is not None and abs(ma - mb) >= av["loading_re_z"]:
                reasons.append(f"{band}_min_re_diff")
    except Exception:  # noqa: BLE001
        return True, ["acoustic_compare_error"]
    return bool(reasons), reasons


def cvt_vector(desc: dict | None) -> list[float] | None:
    """Frozen 10-feature projection for CVT niches (absolute engineering scales)."""
    if not desc:
        return None
    try:
        fz_h = desc["planes"]["h"]["fixed_z"]["10.0"]
        fz_v = desc["planes"]["v"]["fixed_z"]["10.0"]
        if not (fz_h.get("supported") and fz_v.get("supported")):
            return None
        area = desc.get("areas_mm2") or []
        if len(area) < 32:
            return None
        mid = math.sqrt(max(0.0, area[16]))
        late = math.sqrt(max(0.0, area[27]))
        vals = [desc.get("mouth_width_mm"), desc.get("mouth_height_mm"), desc.get("depth_mm"),
                fz_h.get("halfwidth_mm"), fz_v.get("halfwidth_mm"), mid, late,
                desc.get("aspect")[-1] if desc.get("aspect") else None,
                desc.get("shape_index")[-1] if desc.get("shape_index") else None,
                1.0 if desc.get("rollback") else 0.0]
        if any(v is None or not math.isfinite(float(v)) for v in vals):
            return None
        return [float(v) for v in vals]
    except Exception:  # noqa: BLE001
        return None


def normalized_cvt_vector(desc: dict | None) -> list[float] | None:
    v = cvt_vector(desc)
    if v is None:
        return None
    return [float(x) / float(s) for x, s in zip(v, CVT_FEATURE_SCALES)]


# ------------------------------------------------------------------ extraction

_CFG_CACHE: dict[str, tuple[float, object]] = {}


def _cached_load_config(path: Path):
    from ..config import load_config
    key = str(Path(path).resolve())
    try:
        mtime = Path(path).stat().st_mtime_ns
    except OSError:
        mtime = 0
    hit = _CFG_CACHE.get(key)
    if hit is not None and hit[0] == mtime:
        return hit[1]
    cfg = load_config(path)
    _CFG_CACHE[key] = (mtime, cfg)
    return cfg


def load_design_host(root: Path, run: str, design_hash: str) -> dict:
    """Resolve cfg/design for one stored occurrence without touching shared caches."""
    from ..types import Design

    root = Path(root)
    ddir = root / run / "designs" / design_hash
    if not (ddir / "design.json").is_file():
        # verify tier stores designs under <run>/verify/designs/<hash>
        alt = root / run / "verify" / "designs" / design_hash
        if (alt / "design.json").is_file():
            ddir = alt
    if not (ddir / "design.json").is_file():
        return {"error": "missing_design.json", "design_dir": str(ddir)}
    cfg_file = None
    base = root / run
    for p in (base / "config.yaml", base / "verify" / "config.yaml",
              base.parent / "config.yaml"):
        if p.is_file():
            cfg_file = p
            break
    if cfg_file is None:
        return {"error": "missing_config.yaml", "design_dir": str(ddir)}
    try:
        cfg = _cached_load_config(cfg_file)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"config_load: {type(exc).__name__}: {str(exc)[:200]}",
                "config_file": str(cfg_file)}
    try:
        dj = json.loads((ddir / "design.json").read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        return {"error": f"design_json: {type(exc).__name__}: {str(exc)[:200]}"}
    params = dj.get("params") or {}
    fam = str(dj.get("family") or getattr(cfg, "family", "") or "UNKNOWN")
    try:
        design = Design(fam, dict(params))
    except Exception as exc:  # noqa: BLE001
        return {"error": f"design_construct: {type(exc).__name__}: {str(exc)[:200]}"}
    gen = dj.get("generator") or getattr(cfg, "generator", None) or {}
    gen_type = ((gen.get("rows") or {}).get("type") if isinstance(gen, dict) else None)
    return {"error": None, "cfg": cfg, "design": design, "design_hash": design.hash(),
            "family": fam, "generator_type": gen_type, "config_file": str(cfg_file),
            "design_dir": str(ddir)}


def extract_one(root: Path, row: dict, *, targets: list[float] | None = None) -> dict:
    """Extract one geometry descriptor; typed refusal/error without fallback."""
    from ..geometry.record import RecordRefusal, record_for_design

    host = load_design_host(root, str(row["run"]), str(row["design_hash"]))
    out = {"key": row.get("key"), "run": row.get("run"), "design_hash": row.get("design_hash"),
           "family": row.get("family"), "status": "error", "reason": "",
           "record_sha256": None, "descriptor": None}
    if host.get("error"):
        out["reason"] = host["error"]
        return out
    if host.get("design_hash") != row.get("design_hash"):
        out["reason"] = f"design_hash_mismatch:{host.get('design_hash')}!={row.get('design_hash')}"
        return out
    out["family"] = host.get("family")
    out["generator_type"] = host.get("generator_type")
    try:
        rec = record_for_design(host["design"], host["cfg"])
    except RecordRefusal as exc:
        out["status"] = "refused"
        out["reason"] = f"RecordRefusal:{exc.reason}"
        out["message"] = str(exc)[:300]
        return out
    except Exception as exc:  # noqa: BLE001
        out["status"] = "error"
        out["reason"] = f"record_error:{type(exc).__name__}:{str(exc)[:200]}"
        return out
    try:
        desc = record_descriptor(rec, design_hash=str(row.get("design_hash")),
                                 family=str(host.get("family") or ""),
                                 generator_type=host.get("generator_type"))
    except Exception as exc:  # noqa: BLE001
        out["status"] = "error"
        out["reason"] = f"descriptor_error:{type(exc).__name__}:{str(exc)[:200]}"
        return out
    out.update({"status": "ok", "reason": "", "record_sha256": desc.get("record_sha256"),
                "descriptor": desc})
    return out


def descriptor_digest(entries: list[dict]) -> str:
    h = hashlib.sha256()
    for e in sorted(entries, key=lambda x: (str(x.get("key")), str(x.get("design_hash")))):
        h.update(json.dumps({"key": e.get("key"), "design_hash": e.get("design_hash"),
                             "status": e.get("status"), "reason": e.get("reason"),
                             "record_sha256": e.get("record_sha256")},
                            sort_keys=True, separators=(",", ":")).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()
