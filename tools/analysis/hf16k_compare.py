"""HF16K multi-run comparison: full polar behaviour, not scalar J (senior direction 2026-12-01). CPU only.

METRIC VERSION 2 (2026-12-01 completeness/robustness pass). What v2 adds over v1, and the only
places where v2 output differs from v1 for the existing 4-16 kHz runs:

  * every band row reports ``n_freqs`` (solved rows whose frequency falls inside the band),
    ``covered`` (the band's lo and hi BOTH lie inside the run's solved frequency grid, allowing
    a 1/24-octave tolerance at the edges) and ``n_censored`` (rows in the band whose ``cens`` flag
    is true). The printed ``cov`` column is ``yes`` only when ``covered`` AND ``n_freqs >= 3``:
    a band is printed even when it is short or outside the grid, but it is marked unusable rather
    than averaged. A band with no solved rows prints ``n=0``, ``cov=no`` and null aggregates;
  * per-frequency ``cens`` flag: true when the H or V main-lobe status is not ``valid`` (a censored
    side reports the range edge as a lower bound, not a measured width) or the row has no
    outside-lobe metric. Band aggregates are computed over the rows whose underlying value is
    present (width / DI values always are); a statistic with no usable row is null, never 0 and
    never an average of nothing;
  * ``axis_dip_db`` is now INTERIOR-ONLY (v2 change to existing numbers): the dip is judged only at
    rows where a FULL smoothing window lies inside the solved grid, so an edge row cannot look like a
    notch just because its window is one-sided. The half-window is chosen per band from a fallback
    ladder (0.5, then 0.35, then 0.25 octave) and the first width that leaves at least one interior
    row in the band wins; the chosen half-window is reported as ``axdip_window_oct`` (0.5 / 0.35 /
    0.25, or null). Bands also report ``axdip_f_khz`` (frequency of the largest dip) and ``axdip_n``
    (interior rows used); no interior row at any ladder width -> ``axis_dip_db`` null, ``axdip_n`` 0
    and ``axdip_window_oct`` null. The 1-octave smooth definition itself is unchanged (the ladder only
    narrows the window on short/sparse bands such as 12.7-16 kHz);
  * ``re_z_raw_std`` (population std of Re Z over the run's rows) and ``re_z_detrended_std`` (std of
    the residual after the existing 1-octave smooth over the whole run). ``re_z_ripple`` is kept as
    the LEGACY ALIAS of ``re_z_detrended_std``;
  * missing data never formats as a number: every None prints ``n/a`` and serialises as JSON null
    (non-finite values are treated as missing too, so the JSON stays valid);
  * delta tables use the INTERSECTION of the two runs' frequency grids and print ``shared N freqs``
    in their header; an empty intersection prints one explanatory line instead of crashing.

For each run (one design, response.npz) and frequency: H / V / D45 -6 dB main-lobe widths, balloon DI,
on-axis level, the largest level outside the main lobe (H and V; side-lobe / lobing indicator),
throat Re(Z) and Im(Z).
Per run, over 4-16 kHz (and sub-bands 4-8, 8-12.7, 12.7-16 kHz):
  * corridor miss vs the HF16K goal ~80 x 50 deg (H 70-90, V 40-60): mean deg outside the corridor, per plane;
  * mean |H - 80|, |V - 50|, H/V spread (max - min), min H / min V (collapse detector), D45 mean;
  * DI mean / std and largest 1-step DI jump; axis_dip_db = on-axis dip below its 1-octave smooth (a width
    gain that coincides with an axis dip is an on-axis notch, not CD improvement); on-axis ripple (std of
    on-axis minus its 1/3-oct smooth);
  * max outside-lobe level (dB re on-axis) per plane;
  * Re(Z) ripple = std of Re(z_throat) after 1/3-oct smoothing removal (narrow-band resonance proxy).
Optional --control LABEL prints per-frequency deltas against that run.

    .venv\\Scripts\\python.exe tools/analysis/hf16k_compare.py label=runs/<id> ... [--control label] [--json out.json]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.metrics.acoustic_v2 import balloon_di, main_lobe  # noqa: E402
from hornlab_search.metrics.diagonal import diagonal_beamwidths_deg  # noqa: E402

METRIC_VERSION = 2
GOAL = {"h": (70.0, 90.0, 80.0), "v": (40.0, 60.0, 50.0)}
BANDS = {"4-16": (3990, 16010), "4-8": (3990, 8010), "8-12.7": (8010, 12710), "12.7-16": (12710, 16010),
         "0.3-1": (299, 1001), "1-4": (1001, 3991)}
OCT_TOL = 1.0 / 24.0        # octaves: band edges / dip windows count as "inside" within this slop
AXDIP_HALF_OCT = 0.5        # the existing 1-octave smooth half-window (window width == 1 octave)
AXDIP_WINDOWS = (0.5, 0.35, 0.25)   # fallback ladder: first half-window with an interior row in the band
MIN_BAND_ROWS = 3           # fewer rows than this is printed with cov=no, never averaged silently


def load(run):
    d = glob.glob(os.path.join(run, "designs", "*", "response.npz"))
    if len(d) != 1:
        raise SystemExit(f"{run}: expected one design, found {len(d)}")
    z = np.load(d[0], allow_pickle=True)
    meta = json.loads(str(z["meta"]))
    r = {k: z[k] for k in ("freqs_hz", "h_angles_deg", "v_angles_deg", "p_h", "p_v", "p_balloon", "balloon_dirs",
                           "z_throat")}
    r["meta"] = meta
    return r


def grid_of(r):
    m = r["meta"]
    for k in ("balloon_grid", "sphere_grid"):
        if k in m:
            return tuple(m[k])
    n = r["p_balloon"].shape[1]
    th = np.degrees(np.arccos(np.clip(r["balloon_dirs"][:, 2], -1, 1)))
    nT = len(np.unique(np.round(th, 6)))
    return (nT, n // nT)


def db(p):
    return 20 * np.log10(np.maximum(np.abs(p), 1e-30) / 2e-5)


def smooth_resid(f, y, frac=1 / 3):
    lf = np.log2(f)
    out = np.empty_like(y)
    for i, x in enumerate(lf):
        m = np.abs(lf - x) <= frac / 2
        out[i] = y[i] - np.mean(y[m])
    return out


def _clean(value):
    """float or None. Non-finite counts as missing, so the JSON stays valid and the print says n/a."""
    if value is None:
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def per_freq(r):
    gh, gv, gb = db(r["p_h"]), db(r["p_v"]), db(r["p_balloon"])
    k0 = int(np.argmin(np.abs(r["h_angles_deg"])))
    di = balloon_di(gb, grid_of(r))["di_db"]
    zt = np.asarray(r["z_throat"]).reshape(len(r["freqs_hz"]), -1)[:, 0]
    rows = []
    for i, f in enumerate(r["freqs_hz"]):
        mh = main_lobe(r["h_angles_deg"], gh[i])
        mv = main_lobe(r["v_angles_deg"], gv[i])
        b45, _ = diagonal_beamwidths_deg(r["balloon_dirs"], gb[i], gh[i, k0])
        out_h = _clean(mh["outside_peak_db"])
        out_v = _clean(mv["outside_peak_db"])
        cens = bool(mh["status"] != "valid" or mv["status"] != "valid" or out_h is None or out_v is None)
        rows.append({"f": float(f), "h": _clean(mh["width_deg"]), "v": _clean(mv["width_deg"]),
                     "d45": _clean(b45), "di": _clean(di[i]), "axis": _clean(gh[i, k0]),
                     "out_h": out_h, "out_v": out_v,
                     "re_z": _clean(np.real(zt[i])), "im_z": _clean(np.imag(zt[i])),
                     "cens": cens})
    return rows


def _finite(values):
    a = np.asarray([v for v in values if v is not None], dtype=float)
    return a[np.isfinite(a)] if a.size else np.zeros(0, dtype=float)


def _stat(values, fn, ndigits):
    """Round(fn(finite values)) or None when no row carries a usable value. Never averages nothing."""
    v = _finite(values)
    if v.size == 0:
        return None
    return round(float(fn(v)), ndigits)


def _miss(width, plane):
    """Degrees outside the HF16K corridor for one width, or None when the width is missing."""
    if width is None:
        return None
    lo, hi, _ = GOAL[plane]
    return float(np.maximum(lo - width, 0.0) + np.maximum(width - hi, 0.0))


def summary(rows):
    n_rows = len(rows)
    f = np.array([r["f"] for r in rows], dtype=float) if n_rows else np.zeros(0, dtype=float)
    lf = np.log2(f) if n_rows else np.zeros(0, dtype=float)
    # on-axis dip vs the 1-octave smooth: a widening that coincides with an axis notch is NOT CD improvement.
    # v2: only INTERIOR rows (a full window inside the solved grid) are judged; the half-window comes from
    # AXDIP_WINDOWS, so a short/sparse band (12.7-16 kHz on a 25-row 4-16 kHz run) still gets a dip value
    # instead of dropping to null just because a full +/-0.5-oct window cannot fit between the grid edges.
    ax_f = np.array([r["f"] for r in rows if r["axis"] is not None], dtype=float)
    ax_v = np.array([r["axis"] for r in rows if r["axis"] is not None], dtype=float)
    dip_cache = {}

    def _dip_and_interior(half_oct):
        """(dip series, interior mask) for one smoothing half-window, cached per call."""
        if half_oct not in dip_cache:
            if ax_f.size:
                dip = -smooth_resid(ax_f, ax_v, frac=2 * half_oct)
                laf = np.log2(ax_f)
                inside = ((laf - laf.min() >= half_oct - OCT_TOL)
                          & (laf.max() - laf >= half_oct - OCT_TOL))
            else:
                dip, inside = np.zeros(0, dtype=float), np.zeros(0, dtype=bool)
            dip_cache[half_oct] = (dip, inside)
        return dip_cache[half_oct]
    out = {}
    for name, (lo, hi) in BANDS.items():
        sub = [r for r in rows if lo <= r["f"] <= hi]
        covered = bool(n_rows and np.log2(lo) >= lf.min() - OCT_TOL and np.log2(hi) <= lf.max() + OCT_TOL)
        H = [r["h"] for r in sub]
        V = [r["v"] for r in sub]
        band = {"n_freqs": len(sub), "covered": covered,
                "n_censored": int(sum(1 for r in sub if r["cens"])),
                "miss_h": _stat([_miss(r["h"], "h") for r in sub], np.mean, 1),
                "miss_v": _stat([_miss(r["v"], "v") for r in sub], np.mean, 1),
                "abs_h80": _stat([None if r["h"] is None else abs(r["h"] - 80.0) for r in sub], np.mean, 1),
                "abs_v50": _stat([None if r["v"] is None else abs(r["v"] - 50.0) for r in sub], np.mean, 1),
                "h_min": _stat(H, np.min, 1), "v_min": _stat(V, np.min, 1),
                "h_spread": _stat(H, lambda a: a.max() - a.min(), 1),
                "v_spread": _stat(V, lambda a: a.max() - a.min(), 1),
                "d45_mean": _stat([r["d45"] for r in sub], np.mean, 1),
                "di_mean": _stat([r["di"] for r in sub], np.mean, 2),
                "di_std": _stat([r["di"] for r in sub], np.std, 2)}
        mb = None
        band["axdip_window_oct"] = None
        for half_oct in AXDIP_WINDOWS:
            ax_dip, interior = _dip_and_interior(half_oct)
            mb = (ax_f >= lo) & (ax_f <= hi) & interior
            if mb.any():
                band["axdip_window_oct"] = half_oct
                break
        band["axdip_n"] = 0 if mb is None else int(mb.sum())
        if band["axdip_n"]:
            vals = ax_dip[mb]
            j = int(np.argmax(vals))
            dip_db = float(vals[j])
            band["axis_dip_db"] = round(dip_db if dip_db > 0.0 else 0.0, 1)   # never print -0.0
            band["axdip_f_khz"] = round(float(ax_f[mb][j]) / 1e3, 2)
        else:
            band["axis_dip_db"] = None
            band["axdip_f_khz"] = None
        out[name] = band
    axis_ripple = None if ax_f.size == 0 else round(float(np.std(smooth_resid(ax_f, ax_v))), 2)
    rez_f = np.array([r["f"] for r in rows if r["re_z"] is not None], dtype=float)
    rez_v = np.array([r["re_z"] for r in rows if r["re_z"] is not None], dtype=float)
    raw_std = None if rez_v.size == 0 else round(float(np.std(rez_v)), 3)
    det_std = None if rez_v.size == 0 else round(float(np.std(smooth_resid(rez_f, rez_v))), 3)
    di_vals = _finite([r["di"] for r in rows])
    out["all"] = {"axis_ripple_db": axis_ripple,
                  "re_z_ripple": det_std,  # legacy alias: keep the v1 name meaning the detrended value
                  "re_z_raw_std": raw_std,
                  "re_z_detrended_std": det_std,
                  "re_z_mean": _stat([r["re_z"] for r in rows], np.mean, 3),
                  "di_max_step_db": None if di_vals.size < 2 else round(float(np.max(np.abs(np.diff(di_vals)))), 2),
                  "out_h_max_db": _opt_max([r["out_h"] for r in rows]),
                  "out_v_max_db": _opt_max([r["out_v"] for r in rows])}
    return out


def _opt_max(values):
    """Max of an optional column: None when the run carries no outside-lobe metric (dense/brief without it)."""
    vals = [v for v in values if v is not None]
    return None if not vals else round(float(max(vals)), 1)


def _fmt_opt(value):
    return "  n/a" if value is None else f"{value:5.1f}"


def _f(value, digits=1, width=5):
    """Fixed-width table cell; None prints n/a (never a crash, never a stand-in number)."""
    return f"{'n/a':>{width}}" if value is None else f"{value:>{width}.{digits}f}"


def _n(value, digits=1):
    return "n/a" if value is None else f"{value:.{digits}f}"


def _sgn(value, digits=1, width=5):
    """Signed delta cell; None prints n/a."""
    return f"{'n/a':>{width}}" if value is None else f"{value:+{width}.{digits}f}"


def _delta(row, ctl, key):
    """row value, or (row - ctl) when a control row exists; None when either side is missing."""
    if ctl is None:
        return row.get(key)
    if row.get(key) is None or ctl.get(key) is None:
        return None
    return row[key] - ctl[key]


def _shared_pairs(rows, ctl_rows):
    """(row, control row) pairs on the INTERSECTION of the two frequency grids (1 Hz / 1 ppm match)."""
    if not ctl_rows:
        return []
    cf = np.array([c["f"] for c in ctl_rows], dtype=float)
    pairs = []
    for r in rows:
        j = int(np.argmin(np.abs(cf - r["f"])))
        if abs(cf[j] - r["f"]) <= max(1.0, 1e-6 * r["f"]):
            pairs.append((r, ctl_rows[j]))
    return pairs


def _jsonable(value):
    """Plain-JSON tree: numpy scalars -> python, non-finite -> None (null)."""
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        v = float(value)
        return v if np.isfinite(v) else None
    return value


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="label=run_dir")
    ap.add_argument("--control")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--freqs", action="store_true", help="print per-frequency H/V/D45/DI for every run")
    a = ap.parse_args(argv)
    data = {}
    for item in a.runs:
        lab, run = item.split("=", 1)
        data[lab] = {"run": run, "rows": per_freq(load(run))}
        data[lab]["summary"] = summary(data[lab]["rows"])
    hdr = (f"metric_version={METRIC_VERSION}  {'label':22} | {'band':7} | missH missV |H-80| |V-50| Hmin  Vmin  "
           "Hspr  Vspr  D45   DI   DIsd axdip |   n cov cens")
    print(hdr)
    for lab, d in data.items():
        for band, s in d["summary"].items():
            if band == "all":
                continue
            cov = "yes" if (s["covered"] and s["n_freqs"] >= MIN_BAND_ROWS) else "no"
            print(f"{lab:22} | {band:7} | {_f(s['miss_h'])} {_f(s['miss_v'])} {_f(s['abs_h80'])} "
                  f"{_f(s['abs_v50'])} {_f(s['h_min'])} {_f(s['v_min'])} {_f(s['h_spread'])} "
                  f"{_f(s['v_spread'])} {_f(s['d45_mean'])} {_f(s['di_mean'], 2)} {_f(s['di_std'], 2)} "
                  f"{_f(s['axis_dip_db'])} | {s['n_freqs']:3d} {cov:3} {s['n_censored']:3d}")
        s = d["summary"]["all"]
        print(f"{lab:22} | all     | axis ripple {_n(s['axis_ripple_db'], 2)} dB, ReZ mean "
              f"{_n(s['re_z_mean'], 3)} ripple {_n(s['re_z_ripple'], 3)} (raw {_n(s['re_z_raw_std'], 3)}), "
              f"DI max step {_n(s['di_max_step_db'], 2)} dB, outside lobe H {_fmt_opt(s['out_h_max_db'])} "
              f"V {_fmt_opt(s['out_v_max_db'])} dB")
    if a.freqs or a.control:
        ctl = data.get(a.control) if a.control else None
        for lab, d in data.items():
            if ctl is not None and lab == a.control:
                continue
            pairs = _shared_pairs(d["rows"], ctl["rows"]) if ctl is not None else None
            head = f"\n{lab}" + (f"  (delta vs {a.control})" if ctl else "")
            if pairs is not None:
                head += f" shared {len(pairs)} freqs"
            print(head)
            if pairs is not None and not pairs:
                print("  no shared frequencies between the two runs (disjoint grids); delta table skipped")
                continue
            print("  f_kHz   H     V    D45   DI   axis  outH  outV  ReZ")
            for r, c in (pairs if pairs is not None else [(r, None) for r in d["rows"]]):
                print(f"  {r['f'] / 1e3:5.2f} {_sgn(_delta(r, c, 'h'), 1, 6)} {_sgn(_delta(r, c, 'v'), 1, 5)} "
                      f"{_sgn(_delta(r, c, 'd45'), 1, 5)} {_sgn(_delta(r, c, 'di'), 2, 5)} "
                      f"{_sgn(_delta(r, c, 'axis'), 1, 5)} {_fmt_opt(r['out_h'])} {_fmt_opt(r['out_v'])} "
                      f"{_f(r['re_z'], 2)}")
    if a.json:
        payload = {"metric_version": METRIC_VERSION, "runs": data}
        a.json.write_text(json.dumps(_jsonable(payload), indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
