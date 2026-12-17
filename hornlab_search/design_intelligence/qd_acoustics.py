"""QD archive elite selection - indexed acoustic census and raw replay.

Additive, read-only sidecar for the QD archive handoff (2026-12-16).  Nothing here
writes an archive, changes a score identity or calls a solver.  Indexed columns come
from the Explorer live/snapshot occurrence rows (``curves_blob``/``features_blob``) and
are a *screening* view only.  The raw ``response.npz`` replay uses the repository's own
``metrics.home_measurement.measure_home`` kernel and is the authoritative acoustic view
for selected rows and nearest competitors.
"""
from __future__ import annotations

import hashlib
import json
import math
import zlib
from pathlib import Path

import numpy as np

SCHEMA = "qd-acoustics-v1"
INDEX_ARRAYS = ("ml_h", "ml_v", "ml_h_cens", "ml_v_cens", "cut_out_h", "cut_out_v",
                "fdi", "lobe_out", "islands", "re_z")

STATUS_VALID = "valid"
STATUS_CENSORED = "censored"
STATUS_MISSING = "missing"
STATUS_UNSUPPORTED = "unsupported"

#: Exact shared stored bins of the 36 mm 10 m home/landscape 8 kHz grids (g500 24-bin and
#: addf 18-bin).  A common-band view restricts both grids to these actual bins; it is a
#: secondary comparison protocol, never a replacement for each context's native W1 ranking.
COMMON_BAND_ID = "common_18bin_250_8000_v1"
COMMON_BAND_FREQS = (250.0, 315.0, 400.0, 500.0, 643.33, 827.75, 1065.04, 1370.35, 1763.18,
                     2268.63, 2573.0, 2918.96, 3311.0, 3755.72, 4260.0, 4832.36, 6217.63, 8000.0)


def _match_common_indices(freqs: np.ndarray, common=COMMON_BAND_FREQS) -> list[int] | None:
    out = []
    for cf in common:
        idx = int(np.argmin(np.abs(freqs - cf)))
        if abs(float(freqs[idx]) - cf) > 1e-4 * max(1.0, cf):
            return None
        out.append(idx)
    return out


def common_band_w1(freqs: np.ndarray, ml_h, cens_h, ml_v, cens_v, profile: dict) -> dict:
    """Common-band W1 view on the exact shared stored bins (same kernel, boundary interp)."""
    idx = _match_common_indices(np.asarray(freqs, dtype=float))
    out = {"protocol_id": COMMON_BAND_ID, "status": STATUS_UNSUPPORTED,
           "reason": "", "freqs_hz": list(COMMON_BAND_FREQS)}
    if idx is None:
        out["reason"] = "grid_does_not_contain_all_common_bins"
        return out
    f = np.asarray([COMMON_BAND_FREQS[i] for i in range(len(COMMON_BAND_FREQS))], dtype=float)
    wh = np.asarray(ml_h, dtype=float)[idx]
    wv = np.asarray(ml_v, dtype=float)[idx]
    ch = np.asarray(cens_h, dtype=float)[idx]
    cv = np.asarray(cens_v, dtype=float)[idx]
    h = plane_screen(f, wh, ch, profile["h"]["band_lo_hz"], profile["h"]["band_hi_hz"])
    v = plane_screen(f, wv, cv, profile["v"]["band_lo_hz"], profile["v"]["band_hi_hz"])
    h["window_miss_deg"] = window_miss(h["mean_deg"], profile["h"]["angle_lo_deg"],
                                      profile["h"]["angle_hi_deg"])
    v["window_miss_deg"] = window_miss(v["mean_deg"], profile["v"]["angle_lo_deg"],
                                      profile["v"]["angle_hi_deg"])
    out.update({"status": STATUS_VALID if (h["status"] == STATUS_VALID and v["status"] == STATUS_VALID)
                else STATUS_CENSORED, "w1_h": h, "w1_v": v})
    return out


def _trapz(y, x):
    fn = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    return float(fn(np.asarray(y, dtype=float), np.asarray(x, dtype=float)))


def decode_curves(blob) -> dict | None:
    if not blob:
        return None
    try:
        raw = zlib.decompress(blob).decode("utf-8")
        obj = json.loads(raw)
    except (OSError, ValueError, zlib.error):
        return None
    if not isinstance(obj, dict) or not obj.get("freqs_hz"):
        return None
    return obj


def decode_features(blob, features_json) -> tuple[dict | None, dict]:
    """Decode the feature matrix; returns (matrix_by_name, metadata)."""
    meta = features_json if isinstance(features_json, dict) else {}
    if isinstance(features_json, str):
        try:
            meta = json.loads(features_json)
        except ValueError:
            meta = {}
    names = meta.get("arrays") if isinstance(meta, dict) else None
    n_freqs = int(meta.get("n_freqs") or 0) if isinstance(meta, dict) else 0
    if not blob or not names or n_freqs <= 0:
        return None, meta if isinstance(meta, dict) else {}
    try:
        raw = zlib.decompress(blob)
    except zlib.error:
        return None, meta if isinstance(meta, dict) else {}
    if len(raw) != len(names) * n_freqs * 8:
        return None, meta if isinstance(meta, dict) else {}
    arr = np.frombuffer(raw, dtype="<f8").reshape(len(names), n_freqs).astype(float)
    return {str(n): arr[i] for i, n in enumerate(names)}, (meta if isinstance(meta, dict) else {})


def decode_indexed(row: dict) -> dict | None:
    """Return decoded indexed arrays for an occurrence dict."""
    curves = decode_curves(row.get("curves_blob"))
    feats, meta = decode_features(row.get("features_blob"), row.get("features_json"))
    if curves is None or feats is None:
        return None
    freqs = np.asarray(curves.get("freqs_hz"), dtype=float)
    n = len(freqs)
    if any(len(v) != n for v in feats.values()):
        return None
    return {"freqs_hz": freqs, "curves": curves, "features": feats, "meta": meta}


def _band(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (freqs >= lo - 1e-6) & (freqs <= hi + 1e-6)


def plane_screen(freqs: np.ndarray, widths: np.ndarray, censored: np.ndarray,
                 lo_hz: float, hi_hz: float, *, max_gap_oct: float = 0.5,
                 edge_tol_oct: float = 0.5, min_bins: int = 3) -> dict:
    """W1 plane statistics reconstructed from indexed per-bin first -6 dB widths.

    Reproduces ``metrics.home_measurement.measure_plane`` support and weighting on the
    indexed width curves: the whole stored grid must bracket both band edges, all full
    log-frequency gaps must be <= ``max_gap_oct``, only a missing boundary width is
    interpolated (log2 f, from its two real neighbours), and the statistics are a
    log-frequency trapezoid centred on the series' first width (so a constant series has
    zero RMS).  Censored/non-finite bins are typed, never silently filled.
    """
    lo, hi = float(lo_hz), float(hi_hz)
    f_all = np.asarray(freqs, dtype=float)
    w_all = np.asarray(widths, dtype=float)
    c_all = np.asarray(censored, dtype=float)
    n_all = int(f_all.size)
    out = {"status": STATUS_UNSUPPORTED, "band_lo_hz": lo, "band_hi_hz": hi,
           "n_in_band_bins": 0, "n_grid_bins": 0, "n_censored_bins": 0,
           "mean_deg": None, "rms_deg": None, "largest_abs_residual_deg": None,
           "largest_abs_residual_hz": None, "edge_gap_lo_oct": None, "edge_gap_hi_oct": None,
           "max_internal_gap_oct": None, "interpolated_edges": [False, False],
           "reason": "", "bin_freqs_hz": [], "bin_widths_deg": []}
    if n_all < 2:
        out["reason"] = "fewer than two stored frequency bins"
        return out
    close = lambda x, y: abs(float(x) - float(y)) <= 1e-9 * max(1.0, abs(float(x)), abs(float(y)))
    i_lo = int(np.searchsorted(f_all, lo, side="left"))
    left_exact = i_lo < n_all and close(f_all[i_lo], lo)
    if left_exact:
        left_idx = first_in = i_lo
    else:
        left_idx, first_in = i_lo - 1, i_lo
        if left_idx < 0 or first_in >= n_all:
            out["reason"] = "grid_does_not_bracket_lower_edge"
            return out
    i_hi = int(np.searchsorted(f_all, hi, side="left"))
    right_exact = i_hi < n_all and close(f_all[i_hi], hi)
    if right_exact:
        right_idx = last_in = i_hi
    else:
        right_idx, last_in = i_hi, i_hi - 1
        if right_idx >= n_all or last_in < 0:
            out["reason"] = "grid_does_not_bracket_upper_edge"
            return out
    if first_in > last_in:
        out["reason"] = "no_real_bin_in_band"
        return out
    n_in = int(last_in - first_in + 1)
    out["n_in_band_bins"] = n_in
    if n_in < int(min_bins):
        out["reason"] = f"only_{n_in}_real_bins_min_{min_bins}"
        return out
    segment = f_all[left_idx:right_idx + 1]
    gaps = np.diff(np.log2(segment))
    max_full_gap = float(gaps.max()) if gaps.size else 0.0
    in_band = f_all[first_in:last_in + 1]
    internal_gaps = np.diff(np.log2(in_band))
    max_internal = float(internal_gaps.max()) if internal_gaps.size else 0.0
    edge_lo = 0.0 if left_exact else float(math.log2(float(in_band[0]) / lo))
    edge_hi = 0.0 if right_exact else float(math.log2(hi / float(in_band[-1])))
    out.update({"edge_gap_lo_oct": edge_lo, "edge_gap_hi_oct": edge_hi,
                "max_internal_gap_oct": max_internal,
                "interpolated_edges": [not left_exact, not right_exact]})
    if max_full_gap > float(max_gap_oct) * (1.0 + 1e-12):
        out["reason"] = f"full_gap_{max_full_gap:.3f}_oct_exceeds_{max_gap_oct:g}"
        return out
    seg_c = c_all[left_idx:right_idx + 1]
    seg_w = w_all[left_idx:right_idx + 1]
    ncen_seg = int(np.sum((seg_c != 0) | ~np.isfinite(seg_w)))
    out["n_censored_bins"] = ncen_seg
    if ncen_seg:
        out["status"] = STATUS_CENSORED
        out["reason"] = "censored_or_nonfinite_in_or_bracket_band"
        return out
    grid_f = []
    grid_w = []
    if not left_exact:
        t = ((math.log2(lo) - math.log2(float(f_all[left_idx]))) /
             (math.log2(float(f_all[first_in])) - math.log2(float(f_all[left_idx]))))
        wl = float(w_all[left_idx] + t * (w_all[first_in] - w_all[left_idx]))
        grid_f.append(lo)
        grid_w.append(wl)
    for idx in range(first_in, last_in + 1):
        grid_f.append(float(f_all[idx]))
        grid_w.append(float(w_all[idx]))
    if not right_exact:
        t = ((math.log2(hi) - math.log2(float(f_all[last_in]))) /
             (math.log2(float(f_all[right_idx])) - math.log2(float(f_all[last_in]))))
        wr = float(w_all[last_in] + t * (w_all[right_idx] - w_all[last_in]))
        grid_f.append(hi)
        grid_w.append(wr)
    gf = np.asarray(grid_f, dtype=float)
    gw = np.asarray(grid_w, dtype=float)
    d = np.diff(np.log2(gf))
    if d.size == 0 or np.any(d <= 0.0):
        out["reason"] = "clipped_grid_not_strictly_increasing"
        return out
    wts = np.zeros_like(gf)
    wts[:-1] += d / 2.0
    wts[1:] += d / 2.0
    wts /= float(d.sum())
    base = float(gw[0])
    delta = gw - base
    mean_delta = float(np.dot(wts, delta))
    mu = float(base + mean_delta)
    residual = delta - mean_delta
    var = float(np.dot(wts, residual * residual))
    if var < 0.0 and var > -1e-15:
        var = 0.0
    rms = math.sqrt(max(0.0, var))
    j = int(np.argmax(np.abs(residual)))
    out.update({"status": STATUS_VALID, "n_grid_bins": int(len(gf)), "mean_deg": mu,
                "rms_deg": rms, "largest_abs_residual_deg": float(abs(residual[j])),
                "largest_abs_residual_hz": float(gf[j]),
                "bin_freqs_hz": [float(x) for x in gf],
                "bin_widths_deg": [float(x) for x in gw]})
    return out


def window_miss(mean_deg: float | None, lo_deg: float, hi_deg: float) -> float | None:
    if mean_deg is None:
        return None
    return float(max(0.0, lo_deg - mean_deg, mean_deg - hi_deg))


def hf_band_screen(freqs: np.ndarray, widths: np.ndarray, censored: np.ndarray,
                   lo_hz: float, hi_hz: float, angle_lo: float | None = None,
                   angle_hi: float | None = None) -> dict:
    """HF extension at actual stored bins strictly above lo_hz up to hi_hz; never extrapolated."""
    m = (freqs > lo_hz + 1e-6) & (freqs <= hi_hz + 1e-6)
    idx = np.flatnonzero(m)
    out = {"status": STATUS_UNSUPPORTED, "band_lo_hz": float(lo_hz), "band_hi_hz": float(hi_hz),
           "n_bins": int(len(idx)), "n_censored_bins": 0, "min_deg": None, "max_deg": None,
           "mean_deg": None, "rms_deg": None, "max_abs_step_deg": None,
           "worst_window_excursion_deg": None, "min_hz": None, "max_hz": None,
           "reason": ""}
    if len(idx) == 0:
        out["reason"] = "no_stored_bins_in_band"
        return out
    f = freqs[idx]
    w = widths[idx]
    c = censored[idx]
    ncen = int(np.sum((c != 0) | ~np.isfinite(w)))
    out.update({"n_censored_bins": ncen, "min_hz": float(f[0]), "max_hz": float(f[-1])})
    if ncen:
        out["status"] = STATUS_CENSORED
        out["reason"] = "censored_or_nonfinite_hf_bin"
        return out
    mean = float(np.mean(w))
    rms = float(np.sqrt(np.mean((w - mean) ** 2)))
    steps = np.abs(np.diff(w)) if len(w) > 1 else np.array([0.0])
    worst_exc = None
    if angle_lo is not None and angle_hi is not None:
        worst_exc = float(max(0.0, np.max(angle_lo - w), np.max(w - angle_hi)))
    out.update({"status": STATUS_VALID, "min_deg": float(np.min(w)), "max_deg": float(np.max(w)),
                "mean_deg": mean, "rms_deg": rms,
                "max_abs_step_deg": float(np.max(steps)),
                "worst_window_excursion_deg": worst_exc})
    return out


def loading_screen(freqs: np.ndarray, re_z: np.ndarray, lo_hz: float, hi_hz: float) -> dict:
    """Sparse indexed Re(z_throat) summary; Im(z) needs raw replay."""
    m = _band(freqs, lo_hz, hi_hz) & np.isfinite(re_z)
    idx = np.flatnonzero(m)
    out = {"band_lo_hz": float(lo_hz), "band_hi_hz": float(hi_hz), "n_bins": int(len(idx)),
           "min_re_z": None, "mean_re_z": None, "max_re_z": None, "span_hz": None,
           "status": STATUS_UNSUPPORTED, "reason": "", "im_z_available": False}
    if len(idx) == 0:
        out["reason"] = "no_finite_re_z_in_band"
        return out
    v = re_z[idx]
    out.update({"status": STATUS_VALID, "min_re_z": float(np.min(v)),
                "mean_re_z": float(np.mean(v)), "max_re_z": float(np.max(v)),
                "span_hz": float(freqs[idx[-1]] - freqs[idx[0]])})
    return out


def offaxis_screen(freqs: np.ndarray, feats: dict, lo_hz: float, hi_hz: float) -> dict:
    m = _band(freqs, lo_hz, hi_hz)
    out = {"n_bins": int(np.sum(m)), "di_mean_db": None, "di_slope_db_per_dec": None,
           "cut_out_h_max_db": None, "cut_out_v_max_db": None,
           "lobe_out_max_db": None, "islands_max": None, "islands_sum": None}
    n = int(np.sum(m))
    if n == 0:
        return out
    f = freqs[m]
    di = feats.get("fdi")
    if di is not None and np.all(np.isfinite(di[m])) and n >= 2:
        y = di[m]
        out["di_mean_db"] = float(np.mean(y))
        x = np.log2(f)
        if x[-1] > x[0]:
            out["di_slope_db_per_dec"] = float(np.polyfit(x, y, 1)[0])
    for key, name in (("cut_out_h", "cut_out_h_max_db"), ("cut_out_v", "cut_out_v_max_db"),
                      ("lobe_out", "lobe_out_max_db")):
        v = feats.get(key)
        if v is not None:
            yy = v[m]
            yy = yy[np.isfinite(yy)]
            if len(yy):
                out[name] = float(np.max(yy))
    isl = feats.get("islands")
    if isl is not None:
        yy = isl[m]
        yy = yy[np.isfinite(yy)]
        if len(yy):
            out["islands_max"] = float(np.max(yy))
            out["islands_sum"] = float(np.sum(yy))
    return out


def indexed_metrics(row: dict, policy: dict) -> dict | None:
    """Screening metrics for one occurrence row using the frozen policy profile."""
    dec = decode_indexed(row)
    if dec is None:
        return None
    freqs = dec["freqs_hz"]
    feats = dec["features"]
    prof = policy["profile"]
    h = plane_screen(freqs, feats["ml_h"], feats["ml_h_cens"],
                     prof["h"]["band_lo_hz"], prof["h"]["band_hi_hz"])
    v = plane_screen(freqs, feats["ml_v"], feats["ml_v_cens"],
                     prof["v"]["band_lo_hz"], prof["v"]["band_hi_hz"])
    # Window miss for the declared allowed angle window.
    h["window_miss_deg"] = window_miss(h["mean_deg"], prof["h"]["angle_lo_deg"],
                                      prof["h"]["angle_hi_deg"])
    v["window_miss_deg"] = window_miss(v["mean_deg"], prof["v"]["angle_lo_deg"],
                                      prof["v"]["angle_hi_deg"])
    out = {
        "schema": SCHEMA,
        "freqs_n": int(len(freqs)),
        "freq_min_hz": float(freqs[0]) if len(freqs) else None,
        "freq_max_hz": float(freqs[-1]) if len(freqs) else None,
        "w1_h": h, "w1_v": v,
        "hf_8_127": {"h": hf_band_screen(freqs, feats["ml_h"], feats["ml_h_cens"], 8000.0, 12700.0,
                                         prof["h"]["angle_lo_deg"], prof["h"]["angle_hi_deg"]),
                     "v": hf_band_screen(freqs, feats["ml_v"], feats["ml_v_cens"], 8000.0, 12700.0,
                                         prof["v"]["angle_lo_deg"], prof["v"]["angle_hi_deg"])},
        "hf_127_16": {"h": hf_band_screen(freqs, feats["ml_h"], feats["ml_h_cens"], 12700.0, 16000.0,
                                          prof["h"]["angle_lo_deg"], prof["h"]["angle_hi_deg"]),
                      "v": hf_band_screen(freqs, feats["ml_v"], feats["ml_v_cens"], 12700.0, 16000.0,
                                          prof["v"]["angle_lo_deg"], prof["v"]["angle_hi_deg"])},
        "loading_700_1000": loading_screen(freqs, feats["re_z"], 700.0, 1000.0),
        "loading_800_1100": loading_screen(freqs, feats["re_z"], 800.0, 1100.0),
        "offaxis": offaxis_screen(freqs, feats, prof["h"]["band_lo_hz"], prof["h"]["band_hi_hz"]),
        "common_band": common_band_w1(freqs, feats["ml_h"], feats["ml_h_cens"], feats["ml_v"],
                                      feats["ml_v_cens"], prof),
    }
    fm = float(freqs[-1]) if len(freqs) else 0.0
    h16 = out["hf_127_16"]["h"]["status"] == STATUS_VALID
    v16 = out["hf_127_16"]["v"]["status"] == STATUS_VALID
    h12 = out["hf_8_127"]["h"]["status"] == STATUS_VALID
    v12 = out["hf_8_127"]["v"]["status"] == STATUS_VALID
    if fm >= 15500.0 and h16 and v16:
        out["evidence_tier"] = "verified_16k"
    elif fm >= 12500.0 and (h12 or v12):
        out["evidence_tier"] = "provisional_12k7"
    elif fm >= 7800.0 and h["status"] == STATUS_VALID and v["status"] == STATUS_VALID:
        out["evidence_tier"] = "provisional_8k"
    else:
        out["evidence_tier"] = "incomplete"
    return out


# ------------------------------------------------------------------ raw replay

def _plane_from_measurement(plane) -> dict:
    return {
        "status": plane.status, "reason": plane.reason,
        "mean_deg": plane.mean.value, "mean_status": plane.mean.status,
        "rms_deg": plane.rms.value, "rms_status": plane.rms.status,
        "miss_deg": plane.miss.value, "miss_status": plane.miss.status,
        "largest_abs_residual_deg": plane.largest_abs_residual.value,
        "largest_abs_residual_hz": plane.largest_abs_residual_hz,
        "n_bins_used": plane.n_bins_used, "n_censored_bins": plane.n_censored_bins,
        "multilobe": plane.multilobe, "island_count": plane.island_count,
        "support": {
            "status": plane.support.status, "reason": plane.support.reason,
            "band_lo_hz": plane.support.band_lo_hz, "band_hi_hz": plane.support.band_hi_hz,
            "n_in_band_bins": plane.support.n_in_band_bins,
            "n_grid_bins": plane.support.n_grid_bins,
            "max_internal_gap_oct": plane.support.max_internal_gap_oct,
            "edge_gap_oct": list(plane.support.edge_gap_oct),
            "interpolated_edges": list(plane.support.interpolated_edges),
        },
        "bin_freqs_hz": list(plane.bin_freqs_hz),
        "bin_widths_deg": list(plane.bin_widths_deg),
        "bin_statuses": list(plane.bin_statuses),
    }


def complex_z_stats(freqs: np.ndarray, z: np.ndarray, lo_hz: float, hi_hz: float) -> dict:
    m = _band(freqs, lo_hz, hi_hz)
    out = {"band_lo_hz": float(lo_hz), "band_hi_hz": float(hi_hz), "n_bins": int(np.sum(m)),
           "min_re_z": None, "mean_re_z": None, "max_re_z": None,
           "max_abs_im_z": None, "min_im_z": None, "max_im_z": None,
           "first_re_z": None, "last_re_z": None, "status": STATUS_UNSUPPORTED}
    if not np.any(m):
        return out
    zz = np.asarray(z, dtype=complex)[m]
    if not np.all(np.isfinite(zz.real)) or not np.all(np.isfinite(zz.imag)):
        out["status"] = STATUS_MISSING
        return out
    re = zz.real
    im = zz.imag
    out.update({
        "status": STATUS_VALID, "n_bins": int(len(zz)),
        "min_re_z": float(np.min(re)), "mean_re_z": float(np.mean(re)),
        "max_re_z": float(np.max(re)), "max_abs_im_z": float(np.max(np.abs(im))),
        "min_im_z": float(np.min(im)), "max_im_z": float(np.max(im)),
        "first_re_z": float(re[0]), "last_re_z": float(re[-1]),
        "bins_hz": [float(x) for x in freqs[m]],
        "re_z": [float(x) for x in re], "im_z": [float(x) for x in im],
    })
    return out


def raw_measure_screen(root: Path, row: dict, policy: dict) -> dict:
    """Exact W1/loading measurement from raw response for qualified screening rows."""
    from ..metrics.home_measurement import HomePolicy, PlanePolicy, measure_home
    from ..solve.cache import load_response

    root = Path(root)
    key = str(row["key"])
    rp = root / key / "response.npz"
    out = {"key": key, "status": "failed", "reason": "", "home": None, "loading": None,
           "freqs_n": None, "freq_max_hz": None}
    if not rp.is_file():
        out["reason"] = "missing_response_npz"
        return out
    try:
        r = load_response(rp)
    except Exception as exc:  # noqa: BLE001
        out["reason"] = f"unreadable_response: {type(exc).__name__}: {str(exc)[:160]}"
        return out
    prof = policy["profile"]
    home = HomePolicy(
        h=PlanePolicy(prof["h"]["band_lo_hz"], prof["h"]["band_hi_hz"],
                      prof["h"]["angle_lo_deg"], prof["h"]["angle_hi_deg"]),
        v=PlanePolicy(prof["v"]["band_lo_hz"], prof["v"]["band_hi_hz"],
                      prof["v"]["angle_lo_deg"], prof["v"]["angle_hi_deg"]),
    )
    m = measure_home(h_freqs_hz=r.freqs_hz, h_angles_deg=r.h_angles_deg, h_spl_db=r.spl_h_db,
                     v_freqs_hz=r.freqs_hz, v_angles_deg=r.v_angles_deg, v_spl_db=r.spl_v_db,
                     policy=home)
    out["home"] = {
        "status": m.status, "reason": m.reason, "policy_id": m.policy_id,
        "h": _plane_from_measurement(m.h), "v": _plane_from_measurement(m.v),
    }
    z = getattr(r, "z_throat", None)
    if z is not None and np.shape(z)[0] == len(r.freqs_hz):
        out["loading"] = {
            "700_1000": complex_z_stats(r.freqs_hz, z, 700.0, 1000.0),
            "800_1100": complex_z_stats(r.freqs_hz, z, 800.0, 1100.0),
        }
    out["freqs_n"] = int(len(r.freqs_hz))
    out["freq_max_hz"] = float(r.freqs_hz[-1])
    out["status"] = "ok"
    return out


def raw_measure_common_band(root: Path, row: dict, policy: dict) -> dict:
    """Raw measure_home on the exact common-bin subset for parity validation."""
    from ..metrics.home_measurement import HomePolicy, PlanePolicy, measure_home
    from ..solve.cache import load_response

    rp = Path(root) / str(row["key"]) / "response.npz"
    out = {"key": row.get("key"), "status": "failed", "reason": "", "common_band": None}
    if not rp.is_file():
        out["reason"] = "missing_response_npz"
        return out
    try:
        r = load_response(rp)
    except Exception as exc:  # noqa: BLE001
        out["reason"] = f"unreadable_response:{type(exc).__name__}"
        return out
    idx = _match_common_indices(np.asarray(r.freqs_hz, dtype=float))
    if idx is None:
        out["reason"] = "response_grid_does_not_contain_common_bins"
        return out
    f = np.asarray(r.freqs_hz, dtype=float)[idx]
    prof = policy["profile"]
    home = HomePolicy(
        h=PlanePolicy(prof["h"]["band_lo_hz"], prof["h"]["band_hi_hz"],
                      prof["h"]["angle_lo_deg"], prof["h"]["angle_hi_deg"]),
        v=PlanePolicy(prof["v"]["band_lo_hz"], prof["v"]["band_hi_hz"],
                      prof["v"]["angle_lo_deg"], prof["v"]["angle_hi_deg"]),
    )
    m = measure_home(h_freqs_hz=f, h_angles_deg=r.h_angles_deg, h_spl_db=r.spl_h_db[idx, :],
                     v_freqs_hz=f, v_angles_deg=r.v_angles_deg, v_spl_db=r.spl_v_db[idx, :],
                     policy=home)
    out["common_band"] = {"status": m.status, "h": _plane_from_measurement(m.h),
                          "v": _plane_from_measurement(m.v)}
    out["status"] = "ok"
    return out


def replay_raw(root: Path, row: dict, policy: dict) -> dict:
    """Authoritative raw replay of one stored response using the repository kernel."""
    from ..metrics.home_measurement import HomePolicy, PlanePolicy, measure_home
    from ..solve.cache import load_response

    root = Path(root)
    key = str(row["key"])
    ddir = root / key
    out = {"key": key, "run": row.get("run"), "design_hash": row.get("design_hash"),
           "status": "failed", "reason": "", "artifacts": {}}
    rp = ddir / "response.npz"
    out["artifacts"] = {
        "response": rp.is_file(), "mesh": (ddir / "mesh.msh").is_file(),
        "design_json": (ddir / "design.json").is_file(),
        "status_json": (ddir / "status.json").is_file(),
        "mesh_meta": (ddir / "mesh_meta.json").is_file(),
    }
    if not rp.is_file():
        out["reason"] = "missing_response_npz"
        return out
    try:
        r = load_response(rp)
    except Exception as exc:  # noqa: BLE001
        out["reason"] = f"unreadable_response: {type(exc).__name__}: {str(exc)[:200]}"
        return out
    prof = policy["profile"]
    home = HomePolicy(
        h=PlanePolicy(prof["h"]["band_lo_hz"], prof["h"]["band_hi_hz"],
                      prof["h"]["angle_lo_deg"], prof["h"]["angle_hi_deg"]),
        v=PlanePolicy(prof["v"]["band_lo_hz"], prof["v"]["band_hi_hz"],
                      prof["v"]["angle_lo_deg"], prof["v"]["angle_hi_deg"]),
    )
    m = measure_home(h_freqs_hz=r.freqs_hz, h_angles_deg=r.h_angles_deg, h_spl_db=r.spl_h_db,
                     v_freqs_hz=r.freqs_hz, v_angles_deg=r.v_angles_deg, v_spl_db=r.spl_v_db,
                     policy=home)
    out["home_measurement"] = {
        "status": m.status, "reason": m.reason, "policy_id": m.policy_id,
        "kernel_version": m.kernel_version,
        "h": _plane_from_measurement(m.h), "v": _plane_from_measurement(m.v),
    }
    z = getattr(r, "z_throat", None)
    if z is not None and np.shape(z)[0] == len(r.freqs_hz):
        out["loading"] = {
            "700_1000": complex_z_stats(r.freqs_hz, z, 700.0, 1000.0),
            "800_1100": complex_z_stats(r.freqs_hz, z, 800.0, 1100.0),
            "900_5600": complex_z_stats(r.freqs_hz, z, 900.0, 5600.0),
        }
    else:
        out["loading"] = None
    meta = getattr(r, "meta", None) or {}
    out["response_meta"] = {
        "backend": getattr(r, "backend", None),
        "n_dof": int(getattr(r, "n_dof", 0) or 0),
        "distance_m": meta.get("distance_m"),
        "source_motion": meta.get("source_motion"),
        "z_throat_convention": meta.get("z_throat_convention"),
        "spl_reference": meta.get("spl_reference"),
        "angle_convention": meta.get("angle_convention"),
        "balloon_grid": meta.get("balloon_grid"),
        "is_partial": meta.get("is_partial"),
        "mesh_scale": meta.get("mesh_scale"),
        "symmetry_plane": meta.get("symmetry_plane"),
        "quadrants": meta.get("quadrants"),
        "freqs_n": int(len(r.freqs_hz)),
        "freq_min_hz": float(r.freqs_hz[0]), "freq_max_hz": float(r.freqs_hz[-1]),
    }
    # Stored JSON evidence (read-only; missing files are typed)
    for name, fname in (("status", "status.json"), ("design", "design.json"),
                        ("mesh_meta", "mesh_meta.json")):
        p = ddir / fname
        if p.is_file():
            try:
                obj = json.loads(p.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as exc:
                out[f"{name}_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
                continue
            if name == "status":
                out["stored_status"] = {
                    "ok": obj.get("ok"), "objective": obj.get("objective"),
                    "objective_version": obj.get("objective_version"),
                    "cached": obj.get("cached"), "mode": obj.get("mode"),
                    "error": obj.get("error"),
                    "terms_keys": sorted((obj.get("terms") or {}).keys()),
                    "fitness_id": (obj.get("terms") or {}).get("fitness_id"),
                }
            elif name == "design":
                out["stored_design"] = {
                    "design_hash": obj.get("design_hash"), "family": obj.get("family"),
                    "generator_name": (obj.get("generator") or {}).get("name"),
                    "generator_type": ((obj.get("generator") or {}).get("rows") or {}).get("type"),
                    "params_keys": sorted((obj.get("params") or {}).keys()),
                }
            else:
                g = obj.get("grid") or {}
                out["stored_mesh"] = {
                    "mesh_route": obj.get("mesh_route"),
                    "row_span": g.get("row_span"),
                    "meta": {k: (g.get("meta") or {}).get(k) for k in
                             ("construction_label", "mouth_w_mm", "mouth_h_mm",
                              "throat_radius_mm", "parent_id", "quarter", "source_auto_angle_deg")},
                    "n_phi": g.get("n_phi"), "n_s": g.get("n_s"),
                }
    try:
        sha = hashlib.sha256(rp.read_bytes()).hexdigest()
        out["response_sha256"] = sha
    except OSError:
        pass
    out["status"] = "ok"
    return out


def parity_vs_indexed(raw: dict, indexed: dict | None) -> dict:
    """Compare authoritative raw W1 stats with indexed screening columns."""
    if indexed is None:
        return {"available": False, "reason": "no_indexed_metrics"}
    out = {"available": True, "deltas": {}, "within_tol": None, "tol": {
        "mean_deg": 1.0, "rms_deg": 0.6}}
    try:
        hm = raw["home_measurement"]
        for plane in ("h", "v"):
            rp = hm[plane]
            ip = indexed[f"w1_{plane}"]
            d = {}
            for k in ("mean_deg", "rms_deg"):
                rv = rp.get(k)
                iv = ip.get(k)
                d[k] = (None if rv is None or iv is None else float(rv - iv))
            out["deltas"][plane] = d
        ok = True
        for plane in ("h", "v"):
            for k, tol in out["tol"].items():
                v = out["deltas"][plane].get(k)
                if v is None or abs(v) > tol:
                    ok = False
        out["within_tol"] = bool(ok)
    except Exception as exc:  # noqa: BLE001
        out["available"] = False
        out["reason"] = f"parity_error: {type(exc).__name__}: {str(exc)[:160]}"
    return out
