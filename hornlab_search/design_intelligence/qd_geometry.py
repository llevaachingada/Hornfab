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

SCHEMA = "qd-geometry-v2"
BOUNDARY_EPS = 1e-6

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
        "redundancy_threshold": 1.0, "boundary_eps": BOUNDARY_EPS,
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
        "redundancy_threshold": 1.0, "boundary_eps": BOUNDARY_EPS,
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
        "redundancy_threshold": 1.0, "boundary_eps": BOUNDARY_EPS,
        "acoustic_veto": {"mean_deg": 3.0, "rms_deg": 1.5, "hf_mean_deg": 5.0,
                           "loading_re_z": 0.12},
    },
}

#: Frozen CVT feature scales (engineering scales, in the feature's own unit).
CVT_FEATURE_NAMES = ("terminal_w_mm", "terminal_h_mm", "depth_mm", "throat_h_z10_mm",
                     "throat_v_z10_mm", "body_sqrt_area_mid_mm", "body_sqrt_area_late_mm",
                     "terminal_aspect", "terminal_shape_index", "rollback")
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
    """Forward-branch radius/angle at fixed physical z; strict prefix, no rollback crossing."""
    z = mer[:, 2]
    r = np.hypot(mer[:, 0], mer[:, 1])
    # Strict forward prefix: stop at the first station where z decreases (reversal).
    end = len(z) - 1
    for i in range(1, len(z)):
        if z[i] < z[i - 1] - 1e-9:
            end = i - 1
            break
    zf = z[:end + 1]
    rf = r[:end + 1]
    if len(zf) >= 2:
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
                      generator_type: str | None = None, span: str | None = None,
                      symmetry: str | None = None, source_exit_radius_mm: float | None = None,
                      source_exit_angle_deg: float | None = None,
                      construction_label: str | None = None,
                      parent_id: str | None = None,
                      recipe_type: str | None = None) -> dict:
    """Compact JSON-serialisable descriptor from a SurfaceRecord (terminal-rim semantics)."""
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
    # Terminal-rim quantities use the last canonical station, never the global maximum.
    term_w = _fin(2.0 * planes["h"]["halfwidth_mm"][-1]) if planes["h"]["halfwidth_mm"] else None
    term_h = _fin(2.0 * planes["v"]["halfwidth_mm"][-1]) if planes["v"]["halfwidth_mm"] else None
    term_aspect = _fin(aspect[-1]) if aspect else None
    term_shape = _fin(shape[-1]) if shape else None
    term_area = _fin(area[-1]) if area else None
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
        "span": (str(span).lower() if span else "unknown"),
        "symmetry": (str(symmetry).lower() if symmetry else "unknown"),
        "source_exit_radius_mm": _fin(source_exit_radius_mm),
        "source_exit_angle_deg": _fin(source_exit_angle_deg),
        "construction_label": construction_label,
        "parent_id": parent_id,
        "recipe_type": recipe_type,
        "mouth_width_mm": _fin(d.get("mouth_width_mm")),
        "mouth_height_mm": _fin(d.get("mouth_height_mm")),
        "depth_mm": _fin(d.get("depth_mm")),
        "terminal_width_mm": term_w,
        "terminal_height_mm": term_h,
        "terminal_area_mm2": term_area,
        "terminal_aspect": term_aspect,
        "terminal_shape_index": term_shape,
        "mouth_area_mm2": _fin(d.get("mouth_area_mm2", term_area)),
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
                      symmetry_a: str | None = None, symmetry_b: str | None = None) -> dict:
    """Grouped normalized dissimilarity between two realized descriptors.

    ``Dg = max(group normalized residuals)``; it is a dissimilarity, not a metric.
    A missing group yields ``comparable=False`` (unknowns never collapse).  Exact
    equivalence additionally requires identical span, symmetry and source exit identity.
    """
    out = {"exact": False, "distance": None, "comparable": False, "groups": {},
           "unavailable_groups": [], "reason": "", "symmetry_ok": False, "source_ok": False,
           "span_ok": False, "boundary_eps": float(policy.get("boundary_eps", BOUNDARY_EPS))}
    if not da or not db:
        out["reason"] = "missing_descriptor"
        return out
    sym_a = symmetry_a if symmetry_a is not None else da.get("symmetry")
    sym_b = symmetry_b if symmetry_b is not None else db.get("symmetry")
    sym_ok = bool(sym_a and sym_b and str(sym_a).lower() == str(sym_b).lower())
    span_ok = bool(da.get("span") and db.get("span") and str(da.get("span")).lower() == str(db.get("span")).lower()
                   and str(da.get("span")).lower() == "quarter")
    src_a = (_fin(da.get("source_exit_radius_mm")), _fin(da.get("source_exit_angle_deg")))
    src_b = (_fin(db.get("source_exit_radius_mm")), _fin(db.get("source_exit_angle_deg")))
    source_ok = bool(src_a[0] is not None and src_b[0] is not None
                     and src_a[1] is not None and src_b[1] is not None
                     and src_a == src_b)
    out["symmetry_ok"] = sym_ok
    out["source_ok"] = source_ok
    out["span_ok"] = span_ok
    if da.get("schema") != SCHEMA or db.get("schema") != SCHEMA:
        out["reason"] = "schema_mismatch"
        return out
    if (da.get("record_sha256") and da.get("record_sha256") == db.get("record_sha256")
            and sym_ok and span_ok and source_ok):
        out["exact"] = True
        out["distance"] = 0.0
        out["comparable"] = True
        out["groups"] = {"scale": 0.0, "throat": 0.0, "body": 0.0, "rim": 0.0,
                         "asym": 0.0, "source": 0.0}
        out["reason"] = "identical_record_digest_and_identity"
        return out
    groups: dict[str, float | None] = {}
    # scale (terminal-rim metrics; global max is not a mouth equivalence measure)
    sc = policy["scale_mm"]
    vals = []
    for k, key in (("mouth_w", "terminal_width_mm"), ("mouth_h", "terminal_height_mm"),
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
    groups["asym"] = 0.0 if sym_ok else None
    # source identity: same exit radius and angle (hard no-collapse if unknown/mismatch)
    groups["source"] = 0.0 if source_ok else None
    if not span_ok:
        groups["span"] = None
    else:
        groups["span"] = 0.0
    out["groups"] = groups
    missing = [k for k, v in groups.items() if v is None]
    out["unavailable_groups"] = missing
    available = [float(v) for k, v in groups.items() if v is not None]
    if not available:
        out["comparable"] = False
        out["reason"] = "no_supported_groups:" + ",".join(missing)
        return out
    out["distance"] = float(max(available))
    out["comparable"] = (len(missing) == 0)
    if missing:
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
        vals = [desc.get("terminal_width_mm"), desc.get("terminal_height_mm"), desc.get("depth_mm"),
                fz_h.get("halfwidth_mm"), fz_v.get("halfwidth_mm"), mid, late,
                desc.get("terminal_aspect"), desc.get("terminal_shape_index"),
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
    # Scope/provenance metadata from stored mesh_meta and config/design (read-only).
    mesh_meta = {}
    mm_path = ddir / "mesh_meta.json"
    if mm_path.is_file():
        try:
            mesh_meta = json.loads(mm_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            mesh_meta = {}
    gmeta = ((mesh_meta.get("grid") or {}).get("meta") or {}) if isinstance(mesh_meta, dict) else {}
    gspan = ((mesh_meta.get("grid") or {}).get("row_span") if isinstance(mesh_meta, dict) else None)
    brief = getattr(cfg, "brief", None) or {}
    driver = brief.get("driver") or {}
    span = gmeta.get("row_span") or gmeta.get("span") or gspan
    if not span:
        quarter = gmeta.get("quarter")
        span = "quarter" if quarter is True else None
    if not span and isinstance(gen, dict):
        span = gen.get("span")
    if not span:
        quad = str(getattr(getattr(cfg, "mesh", None), "quadrants", "") or "")
        span = {"1": "quarter", "2": "half", "4": "full"}.get(quad)
    symmetry = brief.get("symmetry") or gmeta.get("symmetry_plane")
    source_exit = driver.get("exit_radius_mm")
    source_angle = driver.get("exit_angle_deg", gmeta.get("source_auto_angle_deg"))
    recipe_meta = gen.get("recipe_meta") if isinstance(gen, dict) else None
    parent_id = gmeta.get("parent_id") or (recipe_meta.get("parent_id") if isinstance(recipe_meta, dict) else None)
    construction_label = gmeta.get("construction_label") or (recipe_meta.get("construction_label") if isinstance(recipe_meta, dict) else None)
    if not construction_label and isinstance(gen, dict):
        construction_label = gen.get("construction_label")
    recipe_type = ((gen.get("rows") or {}).get("type") if isinstance(gen, dict) else None) or gmeta.get("rows_type")
    return {"error": None, "cfg": cfg, "design": design, "design_hash": design.hash(),
            "family": fam, "generator_type": gen_type, "config_file": str(cfg_file),
            "design_dir": str(ddir), "span": span, "symmetry": symmetry,
            "source_exit_radius_mm": source_exit, "source_exit_angle_deg": source_angle,
            "construction_label": construction_label, "parent_id": parent_id,
            "recipe_type": recipe_type, "mesh_meta": mesh_meta}


def extract_one(root: Path, row: dict, *, targets: list[float] | None = None) -> dict:
    """Extract one geometry descriptor; typed refusal/error without fallback."""
    from ..geometry.record import RecordRefusal, record_for_design

    host = load_design_host(root, str(row["run"]), str(row["design_hash"]))
    out = {"key": row.get("key"), "run": row.get("run"), "design_hash": row.get("design_hash"),
           "family": row.get("family"), "status": "error", "reason": "",
           "record_sha256": None, "descriptor": None, "span": None, "symmetry": None,
           "source_exit_radius_mm": None, "source_exit_angle_deg": None,
           "construction_label": None, "parent_id": None, "recipe_type": None}
    if host.get("error"):
        out["reason"] = host["error"]
        return out
    if host.get("design_hash") != row.get("design_hash"):
        out["reason"] = f"design_hash_mismatch:{host.get('design_hash')}!={row.get('design_hash')}"
        return out
    out["family"] = host.get("family")
    out["generator_type"] = host.get("generator_type")
    span = host.get("span") or "unknown"
    symmetry = (row.get("symmetry") or host.get("symmetry") or "unknown")
    source_exit = row.get("driver_exit_radius_mm")
    if source_exit is None:
        source_exit = host.get("source_exit_radius_mm")
    source_angle = host.get("source_exit_angle_deg")
    out.update({"span": span, "symmetry": symmetry,
                "source_exit_radius_mm": source_exit,
                "source_exit_angle_deg": source_angle,
                "construction_label": host.get("construction_label"),
                "parent_id": host.get("parent_id"), "recipe_type": host.get("recipe_type")})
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
                                 generator_type=host.get("generator_type"),
                                 span=str(span), symmetry=str(symmetry),
                                 source_exit_radius_mm=source_exit,
                                 source_exit_angle_deg=source_angle,
                                 construction_label=host.get("construction_label"),
                                 parent_id=host.get("parent_id"),
                                 recipe_type=host.get("recipe_type"))
    except Exception as exc:  # noqa: BLE001
        out["status"] = "error"
        out["reason"] = f"descriptor_error:{type(exc).__name__}:{str(exc)[:200]}"
        return out
    out["record_sha256"] = desc.get("record_sha256")
    out["descriptor"] = desc
    if str(span).lower() != "quarter":
        out["status"] = "unsupported_scope"
        out["reason"] = f"span_{span}"
        return out
    if not symmetry or str(symmetry).lower() == "unknown":
        out["status"] = "unsupported_scope"
        out["reason"] = "symmetry_unknown"
        return out
    out.update({"status": "ok", "reason": ""})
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
